# CareerTrack

> **Your career, organized.**

CareerTrack est une application Web Flask + MySQL qui aide les étudiants à suivre leurs candidatures de stages PFE et d'emplois. Elle réunit au même endroit les offres, les entreprises, les contacts professionnels, les entretiens et les relances.

---

## Sommaire

1. [Objectifs](#objectifs)
2. [Fonctionnalités](#fonctionnalités)
3. [Technologies](#technologies)
4. [Architecture](#architecture)
5. [Structure des dossiers](#structure-des-dossiers)
6. [Base de données](#base-de-données)
7. [Prérequis](#prérequis)
8. [Installation pas à pas (Windows + VS Code)](#installation-pas-à-pas-windows--vs-code)
9. [Données de démonstration](#données-de-démonstration)
10. [Tests automatisés](#tests-automatisés)
11. [Sécurité](#sécurité)
12. [Résolution des erreurs fréquentes](#résolution-des-erreurs-fréquentes)

---

## Objectifs

- Centraliser toutes les candidatures et leurs dates clés : publication, envoi, date limite, entretien et relance.
- Visualiser l'avancement dans un tableau filtrable ou dans un Kanban en glisser-déposer.
- Ne manquer aucune échéance grâce au calendrier, aux rappels et à la cloche de notifications.
- Mesurer ses progrès : taux de réponse, taux d'acceptation, répartition par domaine, source ou pays.
- Garantir la confidentialité : chaque utilisateur a un espace isolé.

## Fonctionnalités

| Module | Contenu |
|---|---|
| Landing page | Hero, présentation, fonctionnalités, aperçu, CTA « Commencer gratuitement » et « Se connecter », footer |
| Authentification | Inscription, connexion, déconnexion (POST), « Se souvenir de moi », affichage du mot de passe, jauge de robustesse, unicité de l'e-mail, hachage Werkzeug, CSRF, limitation des tentatives |
| Dashboard | 8 compteurs, taux de réponse et taux d'acceptation, 4 graphiques Chart.js, dernières candidatures, prochains entretiens, prochaines relances, dates limites proches, accès rapides |
| Candidatures | CRUD complet, recherche, filtres (statut, domaine, contrat, priorité, entreprise), 7 tris, pagination, changement rapide du statut (AJAX), export CSV et Excel |
| Kanban | 8 colonnes (une par statut), glisser-déposer (SortableJS), sauvegarde AJAX sécurisée, retour de la carte à sa place en cas d'erreur, filtre texte |
| Entreprises | CRUD, logo par URL (ou initiales), recherche, filtres secteur et pays, tri, pagination, page détail (historique, contacts, statistiques par statut), suppression bloquée si l'entreprise a des liens |
| Contacts | CRUD, vue cartes ou tableau, recherche, filtre par entreprise, page détail |
| Calendrier | FullCalendar (mois, semaine, jour, liste), une couleur par type d'événement, fenêtre de détails, ajout d'un rappel en cliquant sur un jour |
| Relances | CRUD, onglets En retard / Aujourd'hui / À venir / Terminés, case à cocher « terminé », cloche avec compteur (actualisée chaque minute) |
| Statistiques | 7 graphiques (mois, statut, évolution, domaine, entreprise, source, pays), KPI, filtres de période, formules documentées, export CSV et XLSX |
| Profil | Modifier le nom, l'e-mail et le mot de passe, choisir le thème (enregistré en base), date d'inscription, suppression du compte après vérification du mot de passe |
| Interface | Thème clair et sombre, sidebar rétractable (menu hors écran sur mobile), toasts, fenêtres de confirmation, états vides illustrés, pages d'erreur 400, 403, 404 et 500, mise en page responsive |

L'interface est entièrement en français. Le code, les noms de variables et les clés stockées en base sont en anglais.

## Technologies

- **Backend** : Python 3.10+, Flask 3, Flask-SQLAlchemy, Flask-Login, Flask-WTF, Flask-Migrate (Alembic), PyMySQL, Jinja2, python-dotenv, openpyxl.
- **Frontend** : HTML5, CSS3 (fichiers dédiés, variables CSS), JavaScript ES6 (Fetch API), Bootstrap 5.3, Bootstrap Icons, Chart.js 4, FullCalendar 6, SortableJS, Google Fonts (Inter).
- **Base de données** : MySQL 8 (utf8mb4), via l'ORM SQLAlchemy.
- **Tests** : Pytest.

> Les bibliothèques front-end sont chargées depuis le CDN jsDelivr. Une connexion Internet est donc nécessaire pour l'affichage.

## Architecture

- **Application Factory** (`app/__init__.py` → `create_app()`), qui charge la configuration, les extensions, les blueprints, les gestionnaires d'erreurs et les en-têtes de sécurité.
- **Blueprints** (`app/routes/`), un par domaine fonctionnel. `api.py` regroupe les endpoints JSON.
- **Modèles** (`app/models/`), avec relations, contraintes, index et un garde-fou `before_flush` qui vérifie que les objets liés appartiennent au même utilisateur.
- **Formulaires** (`app/forms/`), avec validation côté serveur et jeton CSRF.
- **Services** (`app/services/`), pour la logique métier : statistiques, notifications, exports.
- **Templates** (`app/templates/`), avec un layout commun et des composants réutilisables (sidebar, navbar, pagination, macros de formulaire, fenêtre de confirmation, toasts).

```mermaid
flowchart LR
    Browser["Navigateur<br/>Jinja2 + Bootstrap + JS"] -->|HTML / Fetch + CSRF| Routes["Blueprints Flask"]
    Routes --> Forms["Flask-WTF<br/>validation"]
    Routes --> Services["Services<br/>stats, notifications, export"]
    Routes --> Models["Modèles SQLAlchemy"]
    Services --> Models
    Models -->|PyMySQL| DB[("MySQL 8<br/>utf8mb4")]
```

### Endpoints JSON

| Méthode | URL | Rôle |
|---|---|---|
| GET | `/api/stats?period=…` | Statistiques et données des graphiques |
| GET | `/api/calendar/events?start=&end=` | Événements du calendrier |
| POST | `/api/applications/<id>/status` | Changement rapide du statut |
| POST | `/api/kanban/move` | Déplacement d'une carte du Kanban |
| POST | `/api/reminders/<id>/complete` | Marquer un rappel comme terminé ou le réactiver |
| POST | `/api/reminders` | Créer un rappel depuis le calendrier |
| GET | `/api/notifications` | Notifications de la cloche |
| GET | `/api/companies/<id>/contacts` | Contacts d'une entreprise |
| POST | `/api/theme` | Enregistrer le thème choisi |

Toutes les requêtes POST exigent l'en-tête `X-CSRFToken`. Un objet appartenant à un autre utilisateur renvoie 404. Une requête non authentifiée renvoie 401 au format JSON.

## Structure des dossiers

```text
CareerTrack/
├── app/
│   ├── __init__.py            # Application factory
│   ├── extensions.py          # db, migrate, login_manager, csrf
│   ├── constants.py           # statuts, domaines, contrats, couleurs…
│   ├── models/                # user, company, contact, application, reminder
│   ├── routes/                # main, auth, dashboard, applications, companies,
│   │                          # contacts, reminders, calendar, analytics, profile, api
│   ├── forms/                 # auth, application, company, contact, reminder, profile
│   ├── services/              # analytics_service, notification_service, export_service
│   ├── utils/                 # helpers (IDOR, limiteur de connexion…), validators
│   ├── templates/
│   │   ├── base.html, landing.html
│   │   ├── layouts/app.html
│   │   ├── components/        # sidebar, navbar, footer, pagination, flash_messages,
│   │   │                      # confirm_modal, forms (macros)
│   │   ├── auth/ dashboard/ applications/ companies/ contacts/
│   │   ├── reminders/ calendar/ analytics/ profile/ errors/
│   └── static/
│       ├── css/               # variables, main, auth, dashboard, kanban, responsive, dark-mode
│       ├── js/                # main, theme, dashboard, charts, kanban, calendar,
│       │                      # notifications, analytics
│       └── images/            # logo.svg, favicon.svg, illustrations/
├── database/init.sql          # création des bases et de l'utilisateur MySQL
├── migrations/                # Alembic (migration initiale 0001_initial)
├── scripts/seed.py            # données de démonstration
├── tests/                     # suite Pytest
├── config.py                  # DevelopmentConfig, TestingConfig
├── run.py                     # point d'entrée (http://127.0.0.1:5000)
├── requirements.txt / requirements-dev.txt
├── .env.example / .gitignore / pytest.ini
└── README.md
```

## Base de données

```mermaid
erDiagram
    USERS ||--o{ COMPANIES : possède
    USERS ||--o{ CONTACTS : possède
    USERS ||--o{ APPLICATIONS : possède
    USERS ||--o{ REMINDERS : possède
    COMPANIES ||--o{ CONTACTS : emploie
    COMPANIES ||--o{ APPLICATIONS : reçoit
    CONTACTS |o--o{ APPLICATIONS : "suit (facultatif)"
    APPLICATIONS |o--o{ REMINDERS : "concerne (facultatif)"

    USERS {
        int id PK
        varchar full_name
        varchar email UK
        varchar password_hash
        varchar theme
        datetime created_at
        datetime updated_at
    }
    COMPANIES {
        int id PK
        int user_id FK
        varchar name
        varchar sector
        text description
        varchar city
        varchar country
        varchar address
        varchar website
        varchar linkedin_url
        varchar email
        varchar phone
        varchar logo_url
        text notes
        datetime created_at
        datetime updated_at
    }
    CONTACTS {
        int id PK
        int user_id FK
        int company_id FK
        varchar full_name
        varchar position
        varchar email
        varchar phone
        varchar linkedin_url
        date first_contact_date
        date last_contact_date
        text notes
        datetime created_at
        datetime updated_at
    }
    APPLICATIONS {
        int id PK
        int user_id FK
        int company_id FK
        int contact_id FK "nullable"
        varchar job_title
        varchar domain
        varchar contract_type
        text description
        varchar city
        varchar country
        varchar work_mode
        varchar offer_url
        varchar source
        date publication_date
        date application_date
        date deadline
        datetime interview_date
        date follow_up_date
        varchar status
        varchar priority
        text notes
        datetime created_at
        datetime updated_at
    }
    REMINDERS {
        int id PK
        int user_id FK
        int application_id FK "nullable"
        varchar title
        text description
        varchar reminder_type
        datetime reminder_date
        boolean is_completed
        datetime created_at
        datetime updated_at
    }
```

Règles appliquées sur les clés étrangères :

- `user_id` → `users.id` en `ON DELETE CASCADE`.
- `company_id` (contacts et candidatures) en `ON DELETE RESTRICT`. Une entreprise liée ne peut donc pas être supprimée par accident.
- `applications.contact_id` et `reminders.application_id` en `ON DELETE SET NULL`.
- Tables en `utf8mb4` / `utf8mb4_unicode_ci`, avec des index sur les colonnes filtrées : `user_id`, `status`, les dates, ainsi que les index composites `(user_id, status)`, `(user_id, application_date)` et `(user_id, is_completed, reminder_date)`.

---

## Prérequis

- **Windows 10 ou 11**
- **Python 3.10 à 3.13** : <https://www.python.org/downloads/> (cochez **« Add python.exe to PATH »** pendant l'installation)
- **MySQL 8 Community Server** et MySQL Workbench (facultatif) : <https://dev.mysql.com/downloads/installer/>. Notez le mot de passe `root` choisi pendant l'installation.
- **VS Code** avec l'extension **Python** (Microsoft)

Pour vérifier les installations, ouvrez PowerShell :

```powershell
python --version
mysql --version
```

> Si `mysql` n'est pas reconnu, ajoutez `C:\Program Files\MySQL\MySQL Server 8.0\bin` au PATH, ou utilisez le **MySQL 8.0 Command Line Client** depuis le menu Démarrer.

## Installation pas à pas (Windows + VS Code)

### 1. Ouvrir le projet

Décompressez `CareerTrack.zip`, puis dans VS Code : **Fichier → Ouvrir le dossier… → CareerTrack**. Ouvrez un terminal avec **Terminal → Nouveau terminal** (PowerShell).

### 2. Créer et activer l'environnement virtuel

```powershell
python -m venv venv
.\venv\Scripts\Activate.ps1
```

Si PowerShell refuse d'exécuter le script :

```powershell
Set-ExecutionPolicy -Scope CurrentUser -ExecutionPolicy RemoteSigned
.\venv\Scripts\Activate.ps1
```

Ensuite, dans VS Code : `Ctrl+Shift+P` → **Python: Select Interpreter** → `.\venv\Scripts\python.exe`.

### 3. Installer les dépendances

```powershell
python -m pip install --upgrade pip
pip install -r requirements-dev.txt
```

### 4. Configurer MySQL (base et utilisateur)

1. Ouvrez `database/init.sql` et remplacez `replace_with_password` par un mot de passe robuste de votre choix.
2. Exécutez le script en tant que `root` :

```powershell
Get-Content .\database\init.sql | mysql -u root -p
```

Le script crée :

- la base `careertrack` (utf8mb4) ;
- la base `careertrack_test`, facultative, pour lancer les tests sur MySQL ;
- l'utilisateur `careertrack_user@localhost` avec les droits sur ces deux bases.

> Avec MySQL Workbench, vous pouvez aussi ouvrir `database/init.sql` et l'exécuter avec l'icône ⚡.

### 5. Configurer le fichier `.env`

```powershell
Copy-Item .env.example .env
python -c "import secrets; print(secrets.token_hex(32))"
```

Ouvrez ensuite `.env`, puis :

- collez la clé générée dans `SECRET_KEY` ;
- indiquez dans `MYSQL_PASSWORD` le mot de passe choisi à l'étape 4.

```env
SECRET_KEY=la_cle_generee
MYSQL_HOST=localhost
MYSQL_PORT=3306
MYSQL_DATABASE=careertrack
MYSQL_USER=careertrack_user
MYSQL_PASSWORD=votre_mot_de_passe
FLASK_APP=run.py
FLASK_CONFIG=development
```

> Le fichier `.env` contient vos secrets. Il est exclu par `.gitignore` et ne doit jamais être partagé.

### 6. Appliquer les migrations (création des tables)

```powershell
flask db upgrade
```

### 7. Générer les données de démonstration (facultatif mais recommandé)

```powershell
python scripts/seed.py
```

### 8. Lancer l'application

```powershell
python run.py
```

Ouvrez ensuite **<http://127.0.0.1:5000>**. Pour arrêter le serveur, faites `Ctrl+C`.

> Commande alternative : `flask run`. Elle utilise aussi `http://127.0.0.1:5000`.

## Données de démonstration

`scripts/seed.py` crée un compte avec des données entièrement fictives : entreprises, personnes, e-mails `*.example` et numéros de téléphone factices.

| Élément | Quantité |
|---|---|
| Compte de démonstration | 1 |
| Entreprises | 10 (France, Maroc, Canada, Belgique, Suisse, Allemagne) |
| Contacts | 15 |
| Candidatures | 25, réparties sur les 8 statuts, 15 domaines et 7 sources |
| Entretiens et tests à venir | 5, plus des entretiens passés |
| Dates limites proches | 5 offres « À postuler » |
| Rappels | 10 (en retard, aujourd'hui, à venir, terminés) |

Identifiants de connexion :

- **E-mail** : `demo@example.com`
- **Mot de passe** : `Demo1234!`

Relancer le script ne crée aucun doublon. Pour repartir de zéro sur le compte de démonstration :

```powershell
python scripts/seed.py --reset
```

Vous pouvez aussi créer votre propre compte depuis la page **« Commencer gratuitement »**.

## Tests automatisés

```powershell
pytest
```

- Par défaut, les tests utilisent une base **SQLite en mémoire**, distincte de la base principale : aucun serveur MySQL n'est requis et vos données ne sont jamais touchées.
- Pour exécuter les mêmes tests sur la base MySQL dédiée `careertrack_test` :

```powershell
$env:TEST_DATABASE_URL = "mysql+pymysql://careertrack_user:VOTRE_MDP@localhost:3306/careertrack_test?charset=utf8mb4"
pytest
Remove-Item Env:TEST_DATABASE_URL
```

La suite contient 86 tests qui couvrent :

- l'inscription, la connexion, la déconnexion, « Se souvenir de moi » et la limitation des tentatives ;
- la validation des formulaires ;
- le CRUD des candidatures, des entreprises, des contacts et des rappels ;
- le changement de statut et le Kanban ;
- le calcul des statistiques, y compris la division par zéro et le filtre de période ;
- les exports CSV et Excel, avec la protection contre l'injection de formules ;
- l'isolation des données entre utilisateurs (IDOR, API, formulaires, couche modèle) ;
- les routes privées, le CSRF des formulaires et de l'API JSON, la protection XSS, les en-têtes de sécurité et le profil.

## Sécurité

- Mots de passe hachés avec Werkzeug (`generate_password_hash`).
- CSRF global (Flask-WTF) : champ caché dans les formulaires, en-tête `X-CSRFToken` pour les appels Fetch.
- Requêtes paramétrées via l'ORM SQLAlchemy (aucun SQL concaténé). Les jokers `%` et `_` sont échappés dans les recherches.
- XSS : échappement automatique Jinja2, `textContent` et `escapeHtml` côté JavaScript, URL limitées à `http(s)`, en-tête Content-Security-Policy.
- Isolation stricte : chaque requête filtre sur `user_id`, `get_owned_or_404` empêche l'accès direct aux objets (IDOR), les listes déroulantes ne proposent que les données de l'utilisateur, et un contrôle `before_flush` vérifie la cohérence au niveau du modèle.
- Toute modification ou suppression passe par POST et peut être confirmée dans une fenêtre modale. Un GET sur une route de suppression renvoie 405.
- Limitation des tentatives de connexion : 5 échecs en 15 minutes par couple IP + e-mail.
- Redirection `next` limitée au même domaine.
- Exports CSV et XLSX protégés contre l'injection de formules (préfixe `'`).
- Pages d'erreur personnalisées 400, 403, 404 et 500, au format JSON pour l'API.
- Secrets lus uniquement depuis `.env`. Aucun mot de passe n'est écrit en dur dans le code.

## Résolution des erreurs fréquentes

| Erreur | Solution |
|---|---|
| `RuntimeError: SECRET_KEY est manquante` | Copiez `.env.example` vers `.env` et renseignez `SECRET_KEY` (étape 5). |
| `Access denied for user 'careertrack_user'@'localhost'` | Le mot de passe de `.env` diffère de celui de `init.sql`. Corrigez-le ou exécutez `ALTER USER 'careertrack_user'@'localhost' IDENTIFIED BY 'nouveau_mdp';` en root. |
| `Unknown database 'careertrack'` | Le script `database/init.sql` n'a pas été exécuté (étape 4). |
| `Can't connect to MySQL server on 'localhost'` | Le service MySQL est arrêté : `services.msc` → **MySQL80** → Démarrer. Vérifiez aussi `MYSQL_PORT`. |
| `cryptography package is required for sha256_password or caching_sha2_password` | `pip install -r requirements.txt` (le paquet `cryptography` y figure). |
| `Error: Could not locate a Flask application` | Activez le venv et vérifiez `FLASK_APP=run.py` dans `.env`, ou lancez `$env:FLASK_APP="run.py"`. |
| `Table '...' doesn't exist` / `Les tables n'existent pas encore` | Exécutez `flask db upgrade`. |
| `Activate.ps1 cannot be loaded because running scripts is disabled` | `Set-ExecutionPolicy -Scope CurrentUser -ExecutionPolicy RemoteSigned` |
| `'mysql' n'est pas reconnu…` | Ajoutez `C:\Program Files\MySQL\MySQL Server 8.0\bin` au PATH, ou utilisez MySQL Workbench. |
| Port 5000 déjà utilisé | Fermez l'autre application, ou trouvez-la avec `netstat -ano \| findstr :5000`. |
| Page sans style ni graphiques | Les bibliothèques sont chargées depuis le CDN jsDelivr : vérifiez la connexion Internet ou le proxy. |
| « Trop de tentatives de connexion » | Attendez 15 minutes ou redémarrez le serveur (le compteur est en mémoire). |
| « Le jeton de sécurité (CSRF) est manquant ou a expiré » | Rechargez la page avant de renvoyer le formulaire. |
