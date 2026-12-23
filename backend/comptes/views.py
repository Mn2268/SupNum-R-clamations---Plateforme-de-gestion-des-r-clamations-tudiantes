from rest_framework import mixins, status, viewsets
from rest_framework.decorators import api_view, permission_classes, throttle_classes
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.throttling import SimpleRateThrottle
from rest_framework_simplejwt.tokens import RefreshToken
from rest_framework_simplejwt.views import TokenObtainPairView

from .models import Utilisateur
from .permissions import EstScolarite
from .serializers import (
    CompteScolariteSerializer, ConnexionSerializer, DefinirMotDePasseSerializer, UtilisateurSerializer,
)


class LimiteAuthentification(SimpleRateThrottle):
    """Limite les tentatives par adresse IP (anti force brute). Taux : settings."""

    scope = "authentification"

    def get_cache_key(self, request, view):
        return self.cache_format % {"scope": self.scope, "ident": self.get_ident(request)}


class ConnexionView(TokenObtainPairView):
    serializer_class = ConnexionSerializer
    throttle_classes = [LimiteAuthentification]

    def post(self, request, *args, **kwargs):
        # Compte scolarité pas encore activé : on le dit clairement au lieu de
        # « mot de passe incorrect », pour guider vers la première connexion.
        identifiant = str(request.data.get("username", "")).strip()
        if "@" in identifiant:
            user = Utilisateur.objects.filter(email__iexact=identifiant, role=Utilisateur.Role.SCOLARITE).first()
            if user and not user.has_usable_password():
                return Response(
                    {"detail": "Ce compte n'est pas encore inscrit : créez votre mot de passe.",
                     "code": "compte_non_active", "email": user.email},
                    status=status.HTTP_400_BAD_REQUEST,
                )
        return super().post(request, *args, **kwargs)


@api_view(["GET"])
def moi(request):
    return Response(UtilisateurSerializer(request.user).data)


@api_view(["POST"])
@permission_classes([AllowAny])
@throttle_classes([LimiteAuthentification])
def definir_mot_de_passe(request):
    """Inscription d'un compte scolarité connu : mot de passe + confirmation.

    Le compte est ensuite connecté directement (jetons renvoyés).
    """
    # Compte déjà inscrit : le frontend bascule alors sur une connexion classique
    # (le formulaire unique « Inscription » sert aussi à revenir).
    email = str(request.data.get("email", "")).strip()
    deja = Utilisateur.objects.filter(email__iexact=email, role=Utilisateur.Role.SCOLARITE).first()
    if deja and deja.has_usable_password():
        return Response(
            {"detail": "Ce compte est déjà inscrit.", "code": "deja_inscrit", "email": deja.email},
            status=status.HTTP_400_BAD_REQUEST,
        )
    s = DefinirMotDePasseSerializer(data=request.data)
    s.is_valid(raise_exception=True)
    user = s.validated_data["user"]
    user.set_password(s.validated_data["mot_de_passe"])
    user.save(update_fields=["password"])
    refresh = RefreshToken.for_user(user)
    refresh["role"] = user.role
    return Response(
        {"access": str(refresh.access_token), "refresh": str(refresh),
         "utilisateur": UtilisateurSerializer(user).data},
        status=status.HTTP_200_OK,
    )


class CompteScolariteViewSet(mixins.ListModelMixin, mixins.CreateModelMixin, viewsets.GenericViewSet):
    """/api/scolarite/comptes/ — un admin peut lister et ajouter d'autres admins."""

    permission_classes = [EstScolarite]
    serializer_class = CompteScolariteSerializer

    def get_queryset(self):
        return Utilisateur.objects.filter(role=Utilisateur.Role.SCOLARITE).order_by("date_joined")
