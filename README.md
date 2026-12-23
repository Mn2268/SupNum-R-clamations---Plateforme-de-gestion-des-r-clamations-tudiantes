# SupNum Réclamations — Plateforme de gestion des réclamations étudiantes

Backend **Django REST** (API, authentification JWT) + frontend **React (Vite)**.

## Démarrage rapide

### 1. Backend (port 8000)

```bash
cd backend
python -m venv venv
venv\Scripts\activate            # Windows  (Linux/macOS : source venv/bin/activate)
pip install -r requirements.txt
python manage.py migrate
python manage.py seed_demo       # données de démonstration (--reset pour repartir de zéro)
python manage.py runserver
```

### 2. Frontend (port 5173)

```bash
cd frontend
npm install
npm run dev
```

Ouvrir http://localhost:5173. En développement, Vite relaie `/api` vers Django : aucune configuration CORS n'est nécessaire.

### Comptes

**Scolarité (administrateurs)** : créés par la migration `comptes/0003`, **sans mot de passe** :

- yahjeb.khatraty@supnum.mr
- meya.harone@supnum.mr
- mohamed.esseissah@supnum.mr
- mamadou.diallo@supnum.mr

L'accès se fait par une page unique, **« Inscription scolarité »** (http://localhost:5173/inscription) :
email, mot de passe, confirmation, puis **« S'inscrire »**.
- Email connu, pas encore inscrit : le mot de passe est créé (8 caractères minimum, pas uniquement des chiffres,
  pas un mot de passe courant), puis l'accueil de la scolarité (tableau de bord) s'affiche.
- Email déjà inscrit : le même formulaire vérifie le mot de passe et ouvre directement le tableau de bord.

Un email inconnu ne peut pas s'inscrire. Un administrateur connecté peut en ajouter un autre (page **Administrateurs**,
email en `@supnum.mr` obligatoire) ; le nouveau compte s'inscrit ensuite de la même façon.

Le tableau de bord suit le parcours : **traiter les réclamations reçues → clôturer la période → envoyer les notes finales**.

**Étudiants (démo)** : `24001` … `24012`, mot de passe `etudiant123` (créés par `seed_demo`).

Admin Django : `python manage.py createsuperuser`, puis http://localhost:8000/admin/

### Tests

```bash
cd backend
python manage.py test ../tests
```

## Organisation du code

```
backend/
  core/            configuration Django (settings, urls, gestionnaire d'erreurs)
  comptes/         Utilisateur (rôle ETUDIANT / SCOLARITE), connexion JWT, permissions
  reclamations/
    models.py            ⚠ modèles PARTAGÉS (Matiere, Note, PeriodeReclamation, Reclamation, HistoriqueNote)
    services.py          ⚠ règles métier PARTAGÉES — à appeler depuis les vues
    views_scolarite.py   API scolarité   → /api/scolarite/
    views_etudiant.py    API étudiant    → /api/etudiant/   (à faire)
frontend/src/
  common/          api.js (client HTTP + JWT), AuthContext, composants UI partagés
  pages/auth/      Connexion
  pages/scolarite/ Espace scolarité
  pages/etudiant/  Espace étudiant (à faire)
tests/             tests de l'API
```

**Règle d'équipe :** chacun travaille dans ses propres fichiers (`views_<partie>.py`, `pages/<partie>/`).
Toute modification de `models.py` ou `services.py` crée une migration ou change une règle commune : prévenir l'équipe avant.

## Cycle de vie d'une note

```
PROVISOIRE ──(période ouverte : l'étudiant réclame)──► scolarité traite ──► publication ──► FINALE (verrouillée)
```

Règles appliquées par `services.py` :
- une seule période de réclamation ouverte à la fois ;
- une réclamation par note et par période, uniquement pendant une période ouverte (et sur le semestre de la période s'il est précisé) ;
- toute modification de note est enregistrée dans `HistoriqueNote` ;
- une réclamation rejetée doit avoir une réponse ; une réclamation acceptée doit avoir une nouvelle note ;
- la publication finale est refusée si une période est ouverte, ou s'il reste des réclamations en attente (sauf `forcer`) ;
- une note FINALE ne peut plus être modifiée.

En cas de règle violée, l'API renvoie `400 {"detail": "...", "code": "..."}`.

## API

Toutes les routes (sauf connexion) exigent l'en-tête `Authorization: Bearer <access>`.

### Authentification — `/api/auth/`

| Méthode | Route          | Corps                      | Réponse |
|---------|----------------|----------------------------|---------|
| POST    | `connexion/`   | `{username, password}`     | `{access, refresh, utilisateur}` |
| POST    | `rafraichir/`  | `{refresh}`                | `{access}` |
| GET     | `moi/`         | —                          | profil de l'utilisateur connecté |
| POST    | `definir-mot-de-passe/` | `{email, mot_de_passe, confirmation}` | inscription d'un compte scolarité connu → `{access, refresh, utilisateur}` ; compte déjà inscrit → `400 {code: "deja_inscrit"}` |

`connexion/` accepte un email (scolarité) ou un matricule (étudiant) dans le champ `username`.
Connexion et définition du mot de passe sont limitées à 20 tentatives par minute et par adresse IP.

### Scolarité — `/api/scolarite/` (rôle SCOLARITE)

| Méthode | Route | Description |
|---------|-------|-------------|
| GET/POST | `comptes/` | lister / **ajouter un administrateur** `{email, first_name?, last_name?}` |
| GET | `tableau-de-bord/` | statistiques, période active, réclamations récentes |
| GET/POST/PATCH/DELETE | `matieres/` | référentiel des matières (`?semestre=`) |
| GET | `etudiants/` | liste des étudiants (`?q=`) |
| GET/POST | `notes/` | liste (`?q= &semestre= &matiere= &statut=`) / création |
| PATCH | `notes/{id}/` | **modifier une note** `{valeur, commentaire?}` (historisé) |
| DELETE | `notes/{id}/` | supprimer (seulement provisoire et jamais réclamée) |
| GET | `notes/{id}/historique/` | historique des modifications |
| POST | `notes/importer/` | import CSV multipart, champ `fichier` : colonnes `matricule;code_matiere;note` |
| POST | `notes/publier/` | **envoyer les notes finales** `{semestre?, forcer?}` |
| GET/POST/PATCH/DELETE | `periodes/` | périodes de réclamation |
| POST | `periodes/{id}/ouvrir/` · `periodes/{id}/fermer/` | **ouvrir / fermer** la période |
| GET | `reclamations/` | **consulter** (`?statut=EN_ATTENTE\|TRAITEE\|ACCEPTEE\|REJETEE &q= &semestre= &periode=`) |
| POST | `reclamations/{id}/traiter/` | **marquer traitée** `{decision: ACCEPTEE\|REJETEE, nouvelle_valeur?, reponse?}` |

### Étudiant — `/api/etudiant/`

À compléter par la partie étudiant. Utiliser `services.deposer_reclamation(etudiant, note, motif)` et la permission `comptes.permissions.EstEtudiant`.
