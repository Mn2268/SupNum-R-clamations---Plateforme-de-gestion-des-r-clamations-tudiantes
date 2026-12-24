from django.contrib.auth.models import User
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError
from django.db.models import Q
from rest_framework import viewsets
from rest_framework.decorators import action
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.throttling import ScopedRateThrottle
from rest_framework.views import APIView
from rest_framework_simplejwt.exceptions import TokenError
from rest_framework_simplejwt.tokens import RefreshToken

from core.models import Etudiant

from .permissions import EstScolarite
from .serializers import EtudiantCompteSerializer, profil


def chercher_utilisateurs(ident):
    """Comptes correspondant à un e-mail, un matricule ou un nom d'utilisateur."""
    return User.objects.filter(
        Q(username__iexact=ident) | Q(email__iexact=ident) | Q(etudiant__matricule__iexact=ident),
        is_active=True).distinct()


class LoginView(APIView):
    """POST /api/login/ — connexion par e-mail ou matricule (mot de passe par défaut : NNI)."""

    permission_classes = [AllowAny]
    authentication_classes = []
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = 'login'          # limite : 10 essais par minute

    def post(self, request):
        ident = (request.data.get('identifiant') or request.data.get('identifier') or '').strip()
        mdp = request.data.get('mot_de_passe') or request.data.get('password') or ''
        user = None
        if ident and mdp:
            user = next((u for u in chercher_utilisateurs(ident) if u.check_password(mdp)), None)
        if user is None:
            return Response({'detail': 'Identifiant ou mot de passe incorrect.'}, status=401)
        refresh = RefreshToken.for_user(user)
        return Response({'access': str(refresh.access_token),
                         'refresh': str(refresh),
                         'utilisateur': profil(user), 'user': profil(user)})


class LogoutView(APIView):
    """POST /api/logout/ — invalide le jeton refresh."""

    permission_classes = [IsAuthenticated]

    def post(self, request):
        try:
            RefreshToken(request.data.get('refresh') or '').blacklist()
        except TokenError:
            return Response({'detail': 'Jeton invalide ou expiré.'}, status=400)
        return Response({'detail': 'Déconnecté.'})


class MoiView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        return Response(profil(request.user))


class ChangerMotDePasseView(APIView):
    """POST /api/changer-mot-de-passe/ — facultatif pour l'étudiant.
    Champs : ancien, nouveau, confirmation (facultatif)."""

    permission_classes = [IsAuthenticated]

    def post(self, request):
        user = request.user
        ancien = request.data.get('ancien') or ''
        nouveau = request.data.get('nouveau') or ''
        confirmation = request.data.get('confirmation')
        if not user.check_password(ancien):
            return Response({'ancien': 'Mot de passe actuel incorrect.'}, status=400)
        if confirmation is not None and confirmation != nouveau:
            return Response({'confirmation': 'Les deux mots de passe ne correspondent pas.'},
                            status=400)
        if nouveau == ancien:
            return Response({'nouveau': ["Le nouveau mot de passe doit être différent de l'ancien."]},
                            status=400)
        if hasattr(user, 'etudiant') and nouveau == user.etudiant.nni:
            return Response({'nouveau': ['Le nouveau mot de passe ne peut pas être votre NNI.']},
                            status=400)
        try:
            validate_password(nouveau, user)
        except ValidationError as e:
            return Response({'nouveau': list(e.messages)}, status=400)
        user.set_password(nouveau)
        user.save()
        if hasattr(user, 'etudiant'):
            user.etudiant.mot_de_passe_modifie = True
            user.etudiant.save()
        return Response({'detail': 'Mot de passe modifié.'})


class EtudiantCompteViewSet(viewsets.ModelViewSet):
    """/api/comptes/etudiants/ — gestion des comptes étudiants par la scolarité."""

    serializer_class = EtudiantCompteSerializer
    permission_classes = [IsAuthenticated, EstScolarite]
    http_method_names = ['get', 'post', 'patch', 'delete', 'head', 'options']

    def get_queryset(self):
        qs = Etudiant.objects.select_related('user').order_by('matricule')
        p = self.request.query_params
        if p.get('niveau'):
            qs = qs.filter(niveau=p['niveau'])
        if p.get('filiere'):
            qs = qs.filter(filiere=p['filiere'])
        if p.get('q'):
            q = p['q']
            qs = qs.filter(Q(matricule__icontains=q) | Q(user__first_name__icontains=q)
                           | Q(user__last_name__icontains=q) | Q(user__email__icontains=q))
        return qs

    def perform_destroy(self, etudiant):
        etudiant.user.delete()   # supprime aussi l'étudiant (CASCADE)

    @action(detail=True, methods=['post'], url_path='reinitialiser-mot-de-passe')
    def reinitialiser_mot_de_passe(self, request, pk=None):
        """Mot de passe oublié : remet le mot de passe de l'étudiant à son NNI."""
        etudiant = self.get_object()
        etudiant.user.set_password(etudiant.nni)
        etudiant.user.save()
        etudiant.mot_de_passe_modifie = False
        etudiant.save()
        return Response({'detail': "Mot de passe réinitialisé au NNI de l'étudiant."})
