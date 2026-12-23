"""
Données de démonstration : python manage.py seed_demo [--reset]

Comptes étudiants créés : 24001 … 24012 / etudiant123 (identifiant = matricule).
Les comptes scolarité (@supnum.mr) sont créés par la migration comptes 0003 :
chacun crée son mot de passe sur la page /inscription.
"""
import random
from decimal import Decimal

from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand
from django.db import transaction

from reclamations import services
from reclamations.models import Matiere, Note, PeriodeReclamation, Reclamation

Utilisateur = get_user_model()

ETUDIANTS = [
    ("Mohamed", "Ould Ahmed", "DSI"), ("Aïcha", "Mint Sidi", "DSI"),
    ("Cheikh", "Ould Mohamed", "RSS"), ("Mariem", "Mint Abdallahi", "DSI"),
    ("Ahmed", "Ould Cheikh", "CNM"), ("Fatimetou", "Mint Ely", "RSS"),
    ("Sidi", "Ould Brahim", "DSI"), ("Khadijetou", "Mint Moctar", "CNM"),
    ("Abdallahi", "Ould Salem", "RSS"), ("Zeinabou", "Mint Ahmedou", "DSI"),
    ("Moussa", "Ba", "CNM"), ("Aminata", "Sy", "DSI"),
]

MATIERES = [
    ("DEV110", "Algorithmique et programmation", "S1", 6),
    ("MAT111", "Analyse mathématique", "S1", 4),
    ("SYS112", "Architecture des ordinateurs", "S1", 4),
    ("COM113", "Techniques de communication", "S1", 2),
    ("DEV310", "Développement web avancé", "S3", 6),
    ("BDD311", "Bases de données relationnelles", "S3", 5),
    ("RES312", "Réseaux informatiques", "S3", 4),
    ("PRJ313", "Gestion de projet", "S3", 3),
]

MOTIFS = [
    "Je pense qu'une partie de l'exercice 3 n'a pas été comptée lors de la correction.",
    "Erreur de report : ma note de TP n'apparaît pas dans la moyenne.",
    "J'ai été présent à l'examen mais la note indique une absence.",
    "Le barème de la question 2 ne semble pas avoir été appliqué à ma copie.",
    "Je souhaite consulter ma copie : la note me paraît très inférieure à mon travail.",
    "Erreur dans le calcul de la moyenne entre le contrôle continu et l'examen.",
]


class Command(BaseCommand):
    help = "Crée des données de démonstration pour SupNum Réclamations."

    def add_arguments(self, parser):
        parser.add_argument("--reset", action="store_true", help="Supprime d'abord les données existantes.")

    @transaction.atomic
    def handle(self, *args, reset=False, **options):
        rng = random.Random(42)
        if reset:
            Reclamation.objects.all().delete()
            PeriodeReclamation.objects.all().delete()
            Note.objects.all().delete()
            Matiere.objects.all().delete()
            # Seuls les étudiants sont supprimés : les comptes scolarité sont conservés.
            Utilisateur.objects.filter(role=Utilisateur.Role.ETUDIANT).delete()

        sco = Utilisateur.objects.filter(role=Utilisateur.Role.SCOLARITE).order_by("date_joined").first()
        if sco is None:
            self.stderr.write("Aucun compte scolarité : lancez d'abord « python manage.py migrate ».")
            return

        etudiants = []
        for i, (prenom, nom, filiere) in enumerate(ETUDIANTS, start=1):
            matricule = f"24{i:03d}"
            u, cree = Utilisateur.objects.get_or_create(
                username=matricule,
                defaults={"first_name": prenom, "last_name": nom, "matricule": matricule,
                          "filiere": filiere, "role": Utilisateur.Role.ETUDIANT},
            )
            if cree:
                u.set_password("etudiant123")
                u.save()
            etudiants.append(u)

        matieres = [
            Matiere.objects.get_or_create(code=c, defaults={"intitule": i, "semestre": s, "credits": cr})[0]
            for c, i, s, cr in MATIERES
        ]

        for e in etudiants:
            for m in matieres:
                valeur = Decimal(str(round(min(20, max(2, rng.gauss(11.5, 3.5))) * 4) / 4))
                Note.objects.get_or_create(etudiant=e, matiere=m, defaults={"valeur": valeur})

        if not PeriodeReclamation.objects.exists():
            ancienne = PeriodeReclamation.objects.create(libelle="Session S1 — rattrapage", semestre="S1",
                                                         creee_par=sco)
            services.ouvrir_periode(ancienne)
            self._reclamations(rng, etudiants, "S1", 6)
            services.fermer_periode(ancienne)
            for r in Reclamation.objects.filter(periode=ancienne):
                if rng.random() < 0.5:
                    services.traiter_reclamation(r, sco, "ACCEPTEE", "Erreur de report corrigée.",
                                                 min(Decimal(20), r.note.valeur + Decimal("1.5")))
                else:
                    services.traiter_reclamation(r, sco, "REJETEE",
                                                 "Après vérification de la copie, la note est confirmée.")

            courante = PeriodeReclamation.objects.create(libelle="Session normale S3", semestre="S3",
                                                         creee_par=sco)
            services.ouvrir_periode(courante)
            self._reclamations(rng, etudiants, "S3", 9)

        self.stdout.write(self.style.SUCCESS(
            "Données prêtes. Étudiants : 24001…24012 / etudiant123. "
            "Scolarité : s'inscrire sur /inscription."
        ))

    def _reclamations(self, rng, etudiants, semestre, nombre):
        notes = list(Note.objects.filter(etudiant__in=etudiants, matiere__semestre=semestre))
        for note in rng.sample(notes, nombre):
            services.deposer_reclamation(note.etudiant, note, rng.choice(MOTIFS))
