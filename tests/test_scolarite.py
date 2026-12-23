"""
Tests de l'API scolarité.

Lancer depuis backend/ :  python manage.py test ../tests
"""
from decimal import Decimal

from django.contrib.auth import get_user_model
from django.core.files.uploadedfile import SimpleUploadedFile
from rest_framework.test import APITestCase

from reclamations import services
from reclamations.models import HistoriqueNote, Matiere, Note, PeriodeReclamation, Reclamation

Utilisateur = get_user_model()
API = "/api/scolarite"


class BaseScolarite(APITestCase):
    def setUp(self):
        self.sco = Utilisateur.objects.create_user("sco", password="motdepasse1", role="SCOLARITE")
        self.etu = Utilisateur.objects.create_user(
            "24001", password="motdepasse1", role="ETUDIANT", matricule="24001",
            first_name="Aïcha", last_name="Mint Sidi",
        )
        self.matiere = Matiere.objects.create(code="DEV110", intitule="Algo", semestre="S1")
        self.note = Note.objects.create(etudiant=self.etu, matiere=self.matiere, valeur=Decimal("9.5"))
        self.client.force_authenticate(self.sco)

    def periode_ouverte(self, **kw):
        p = PeriodeReclamation.objects.create(libelle="Session", **kw)
        return services.ouvrir_periode(p)


class AuthentificationTests(APITestCase):
    def test_connexion_renvoie_jetons_et_role(self):
        Utilisateur.objects.create_user("sco", password="motdepasse1", role="SCOLARITE")
        r = self.client.post("/api/auth/connexion/", {"username": "sco", "password": "motdepasse1"})
        self.assertEqual(r.status_code, 200)
        self.assertIn("access", r.data)
        self.assertEqual(r.data["utilisateur"]["role"], "SCOLARITE")

    def test_mauvais_mot_de_passe(self):
        Utilisateur.objects.create_user("sco", password="motdepasse1", role="SCOLARITE")
        r = self.client.post("/api/auth/connexion/", {"username": "sco", "password": "faux"})
        self.assertEqual(r.status_code, 401)

    def test_etudiant_refuse_sur_api_scolarite(self):
        etu = Utilisateur.objects.create_user("24001", password="x" * 8, role="ETUDIANT", matricule="24001")
        self.client.force_authenticate(etu)
        self.assertEqual(self.client.get(f"{API}/notes/").status_code, 403)

    def test_anonyme_refuse(self):
        self.assertEqual(self.client.get(f"{API}/notes/").status_code, 401)


class NotesTests(BaseScolarite):
    def test_modifier_note_cree_historique(self):
        r = self.client.patch(f"{API}/notes/{self.note.pk}/", {"valeur": "12.25"}, format="json")
        self.assertEqual(r.status_code, 200, r.data)
        self.assertEqual(Decimal(r.data["valeur"]), Decimal("12.25"))
        h = HistoriqueNote.objects.get(note=self.note)
        self.assertEqual(h.ancienne_valeur, Decimal("9.5"))

    def test_note_hors_bornes(self):
        r = self.client.patch(f"{API}/notes/{self.note.pk}/", {"valeur": "21"}, format="json")
        self.assertEqual(r.status_code, 400)

    def test_note_finale_verrouillee(self):
        self.note.statut = Note.Statut.FINALE
        self.note.save()
        r = self.client.patch(f"{API}/notes/{self.note.pk}/", {"valeur": "15"}, format="json")
        self.assertEqual(r.status_code, 400)
        self.assertEqual(r.data["code"], "note_verrouillee")

    def test_import_csv(self):
        Utilisateur.objects.create_user("24002", password="x" * 8, role="ETUDIANT", matricule="24002")
        csv = "matricule;code_matiere;note\n24001;DEV110;14\n24002;dev110;11,5\n99999;DEV110;10\n"
        f = SimpleUploadedFile("notes.csv", csv.encode(), content_type="text/csv")
        r = self.client.post(f"{API}/notes/importer/", {"fichier": f}, format="multipart")
        self.assertEqual(r.status_code, 200, r.data)
        self.assertEqual((r.data["crees"], r.data["modifiees"], len(r.data["erreurs"])), (1, 1, 1))
        self.note.refresh_from_db()
        self.assertEqual(self.note.valeur, Decimal("14"))

    def test_filtre_par_recherche(self):
        r = self.client.get(f"{API}/notes/", {"q": "mint"})
        self.assertEqual(len(r.data), 1)


class PeriodeTests(BaseScolarite):
    def test_ouvrir_et_fermer(self):
        p = PeriodeReclamation.objects.create(libelle="S1")
        r = self.client.post(f"{API}/periodes/{p.pk}/ouvrir/")
        self.assertTrue(r.data["est_ouverte"])
        r = self.client.post(f"{API}/periodes/{p.pk}/fermer/")
        self.assertFalse(r.data["est_ouverte"])

    def test_une_seule_periode_ouverte(self):
        self.periode_ouverte()
        p2 = PeriodeReclamation.objects.create(libelle="Autre")
        r = self.client.post(f"{API}/periodes/{p2.pk}/ouvrir/")
        self.assertEqual(r.status_code, 400)
        self.assertEqual(r.data["code"], "periode_deja_ouverte")


class ReclamationTests(BaseScolarite):
    def setUp(self):
        super().setUp()
        self.periode = self.periode_ouverte()
        self.rec = services.deposer_reclamation(self.etu, self.note, "Exercice 3 oublié")

    def test_accepter_modifie_la_note(self):
        r = self.client.post(
            f"{API}/reclamations/{self.rec.pk}/traiter/",
            {"decision": "ACCEPTEE", "nouvelle_valeur": "11", "reponse": "Corrigé"}, format="json",
        )
        self.assertEqual(r.status_code, 200, r.data)
        self.assertEqual(r.data["statut"], "ACCEPTEE")
        self.note.refresh_from_db()
        self.assertEqual(self.note.valeur, Decimal("11"))
        self.assertEqual(HistoriqueNote.objects.get().reclamation_id, self.rec.pk)

    def test_rejet_exige_une_reponse(self):
        r = self.client.post(f"{API}/reclamations/{self.rec.pk}/traiter/", {"decision": "REJETEE"}, format="json")
        self.assertEqual(r.status_code, 400)

    def test_double_traitement_refuse(self):
        url = f"{API}/reclamations/{self.rec.pk}/traiter/"
        self.client.post(url, {"decision": "REJETEE", "reponse": "Non"}, format="json")
        r = self.client.post(url, {"decision": "REJETEE", "reponse": "Non"}, format="json")
        self.assertEqual(r.data["code"], "deja_traitee")

    def test_filtre_statut(self):
        self.assertEqual(len(self.client.get(f"{API}/reclamations/", {"statut": "EN_ATTENTE"}).data), 1)
        self.assertEqual(len(self.client.get(f"{API}/reclamations/", {"statut": "TRAITEE"}).data), 0)


class PublicationTests(BaseScolarite):
    def test_refus_si_periode_ouverte(self):
        self.periode_ouverte()
        r = self.client.post(f"{API}/notes/publier/", {}, format="json")
        self.assertEqual(r.data["code"], "periode_ouverte")

    def test_refus_si_reclamations_en_attente_sauf_forcer(self):
        p = self.periode_ouverte()
        services.deposer_reclamation(self.etu, self.note, "motif")
        services.fermer_periode(p)
        r = self.client.post(f"{API}/notes/publier/", {}, format="json")
        self.assertEqual(r.data["code"], "reclamations_en_attente")
        r = self.client.post(f"{API}/notes/publier/", {"forcer": True}, format="json")
        self.assertEqual(r.data["publiees"], 1)

    def test_publication_par_semestre(self):
        m3 = Matiere.objects.create(code="DEV310", intitule="Web", semestre="S3")
        Note.objects.create(etudiant=self.etu, matiere=m3, valeur=12)
        r = self.client.post(f"{API}/notes/publier/", {"semestre": "S3"}, format="json")
        self.assertEqual(r.data["publiees"], 1)
        self.note.refresh_from_db()
        self.assertEqual(self.note.statut, Note.Statut.PROVISOIRE)

    def test_tableau_de_bord(self):
        r = self.client.get(f"{API}/tableau-de-bord/")
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r.data["notes"]["provisoires"], 1)
