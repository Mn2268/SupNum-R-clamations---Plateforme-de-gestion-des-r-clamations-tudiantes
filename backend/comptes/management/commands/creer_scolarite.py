import getpass

from django.contrib.auth.models import User
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction
from django.db.models import Q

from core.models import Scolarite


class Command(BaseCommand):
    help = "Crée un compte agent de scolarité (connexion par e-mail)."

    def add_arguments(self, parser):
        parser.add_argument('--email', required=True)
        parser.add_argument('--prenom', default='')
        parser.add_argument('--nom', default='')
        parser.add_argument('--password', help="Si absent, demandé au clavier.")

    @transaction.atomic
    def handle(self, *args, **o):
        email = o['email'].strip().lower()
        if User.objects.filter(Q(email__iexact=email) | Q(username__iexact=email)).exists():
            raise CommandError("Un compte avec cet e-mail existe déjà.")
        password = o.get('password') or getpass.getpass("Mot de passe : ")
        if not password:
            raise CommandError("Mot de passe vide.")
        user = User(username=email, email=email, first_name=o['prenom'], last_name=o['nom'])
        user.set_password(password)
        user.save()
        Scolarite.objects.create(user=user)
        self.stdout.write(self.style.SUCCESS(f"Agent de scolarité {email} créé."))
