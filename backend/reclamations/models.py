"""
Modèles partagés par toute l'équipe (partie étudiant ET partie scolarité).

Toute modification ici doit être annoncée à l'équipe : elle implique une
migration que chacun devra appliquer.
"""
from django.conf import settings
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models
from django.db.models import Q

NOTE_VALIDATORS = [MinValueValidator(0), MaxValueValidator(20)]


class Matiere(models.Model):
    class Semestre(models.TextChoices):
        S1 = "S1", "Semestre 1"
        S2 = "S2", "Semestre 2"
        S3 = "S3", "Semestre 3"
        S4 = "S4", "Semestre 4"
        S5 = "S5", "Semestre 5"
        S6 = "S6", "Semestre 6"

    code = models.CharField(max_length=20, unique=True)
    intitule = models.CharField(max_length=150)
    semestre = models.CharField(max_length=2, choices=Semestre.choices)
    credits = models.PositiveSmallIntegerField(default=3)

    class Meta:
        verbose_name = "matière"
        ordering = ["semestre", "code"]

    def __str__(self):
        return f"{self.code} — {self.intitule}"


class Note(models.Model):
    class Statut(models.TextChoices):
        # Visible par l'étudiant, peut faire l'objet d'une réclamation.
        PROVISOIRE = "PROVISOIRE", "Provisoire"
        # Publiée définitivement : verrouillée.
        FINALE = "FINALE", "Finale"

    etudiant = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="notes",
        limit_choices_to={"role": "ETUDIANT"},
    )
    matiere = models.ForeignKey(Matiere, on_delete=models.PROTECT, related_name="notes")
    valeur = models.DecimalField(max_digits=4, decimal_places=2, validators=NOTE_VALIDATORS)
    statut = models.CharField(max_length=12, choices=Statut.choices, default=Statut.PROVISOIRE)
    publiee_le = models.DateTimeField(null=True, blank=True)
    creee_le = models.DateTimeField(auto_now_add=True)
    modifiee_le = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["matiere__semestre", "matiere__code", "etudiant__last_name"]
        constraints = [
            models.UniqueConstraint(fields=["etudiant", "matiere"], name="note_unique_par_matiere"),
        ]

    @property
    def est_finale(self):
        return self.statut == self.Statut.FINALE

    def __str__(self):
        return f"{self.etudiant} · {self.matiere.code} : {self.valeur}"


class HistoriqueNote(models.Model):
    """Trace de chaque modification de note (audit)."""

    note = models.ForeignKey(Note, on_delete=models.CASCADE, related_name="historique")
    ancienne_valeur = models.DecimalField(max_digits=4, decimal_places=2)
    nouvelle_valeur = models.DecimalField(max_digits=4, decimal_places=2)
    modifiee_par = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, related_name="+"
    )
    reclamation = models.ForeignKey(
        "Reclamation", on_delete=models.SET_NULL, null=True, blank=True, related_name="+"
    )
    commentaire = models.CharField(max_length=255, blank=True)
    modifiee_le = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-modifiee_le"]


class PeriodeReclamation(models.Model):
    """Fenêtre pendant laquelle les étudiants peuvent déposer des réclamations.

    Une seule période peut être ouverte à la fois (contrainte en base).
    """

    libelle = models.CharField(max_length=120)
    semestre = models.CharField(max_length=2, choices=Matiere.Semestre.choices, blank=True)
    date_fin_prevue = models.DateTimeField(null=True, blank=True)
    est_ouverte = models.BooleanField(default=False)
    ouverte_le = models.DateTimeField(null=True, blank=True)
    fermee_le = models.DateTimeField(null=True, blank=True)
    creee_par = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, related_name="+"
    )
    creee_le = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = "période de réclamation"
        ordering = ["-creee_le"]
        constraints = [
            models.UniqueConstraint(
                fields=["est_ouverte"],
                condition=Q(est_ouverte=True),
                name="une_seule_periode_ouverte",
            ),
        ]

    @classmethod
    def active(cls):
        return cls.objects.filter(est_ouverte=True).first()

    def __str__(self):
        return self.libelle


class Reclamation(models.Model):
    class Statut(models.TextChoices):
        EN_ATTENTE = "EN_ATTENTE", "En attente"
        ACCEPTEE = "ACCEPTEE", "Traitée — note modifiée"
        REJETEE = "REJETEE", "Traitée — rejetée"

    etudiant = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="reclamations"
    )
    note = models.ForeignKey(Note, on_delete=models.CASCADE, related_name="reclamations")
    periode = models.ForeignKey(
        PeriodeReclamation, on_delete=models.PROTECT, related_name="reclamations"
    )
    motif = models.TextField()
    statut = models.CharField(max_length=12, choices=Statut.choices, default=Statut.EN_ATTENTE)
    reponse = models.TextField(blank=True)
    note_avant = models.DecimalField(max_digits=4, decimal_places=2)
    note_apres = models.DecimalField(max_digits=4, decimal_places=2, null=True, blank=True)
    traitee_par = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True, related_name="+"
    )
    traitee_le = models.DateTimeField(null=True, blank=True)
    creee_le = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = "réclamation"
        ordering = ["-creee_le"]
        constraints = [
            # Une seule réclamation par note et par période.
            models.UniqueConstraint(fields=["note", "periode"], name="reclamation_unique_par_periode"),
        ]

    @property
    def est_traitee(self):
        return self.statut != self.Statut.EN_ATTENTE

    def __str__(self):
        return f"Réclamation #{self.pk} — {self.note}"
