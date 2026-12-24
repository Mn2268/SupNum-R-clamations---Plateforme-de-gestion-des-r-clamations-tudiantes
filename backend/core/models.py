from django.db import models
from django.contrib.auth.models import User
from django.core.exceptions import ValidationError

NIVEAUX = [(n, n) for n in ('L1', 'L2', 'L3', 'M1', 'M2')]
FILIERES_L = ('DSI', 'RSS', 'DWM', 'IDS', 'ISCA')
FILIERES_M = ('CS', 'DEML')
FILIERES = [(f, f) for f in FILIERES_L + FILIERES_M]


class Etudiant(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE)
    matricule = models.CharField(max_length=20, unique=True)
    nni = models.CharField(max_length=20, unique=True)
    niveau = models.CharField(max_length=2, choices=NIVEAUX)
    filiere = models.CharField(max_length=4, choices=FILIERES)
    mot_de_passe_modifie = models.BooleanField(default=False)

    def clean(self):
        if self.niveau in ('L1', 'L2', 'L3') and self.filiere not in FILIERES_L:
            raise ValidationError("Filière invalide pour ce niveau.")
        if self.niveau in ('M1', 'M2') and self.filiere not in FILIERES_M:
            raise ValidationError("Filière invalide pour ce niveau.")

    def __str__(self):
        return f"{self.matricule} - {self.user.get_full_name()}"


class Scolarite(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE)


# class Module(models.Model):
#     code = models.CharField(max_length=20, unique=True)
#     nom = models.CharField(max_length=100)
#     coefficient = models.PositiveIntegerField(default=1)
#     niveau = models.CharField(max_length=2, choices=NIVEAUX)
#     filiere = models.CharField(max_length=4, choices=FILIERES)

#     def __str__(self):
#         return self.nom


# class Note(models.Model):
#     TYPES = [('DEVOIR_ECRIT', 'Devoir écrit'),
#              ('DEVOIR_PRATIQUE', 'Devoir pratique'),
#              ('EXAMEN', 'Examen')]
#     etudiant = models.ForeignKey(Etudiant, on_delete=models.CASCADE, related_name='notes')
#     module = models.ForeignKey(Module, on_delete=models.CASCADE)
#     type = models.CharField(max_length=20, choices=TYPES)
#     valeur = models.DecimalField(max_digits=4, decimal_places=2)

#     class Meta:
#         unique_together = ('etudiant', 'module', 'type')

class Module(models.Model):
    code = models.CharField(max_length=20, unique=True)        # ex. DPR5
    nom = models.CharField(max_length=150)                     # ex. Développement Personnel
    semestre = models.CharField(max_length=10)                  # ex. S5
    niveau = models.CharField(max_length=10, choices=NIVEAUX)
    # vide = module commun à toutes les filières du niveau
    filiere = models.CharField(max_length=10, choices=FILIERES, blank=True)

    def __str__(self):
        return f"{self.code} - {self.nom}"


class Matiere(models.Model):
    module = models.ForeignKey(Module, on_delete=models.CASCADE, related_name='matieres')
    code = models.CharField(max_length=20, unique=True)        # ex. DPR510
    nom = models.CharField(max_length=150)                     # ex. Communication
    credit = models.PositiveIntegerField(default=1)

    def __str__(self):
        return f"{self.code} - {self.nom}"


class Note(models.Model):
    TYPES = [('DEVOIR_ECRIT', 'Devoir écrit'),
            ('DEVOIR_PRATIQUE', 'Devoir pratique'),
            ('EXAMEN', 'Examen')]
    etudiant = models.ForeignKey(Etudiant, on_delete=models.CASCADE, related_name='notes')
    matiere = models.ForeignKey(Matiere, on_delete=models.CASCADE)
    type = models.CharField(max_length=20, choices=TYPES)
    valeur = models.DecimalField(max_digits=4, decimal_places=2)

    class Meta:
        unique_together = ('etudiant', 'matiere', 'type')


class PeriodeReclamation(models.Model):
    date_debut = models.DateTimeField()
    date_fin = models.DateTimeField()


class Reclamation(models.Model):
    STATUTS = [('EN_COURS', 'En cours'), ('TRAITEE', 'Traitée')]
    note = models.OneToOneField(Note, on_delete=models.CASCADE)
    periode = models.ForeignKey(PeriodeReclamation, on_delete=models.PROTECT)
    description = models.TextField()
    photo = models.ImageField(upload_to='notes/', blank=True)
    statut = models.CharField(max_length=10, choices=STATUTS, default='EN_COURS')
    date_depot = models.DateTimeField(auto_now_add=True)
    date_traitement = models.DateTimeField(null=True, blank=True)


class Historique(models.Model):
    reclamation = models.ForeignKey(Reclamation, on_delete=models.CASCADE)
    scolarite = models.ForeignKey(Scolarite, on_delete=models.PROTECT)
    ancienne_note = models.DecimalField(max_digits=4, decimal_places=2)
    nouvelle_note = models.DecimalField(max_digits=4, decimal_places=2)
    date_modification = models.DateTimeField(auto_now_add=True)


class Notification(models.Model):
    etudiant = models.ForeignKey(Etudiant, on_delete=models.CASCADE)
    message = models.CharField(max_length=255)
    lue = models.BooleanField(default=False)
    date_envoi = models.DateTimeField(auto_now_add=True)