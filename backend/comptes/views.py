from django.contrib.auth.models import User
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError
from django.db.models import Q
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.throttling import ScopedRateThrottle
from rest_framework.views import APIView
from rest_framework_simplejwt.tokens import RefreshToken

from .serializers import profil


class LoginView(APIView):
    permission_classes = [AllowAny]
    authentication_classes = []
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = 'login'          # limite : 10 essais par minute

    def post(self, request):
        ident = (request.data.get('identifiant') or request.data.get('identifier') or '').strip()
        mdp = request.data.get('mot_de_passe') or request.data.get('password') or ''
        user = None
        if ident and mdp:
            candidats = User.objects.filter(
                Q(username__iexact=ident) | Q(email__iexact=ident), is_active=True)
            user = next((u for u in candidats if u.check_password(mdp)), None)
        if user is None:
            return Response({'detail': 'Identifiant ou mot de passe incorrect.'}, status=401)
        refresh = RefreshToken.for_user(user)
        return Response({'access': str(refresh.access_token),
                         'refresh': str(refresh),
                         'utilisateur': profil(user), 'user': profil(user)})


class MoiView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        return Response(profil(request.user))


class ChangerMotDePasseView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        user = request.user
        if not user.check_password(request.data.get('ancien') or ''):
            return Response({'ancien': 'Mot de passe actuel incorrect.'}, status=400)
        nouveau = request.data.get('nouveau') or ''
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