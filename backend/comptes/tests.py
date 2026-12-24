from io import StringIO

from django.contrib.auth.models import User
from django.core.cache import cache
from django.core.management import call_command
from django.test import TestCase
from rest_framework.test import APIClient

from core.models import Etudiant


class BaseTest(TestCase):
    """Utilise les données du seed : E001 / 1111111111, E002 / 2222222222, scolarite / scolarite123."""

    def setUp(self):
        cache.clear()   # remet à zéro la limite de 10 essais / minute
        call_command('seed', stdout=StringIO())
        self.client = APIClient()

    def login(self, ident, mdp, cle='identifier'):
        return self.client.post('/api/login/', {cle: ident, 'password': mdp}, format='json')

    def connecter(self, ident, mdp):
        r = self.login(ident, mdp)
        self.assertEqual(r.status_code, 200, r.data)
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {r.data['access']}")
        return r


class ConnexionTests(BaseTest):
    def test_matricule_et_nni(self):
        r = self.login('E001', '1111111111')
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r.data['user']['role'], 'etudiant')
        self.assertEqual(r.data['user'], r.data['utilisateur'])
        self.assertFalse(r.data['user']['mot_de_passe_modifie'])
        self.assertIsNotNone(r.data['user']['rappel_mot_de_passe'])
        self.assertNotIn('1111111111', str(r.data))          # le NNI n'est jamais renvoyé

    def test_matricule_minuscules(self):
        self.assertEqual(self.login('e001', '1111111111').status_code, 200)

    def test_email(self):
        email = User.objects.get(username='E001').email
        self.assertEqual(self.login(email.upper(), '1111111111', cle='identifiant').status_code, 200)

    def test_matricule_different_du_username(self):
        """Connexion par matricule même si le username du compte est différent."""
        u = User.objects.create_user('compte-x', 'x@supnum.mr', '4444444444')
        Etudiant.objects.create(user=u, matricule='X100', nni='4444444444', niveau='L1', filiere='DSI')
        self.assertEqual(self.login('X100', '4444444444').status_code, 200)

    def test_refus(self):
        self.assertEqual(self.login('E001', 'faux').status_code, 401)
        self.assertEqual(self.login('INCONNU', 'x').status_code, 401)
        self.assertEqual(self.client.post('/api/login/', {}, format='json').status_code, 401)

    def test_compte_desactive(self):
        User.objects.filter(username='E001').update(is_active=False)
        self.assertEqual(self.login('E001', '1111111111').status_code, 401)

    def test_scolarite(self):
        r = self.login('scolarite', 'scolarite123')
        self.assertEqual(r.data['user']['role'], 'scolarite')
        self.assertNotIn('rappel_mot_de_passe', r.data['user'])

    def test_moi(self):
        self.assertEqual(self.client.get('/api/moi/').status_code, 401)
        self.connecter('E001', '1111111111')
        r = self.client.get('/api/moi/')
        self.assertEqual(r.data['matricule'], 'E001')

    def test_deconnexion(self):
        refresh = self.connecter('E001', '1111111111').data['refresh']
        self.assertEqual(self.client.post('/api/logout/', {'refresh': refresh}).status_code, 200)
        r = self.client.post('/api/token/refresh/', {'refresh': refresh}, format='json')
        self.assertEqual(r.status_code, 401)

    def test_limite_essais(self):
        for _ in range(10):
            self.login('E001', 'faux')
        self.assertEqual(self.login('E001', '1111111111').status_code, 429)


class MotDePasseTests(BaseTest):
    url = '/api/changer-mot-de-passe/'

    def changer(self, ancien, nouveau, confirmation=None):
        data = {'ancien': ancien, 'nouveau': nouveau}
        if confirmation is not None:
            data['confirmation'] = confirmation
        return self.client.post(self.url, data, format='json')

    def test_changement_ok(self):
        self.connecter('E001', '1111111111')
        r = self.changer('1111111111', 'Supnum#2026', 'Supnum#2026')
        self.assertEqual(r.status_code, 200, r.data)
        self.assertTrue(Etudiant.objects.get(matricule='E001').mot_de_passe_modifie)
        self.assertEqual(self.login('E001', '1111111111').status_code, 401)
        r = self.login('E001', 'Supnum#2026')
        self.assertEqual(r.status_code, 200)
        self.assertIsNone(r.data['user']['rappel_mot_de_passe'])

    def test_sans_confirmation_reste_compatible(self):
        self.connecter('E001', '1111111111')
        self.assertEqual(self.changer('1111111111', 'Supnum#2026').status_code, 200)

    def test_refus(self):
        self.connecter('E001', '1111111111')
        self.assertIn('ancien', self.changer('faux', 'Supnum#2026').data)
        self.assertIn('confirmation', self.changer('1111111111', 'Supnum#2026', 'Autre#2026').data)
        self.assertIn('nouveau', self.changer('1111111111', '123').data)
        self.assertIn('nouveau', self.changer('1111111111', '1111111111').data)

    def test_non_connecte(self):
        self.assertEqual(self.client.post(self.url, {}).status_code, 401)


class GestionComptesTests(BaseTest):
    url = '/api/comptes/etudiants/'

    def test_reserve_a_la_scolarite(self):
        self.assertEqual(self.client.get(self.url).status_code, 401)
        self.connecter('E001', '1111111111')
        self.assertEqual(self.client.get(self.url).status_code, 403)

    def test_liste_et_filtres(self):
        self.connecter('scolarite', 'scolarite123')
        r = self.client.get(self.url)
        self.assertEqual([e['matricule'] for e in r.data], ['E001', 'E002', 'E003'])
        self.assertNotIn('nni', r.data[0])
        r = self.client.get(self.url, {'filiere': 'RSS'})
        self.assertEqual([e['matricule'] for e in r.data], ['E002'])

    def test_creation_mot_de_passe_nni(self):
        self.connecter('scolarite', 'scolarite123')
        r = self.client.post(self.url, {
            'matricule': 'e010', 'nni': '5555555555', 'prenom': 'Sidi', 'nom': 'Ali',
            'email': 'Sidi.Ali@supnum.mr', 'niveau': 'L3', 'filiere': 'DSI'}, format='json')
        self.assertEqual(r.status_code, 201, r.data)
        self.assertEqual(r.data['matricule'], 'E010')
        self.client.credentials()
        self.assertEqual(self.login('E010', '5555555555').status_code, 200)
        self.assertEqual(self.login('sidi.ali@supnum.mr', '5555555555').status_code, 200)

    def test_creation_refusee(self):
        self.connecter('scolarite', 'scolarite123')
        r = self.client.post(self.url, {
            'matricule': 'E001', 'nni': '1111111111', 'email': User.objects.get(username='E001').email,
            'niveau': 'M1', 'filiere': 'DSI'}, format='json')
        self.assertEqual(r.status_code, 400)
        for champ in ('matricule', 'nni', 'email'):
            self.assertIn(champ, r.data)
        r = self.client.post(self.url, {
            'matricule': 'E011', 'nni': '6', 'email': 'e011@supnum.mr',
            'niveau': 'M1', 'filiere': 'DSI'}, format='json')
        self.assertIn('filiere', r.data)

    def test_reinitialiser_mot_de_passe(self):
        e = Etudiant.objects.get(matricule='E001')
        e.user.set_password('Supnum#2026')
        e.user.save()
        e.mot_de_passe_modifie = True
        e.save()
        self.connecter('scolarite', 'scolarite123')
        r = self.client.post(f'{self.url}{e.pk}/reinitialiser-mot-de-passe/')
        self.assertEqual(r.status_code, 200)
        e.refresh_from_db()
        self.assertFalse(e.mot_de_passe_modifie)
        self.client.credentials()
        self.assertEqual(self.login('E001', '1111111111').status_code, 200)

    def test_suppression(self):
        self.connecter('scolarite', 'scolarite123')
        e = Etudiant.objects.get(matricule='E003')
        self.assertEqual(self.client.delete(f'{self.url}{e.pk}/').status_code, 204)
        self.assertFalse(User.objects.filter(username='E003').exists())


class CommandeTests(BaseTest):
    def test_creer_scolarite(self):
        call_command('creer_scolarite', email='Agent@supnum.mr', password='Agent#2026',
                     stdout=StringIO())
        r = self.login('agent@supnum.mr', 'Agent#2026')
        self.assertEqual(r.data['user']['role'], 'scolarite')
