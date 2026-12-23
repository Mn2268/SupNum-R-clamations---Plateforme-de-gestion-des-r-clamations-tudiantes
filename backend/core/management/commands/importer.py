import csv
from django.core.management.base import BaseCommand, CommandError
from django.contrib.auth.models import User
from core.models import Etudiant, Module, Note


class Command(BaseCommand):
    help = "Importe un fichier CSV : etudiants, modules ou notes"

    def add_arguments(self, parser):
        parser.add_argument('type', choices=['etudiants', 'modules', 'notes'])
        parser.add_argument('fichier')

    def handle(self, *args, **o):
        with open(o['fichier'], newline='', encoding='utf-8-sig') as f:
            lignes = list(csv.DictReader(f))
        n = 0
        for i, r in enumerate(lignes, start=2):
            try:
                getattr(self, o['type'])(r)
                n += 1
            except Exception as e:
                self.stderr.write(f"Ligne {i} ignorée : {e}")
        self.stdout.write(self.style.SUCCESS(f"{n} ligne(s) importée(s)"))

    def etudiants(self, r):
        user, cree = User.objects.get_or_create(
            username=r['matricule'],
            defaults={'first_name': r['prenom'], 'last_name': r['nom'], 'email': r['email']})
        if cree:
            user.set_password(r['nni'])   # mot de passe par défaut = NNI
            user.save()
        e = Etudiant(user=user, matricule=r['matricule'], nni=r['nni'],
                     niveau=r['niveau'], filiere=r['filiere'])
        e.clean()
        Etudiant.objects.update_or_create(
            matricule=r['matricule'],
            defaults={'user': user, 'nni': r['nni'],
                      'niveau': r['niveau'], 'filiere': r['filiere']})

    def modules(self, r):
        Module.objects.update_or_create(code=r['code'], defaults={
            'nom': r['nom'], 'coefficient': int(r['coefficient']),
            'niveau': r['niveau'], 'filiere': r['filiere']})

    def notes(self, r):
        Note.objects.update_or_create(
            etudiant=Etudiant.objects.get(matricule=r['matricule']),
            module=Module.objects.get(code=r['code_module']),
            type=r['type'], defaults={'valeur': r['valeur']})