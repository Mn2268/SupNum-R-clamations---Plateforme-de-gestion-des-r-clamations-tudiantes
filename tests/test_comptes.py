"""
Tests des comptes scolarité : connexion par email, première connexion, ajout d'admins.

Lancer depuis backend/ :  python manage.py test ../tests
"""
from django.contrib.auth import get_user_model
from django.core.cache import cache
from rest_framework.test import APITestCase

Utilisateur = get_user_model()
EMAILS_INITIAUX = [
    "yahjeb.khatraty@supnum.mr", "meya.harone@supnum.mr",
    "mohamed.esseissah@supnum.mr", "mamadou.diallo@supnum.mr",
]
MDP = "Reclam-2026!"


class ComptesTests(APITestCase):
    def setUp(self):
        cache.clear()  # remet à zéro la limitation de tentatives

    def definir(self, email, mdp=MDP, confirmation=None):
        return self.client.post("/api/auth/definir-mot-de-passe/", {
            "email": email, "mot_de_passe": mdp, "confirmation": confirmation or mdp,
        })

    def test_les_quatre_comptes_existent_sans_mot_de_passe(self):
        comptes = Utilisateur.objects.filter(email__in=EMAILS_INITIAUX, role="SCOLARITE")
        self.assertEqual(comptes.count(), 4)
        self.assertFalse(any(u.has_usable_password() for u in comptes))

    def test_premiere_connexion_puis_connexion_par_email(self):
        r = self.definir("Meya.Harone@supnum.mr")
        self.assertEqual(r.status_code, 200, r.data)
        self.assertIn("access", r.data)
        r = self.client.post("/api/auth/connexion/", {"username": "MEYA.HARONE@supnum.mr", "password": MDP})
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r.data["utilisateur"]["role"], "SCOLARITE")

    def test_confirmation_differente(self):
        r = self.definir("meya.harone@supnum.mr", confirmation="Autre-chose-99")
        self.assertEqual(r.status_code, 400)
        self.assertIn("confirmation", r.data)

    def test_mot_de_passe_trop_faible(self):
        r = self.definir("meya.harone@supnum.mr", mdp="1234")
        self.assertEqual(r.status_code, 400)
        self.assertIn("mot_de_passe", r.data)

    def test_impossible_de_redefinir_un_mot_de_passe_deja_choisi(self):
        self.definir("meya.harone@supnum.mr")
        r = self.definir("meya.harone@supnum.mr", mdp="Pirate-2026!")
        self.assertEqual(r.status_code, 400)
        self.assertEqual(r.data["code"], "deja_inscrit")
        # Le mot de passe d'origine reste valable, celui du « pirate » non.
        self.assertTrue(Utilisateur.objects.get(email="meya.harone@supnum.mr").check_password(MDP))

    def test_email_inconnu_refuse(self):
        self.assertEqual(self.definir("inconnu@supnum.mr").status_code, 400)

    def test_connexion_avant_activation_indique_compte_non_active(self):
        r = self.client.post("/api/auth/connexion/", {"username": "Meya.Harone@supnum.mr", "password": "nimporte"})
        self.assertEqual(r.status_code, 400)
        self.assertEqual(r.data["code"], "compte_non_active")
        self.assertEqual(r.data["email"], "meya.harone@supnum.mr")

    def test_mauvais_mot_de_passe_apres_activation(self):
        self.definir("meya.harone@supnum.mr")
        r = self.client.post("/api/auth/connexion/", {"username": "meya.harone@supnum.mr", "password": "faux-faux-faux"})
        self.assertEqual(r.status_code, 401)


class AjoutAdminTests(APITestCase):
    def setUp(self):
        cache.clear()
        self.admin = Utilisateur.objects.get(email="yahjeb.khatraty@supnum.mr")
        self.client.force_authenticate(self.admin)

    def test_lister_les_admins(self):
        r = self.client.get("/api/scolarite/comptes/")
        self.assertEqual(len(r.data), 4)

    def test_ajouter_un_admin_qui_definit_ensuite_son_mot_de_passe(self):
        r = self.client.post("/api/scolarite/comptes/", {"email": "Nouvel.Admin@supnum.mr", "first_name": "Nouvel"})
        self.assertEqual(r.status_code, 201, r.data)
        self.assertFalse(r.data["mot_de_passe_defini"])
        self.client.force_authenticate(None)
        r = self.client.post("/api/auth/definir-mot-de-passe/", {
            "email": "nouvel.admin@supnum.mr", "mot_de_passe": MDP, "confirmation": MDP})
        self.assertEqual(r.status_code, 200, r.data)

    def test_email_hors_domaine_refuse(self):
        r = self.client.post("/api/scolarite/comptes/", {"email": "pirate@gmail.com"})
        self.assertEqual(r.status_code, 400)

    def test_email_deja_utilise(self):
        r = self.client.post("/api/scolarite/comptes/", {"email": "MEYA.HARONE@supnum.mr"})
        self.assertEqual(r.status_code, 400)

    def test_un_etudiant_ne_peut_pas_ajouter_d_admin(self):
        etu = Utilisateur.objects.create_user("24001", password="x" * 10, role="ETUDIANT", matricule="24001")
        self.client.force_authenticate(etu)
        r = self.client.post("/api/scolarite/comptes/", {"email": "x@supnum.mr"})
        self.assertEqual(r.status_code, 403)
