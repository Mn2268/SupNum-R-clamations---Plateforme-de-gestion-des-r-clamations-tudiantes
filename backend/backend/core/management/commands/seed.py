from datetime import timedelta
from django.contrib.auth.models import User
from django.core.management.base import BaseCommand
from django.utils import timezone
from core.models import (Etudiant, Scolarite, Module, Matiere, Note,
                            PeriodeReclamation)

ETUDIANTS = [
    ("E001", "Ahmed", "Mohamed", "1111111111", "L3", "DSI"),
    ("E002", "Mariem", "Salem", "2222222222", "L3", "RSS"),
    ("E003", "Sidi", "Ali", "3333333333", "M1", "CS"),
]
MODULES = [
    ("DPR5", "Développement Personnel", "S5", "L3", ""),
    ("BWC5", "Big data, Webservices et Cloud", "S5", "L3", ""),
]
MATIERES = [
    ("DPR510", "Communication", 4, "DPR5"),
    ("DPR511", "Anglais", 4, "DPR5"),
    ("DPR512", "Entrepreneuriat", 2, "DPR5"),
    ("BWC510", "Architecture SOA et webservices", 3, "BWC5"),
    ("BWC511", "Framework et technologies Big Data", 3, "BWC5"),
    ("BWC512", "Virtualisation et Cloud", 2, "BWC5"),
]
NOTES = [
    ("E001", "DPR510", "EXAMEN", 8), ("E001", "DPR510", "DEVOIR_ECRIT", 12),
    ("E001", "BWC510", "EXAMEN", 14), ("E001", "BWC510", "DEVOIR_PRATIQUE", 15),
    ("E002", "DPR511", "EXAMEN", 10),
]


class Command(BaseCommand):
    help = "Crée des données de test (scolarité, étudiants, modules, matières, notes, période)"

    def handle(self, *args, **options):
        u, cree = User.objects.get_or_create(
            username="scolarite", defaults={"email": "scolarite@example.com"})
        if cree:
            u.set_password("scolarite123")
            u.save()
        Scolarite.objects.get_or_create(user=u)

        for mat, nom, prenom, nni, niv, fil in ETUDIANTS:
            u, cree = User.objects.get_or_create(username=mat, defaults={
                "first_name": prenom, "last_name": nom,
                "email": f"{prenom.lower()}@example.com"})
            if cree:
                u.set_password(nni)   # mot de passe par défaut = NNI
                u.save()
            Etudiant.objects.get_or_create(matricule=mat, defaults={
                "user": u, "nni": nni, "niveau": niv, "filiere": fil})

        for code, nom, sem, niv, fil in MODULES:
            Module.objects.get_or_create(code=code, defaults={
                "nom": nom, "semestre": sem, "niveau": niv, "filiere": fil})

        for code, nom, credit, mod in MATIERES:
            Matiere.objects.get_or_create(code=code, defaults={
                "nom": nom, "credit": credit,
                "module": Module.objects.get(code=mod)})

        for mat, code, type_, val in NOTES:
            Note.objects.update_or_create(
                etudiant=Etudiant.objects.get(matricule=mat),
                matiere=Matiere.objects.get(code=code), type=type_,
                defaults={"valeur": val})

        maintenant = timezone.now()
        if not PeriodeReclamation.objects.filter(date_fin__gt=maintenant).exists():
            PeriodeReclamation.objects.create(
                date_debut=maintenant - timedelta(hours=1),
                date_fin=maintenant + timedelta(days=7))

        self.stdout.write(self.style.SUCCESS("Données de test créées."))