from django.contrib.auth.models import AbstractUser
from django.db import models
from django.db.models import Q
from django.db.models.functions import Lower

DOMAINE_SUPNUM = "supnum.mr"


class Utilisateur(AbstractUser):
    """Utilisateur unique pour tous les acteurs ; le rôle décide des accès."""

    class Role(models.TextChoices):
        ETUDIANT = "ETUDIANT", "Étudiant"
        SCOLARITE = "SCOLARITE", "Scolarité"

    role = models.CharField(max_length=20, choices=Role.choices, default=Role.ETUDIANT)
    # Renseigné uniquement pour les étudiants (ex. « 24001 »).
    matricule = models.CharField(max_length=20, unique=True, null=True, blank=True)
    filiere = models.CharField(max_length=50, blank=True)

    class Meta:
        verbose_name = "utilisateur"
        ordering = ["last_name", "first_name"]
        constraints = [
            # Un email ne peut appartenir qu'à un seul compte (les emails vides sont ignorés).
            models.UniqueConstraint(Lower("email"), condition=~Q(email=""), name="email_unique"),
        ]

    @property
    def mot_de_passe_defini(self):
        """Faux tant que le compte n'a pas été activé à la première connexion."""
        return self.has_usable_password()

    @property
    def est_scolarite(self):
        return self.role == self.Role.SCOLARITE

    @property
    def est_etudiant(self):
        return self.role == self.Role.ETUDIANT

    def __str__(self):
        nom = self.get_full_name() or self.username
        return f"{nom} ({self.matricule})" if self.matricule else nom
