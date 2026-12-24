from django.core.management import call_command
from django.test import TestCase
from rest_framework.test import APIClient
from core.models import Note


class ParcoursTest(TestCase):
    def setUp(self):
        call_command('seed')

    def client_de(self, ident, mdp):
        c = APIClient()
        r = c.post('/api/login/', {'identifier': ident, 'password': mdp}, format='json')
        self.assertEqual(r.status_code, 200)
        c.credentials(HTTP_AUTHORIZATION=f"Bearer {r.data['access']}")
        return c

    def test_parcours(self):
        etu = self.client_de('E001', '1111111111')
        sco = self.client_de('scolarite', 'scolarite123')
        notes = Note.objects.filter(etudiant__matricule='E001')
        examen = notes.filter(type='EXAMEN').first()
        devoir = notes.filter(type='DEVOIR_ECRIT').first()
        demande = {'note': examen.id, 'description': 'Erreur'}

        r = etu.post('/api/reclamations/', demande)
        self.assertEqual(r.status_code, 201)
        self.assertEqual(etu.post('/api/reclamations/', demande).status_code, 400)
        sans_photo = {'note': devoir.id, 'description': 'Erreur'}
        self.assertEqual(etu.post('/api/reclamations/', sans_photo).status_code, 400)

        url = f"/api/reclamations/{r.data['id']}/"
        self.assertEqual(etu.patch(url, {'nouvelle_note': 20}).status_code, 403)
        r = sco.patch(url, {'nouvelle_note': 11})
        self.assertEqual(r.data['statut'], 'TRAITEE')
        examen.refresh_from_db()
        self.assertEqual(examen.valeur, 11)

class GestionTest(TestCase):
    def test_gestion(self):
        call_command('seed')
        c = APIClient()
        r = c.post('/api/login/', {'identifiant': 'scolarite', 'mot_de_passe': 'scolarite123'}, format='json')
        c.credentials(HTTP_AUTHORIZATION=f"Bearer {r.data['access']}")
        etu = {'matricule': 'E009', 'prenom': 'A', 'nom': 'B', 'email': 'a9@example.com',
               'nni': '9999999999', 'niveau': 'L3', 'filiere': 'DSI'}
        self.assertEqual(c.post('/api/etudiants/', etu).status_code, 201)
        self.assertEqual(c.post('/api/etudiants/', etu).status_code, 400)
        data = c.get('/api/etudiants/').data
        note = {'etudiant': data['etudiants'][-1]['id'], 'matiere': data['matieres'][0]['id'],
                'type': 'EXAMEN', 'valeur': '12'}
        self.assertEqual(c.post('/api/saisie-note/', note).status_code, 201)
        self.assertEqual(c.post('/api/saisie-note/', note).status_code, 400)
        self.assertEqual(c.post('/api/periodes/fermer/').status_code, 200)
        self.assertFalse(c.get('/api/periodes/').data['ouverte'])
