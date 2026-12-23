from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError as DjangoValidationError
from rest_framework import serializers
from rest_framework_simplejwt.serializers import TokenObtainPairSerializer

from .models import DOMAINE_SUPNUM, Utilisateur


class UtilisateurSerializer(serializers.ModelSerializer):
    nom_complet = serializers.SerializerMethodField()

    class Meta:
        model = Utilisateur
        fields = [
            "id", "username", "first_name", "last_name", "nom_complet",
            "email", "role", "matricule", "filiere",
        ]
        read_only_fields = fields

    def get_nom_complet(self, obj):
        return obj.get_full_name() or obj.username


class ConnexionSerializer(TokenObtainPairSerializer):
    """Connexion par email (scolarité) ou matricule (étudiant).

    Renvoie, en plus des jetons, le profil de l'utilisateur connecté.
    """

    def validate(self, attrs):
        identifiant = attrs.get(self.username_field, "").strip()
        if "@" in identifiant:
            identifiant = identifiant.lower()
        attrs[self.username_field] = identifiant
        data = super().validate(attrs)
        data["utilisateur"] = UtilisateurSerializer(self.user).data
        return data

    @classmethod
    def get_token(cls, user):
        token = super().get_token(user)
        token["role"] = user.role
        return token


def valider_email_supnum(email):
    email = email.strip().lower()
    if not email.endswith("@" + DOMAINE_SUPNUM):
        raise serializers.ValidationError(f"L'email doit se terminer par @{DOMAINE_SUPNUM}.")
    return email


class DefinirMotDePasseSerializer(serializers.Serializer):
    """Première connexion : le titulaire du compte choisit et confirme son mot de passe."""

    email = serializers.EmailField()
    mot_de_passe = serializers.CharField(write_only=True, trim_whitespace=False)
    confirmation = serializers.CharField(write_only=True, trim_whitespace=False)

    def validate(self, attrs):
        # Seuls les emails connus (comptes scolarité créés à l'avance) peuvent s'inscrire.
        email = attrs["email"].strip().lower()
        user = Utilisateur.objects.filter(email__iexact=email, role=Utilisateur.Role.SCOLARITE).first()
        if user is None:
            raise serializers.ValidationError({
                "email": "Cet email n'est pas autorisé à s'inscrire. Vérifiez l'orthographe (prenom.nom@supnum.mr)."
            })
        if user.has_usable_password():
            raise serializers.ValidationError({"email": "Ce compte est déjà inscrit : utilisez l'onglet Connexion."})
        if attrs["mot_de_passe"] != attrs["confirmation"]:
            raise serializers.ValidationError({"confirmation": "Les deux mots de passe ne correspondent pas."})
        try:
            validate_password(attrs["mot_de_passe"], user)
        except DjangoValidationError as e:
            messages = []
            for err in e.error_list:
                if err.code == "password_too_common":
                    messages.append("Ce mot de passe est trop courant (ex. azerty123, motdepasse). Choisissez-en un plus personnel.")
                else:
                    messages.extend(err.messages)
            raise serializers.ValidationError({"mot_de_passe": messages})
        attrs["user"] = user
        return attrs


class CompteScolariteSerializer(serializers.ModelSerializer):
    """Liste et ajout des administrateurs de la scolarité."""

    nom_complet = serializers.SerializerMethodField()
    mot_de_passe_defini = serializers.BooleanField(read_only=True)

    class Meta:
        model = Utilisateur
        fields = ["id", "email", "first_name", "last_name", "nom_complet", "mot_de_passe_defini", "date_joined"]
        read_only_fields = ["date_joined"]
        extra_kwargs = {"email": {"required": True}}

    def get_nom_complet(self, obj):
        return obj.get_full_name() or obj.email

    def validate_email(self, email):
        email = valider_email_supnum(email)
        if Utilisateur.objects.filter(email__iexact=email).exists():
            raise serializers.ValidationError("Un compte existe déjà avec cet email.")
        return email

    def create(self, data):
        user = Utilisateur(
            username=data["email"],
            email=data["email"],
            first_name=data.get("first_name", ""),
            last_name=data.get("last_name", ""),
            role=Utilisateur.Role.SCOLARITE,
        )
        user.set_unusable_password()  # le nouvel admin définira son mot de passe lui-même
        user.save()
        return user
