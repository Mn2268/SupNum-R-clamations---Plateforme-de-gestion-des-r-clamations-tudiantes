"""
Crée les comptes du service de la scolarité, SANS mot de passe.

Chaque personne définit (et confirme) son mot de passe à sa première
connexion, via /api/auth/definir-mot-de-passe/.
"""
from django.contrib.auth.hashers import make_password
from django.db import migrations

COMPTES = [
    ("yahjeb.khatraty@supnum.mr", "Yahjeb", "Khatraty"),
    ("meya.harone@supnum.mr", "Meya", "Harone"),
    ("mohamed.esseissah@supnum.mr", "Mohamed", "Esseissah"),
    ("mamadou.diallo@supnum.mr", "Mamadou", "Diallo"),
]


def creer(apps, schema_editor):
    Utilisateur = apps.get_model("comptes", "Utilisateur")
    for email, prenom, nom in COMPTES:
        Utilisateur.objects.get_or_create(
            username=email,
            defaults={
                "email": email,
                "first_name": prenom,
                "last_name": nom,
                "role": "SCOLARITE",
                # make_password(None) = mot de passe inutilisable (compte à activer).
                "password": make_password(None),
            },
        )


def supprimer(apps, schema_editor):
    Utilisateur = apps.get_model("comptes", "Utilisateur")
    Utilisateur.objects.filter(username__in=[c[0] for c in COMPTES]).delete()


class Migration(migrations.Migration):
    dependencies = [("comptes", "0002_email_unique")]
    operations = [migrations.RunPython(creer, supprimer)]
