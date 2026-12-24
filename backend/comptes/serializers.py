from django.contrib.auth.models import User
from django.core.exceptions import ValidationError as DjangoValidationError
from django.db import transaction
from rest_framework import serializers

from core.models import Etudiant

RAPPEL_MOT_DE_PASSE = ("Vous utilisez encore votre NNI comme mot de passe. "
                       "Nous vous conseillons de le changer.")


def profil(user):
    """Informations envoyées à React après la connexion (le NNI n'est jamais renvoyé)."""
    data = {'id': user.id, 'prenom': user.first_name,
            'nom': user.last_name, 'email': user.email}
    if hasattr(user, 'etudiant'):
        e = user.etudiant
        data.update(role='etudiant', matricule=e.matricule, niveau=e.niveau,
                    filiere=e.filiere, mot_de_passe_modifie=e.mot_de_passe_modifie,
                    rappel_mot_de_passe=None if e.mot_de_passe_modifie else RAPPEL_MOT_DE_PASSE)
    elif hasattr(user, 'scolarite'):
        data['role'] = 'scolarite'
    else:
        data['role'] = 'admin' if user.is_staff else 'autre'
    return data


class EtudiantCompteSerializer(serializers.ModelSerializer):
    """Compte étudiant géré par la scolarité. Mot de passe par défaut = NNI."""

    prenom = serializers.CharField(source='user.first_name', required=False, allow_blank=True)
    nom = serializers.CharField(source='user.last_name', required=False, allow_blank=True)
    email = serializers.EmailField(source='user.email')
    actif = serializers.BooleanField(source='user.is_active', read_only=True)
    nni = serializers.CharField(write_only=True)

    class Meta:
        model = Etudiant
        fields = ['id', 'matricule', 'nni', 'prenom', 'nom', 'email', 'niveau', 'filiere',
                  'mot_de_passe_modifie', 'actif']
        read_only_fields = ['mot_de_passe_modifie']

    def _user_id(self):
        return self.instance.user_id if self.instance else None

    def validate_email(self, value):
        value = value.strip().lower()
        if User.objects.filter(email__iexact=value).exclude(pk=self._user_id()).exists():
            raise serializers.ValidationError("Cette adresse e-mail est déjà utilisée.")
        return value

    def validate_matricule(self, value):
        value = value.strip().upper()
        pris = (Etudiant.objects.filter(matricule__iexact=value)
                .exclude(pk=getattr(self.instance, 'pk', None)).exists()
                or User.objects.filter(username__iexact=value).exclude(pk=self._user_id()).exists())
        if pris:
            raise serializers.ValidationError("Ce matricule existe déjà.")
        return value

    def validate_nni(self, value):
        value = value.strip()
        if Etudiant.objects.filter(nni=value).exclude(pk=getattr(self.instance, 'pk', None)).exists():
            raise serializers.ValidationError("Ce NNI existe déjà.")
        return value

    def validate(self, attrs):
        # Règle niveau / filière définie dans core.models.Etudiant.clean()
        test = Etudiant(niveau=attrs.get('niveau', getattr(self.instance, 'niveau', None)),
                        filiere=attrs.get('filiere', getattr(self.instance, 'filiere', None)))
        try:
            test.clean()
        except DjangoValidationError as e:
            raise serializers.ValidationError({'filiere': list(e.messages)})
        return attrs

    @transaction.atomic
    def create(self, data):
        u = data.pop('user')
        user = User(username=data['matricule'], email=u['email'],
                    first_name=u.get('first_name', ''), last_name=u.get('last_name', ''))
        user.set_password(data['nni'])   # mot de passe par défaut = NNI
        user.save()
        return Etudiant.objects.create(user=user, **data)

    @transaction.atomic
    def update(self, etudiant, data):
        u = data.pop('user', {})
        for champ, valeur in data.items():
            setattr(etudiant, champ, valeur)
        etudiant.save()
        user = etudiant.user
        for champ, valeur in u.items():
            setattr(user, champ, valeur)
        if 'matricule' in data:
            user.username = etudiant.matricule
        user.save()
        return etudiant
