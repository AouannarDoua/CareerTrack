# CareerTrack

> **Your career, organized.** Application Web de gestion et de suivi des candidatures aux stages PFE et aux premiers emplois, conteneurisée avec Docker et déployée en HTTPS sur AWS EC2.

![Python](https://img.shields.io/badge/Python-3.12-3776AB?logo=python&logoColor=white)
![Flask](https://img.shields.io/badge/Flask-3.1.3-000000?logo=flask&logoColor=white)
![MySQL](https://img.shields.io/badge/MySQL-8.4-4479A1?logo=mysql&logoColor=white)
![Docker](https://img.shields.io/badge/Docker-Compose-2496ED?logo=docker&logoColor=white)
![Nginx](https://img.shields.io/badge/Nginx-1.27-009639?logo=nginx&logoColor=white)
![AWS](https://img.shields.io/badge/AWS-EC2%20eu--west--3-FF9900?logo=amazonaws&logoColor=white)
![HTTPS](https://img.shields.io/badge/TLS-Let's%20Encrypt-003A70?logo=letsencrypt&logoColor=white)

| Document | Contenu |
|---|---|
| **README.md** (ce fichier) | Compte rendu du projet, fonctionnalités, installation locale, tests, synthèse du déploiement |
| [README_DOCKER.md](README_DOCKER.md) | Conteneurisation détaillée : images, services, réseaux, volumes, tests en conteneur |
| [README_AWS.md](README_AWS.md) | Guide complet et reproductible du déploiement sur AWS EC2 avec HTTPS |

---

## Sommaire

1. [Compte rendu du mini-projet](#1-compte-rendu-du-mini-projet)
2. [Contexte académique](#2-contexte-académique)
3. [Fonctionnalités](#3-fonctionnalités)
4. [Technologies et versions](#4-technologies-et-versions)
5. [Architecture applicative](#5-architecture-applicative)
6. [Architecture technique de déploiement](#6-architecture-technique-de-déploiement)
7. [Structure du projet](#7-structure-du-projet)
8. [Installation locale sans Docker](#8-installation-locale-sans-docker)
9. [Installation locale avec Docker](#9-installation-locale-avec-docker)
10. [Variables d'environnement](#10-variables-denvironnement)
11. [Base de données et migrations](#11-base-de-données-et-migrations)
12. [Services Docker](#12-services-docker)
13. [Tests disponibles](#13-tests-disponibles)
14. [Déploiement AWS — synthèse](#14-déploiement-aws--synthèse)
15. [Sécurité](#15-sécurité)
16. [Résultats obtenus](#16-résultats-obtenus)
17. [Limites et perspectives](#17-limites-et-perspectives)
18. [Captures d'écran](#18-captures-décran)
19. [Liens utiles](#19-liens-utiles)
20. [Auteur](#20-auteur)

---

## 1. Compte rendu du mini-projet

### 1.1 Contexte

Pendant leur recherche de stage de fin d'études (PFE), les étudiants envoient souvent plusieurs dizaines de candidatures en parallèle : offres LinkedIn, sites carrières, candidatures spontanées, forums de recrutement. Chaque candidature a ses propres dates (publication, envoi, date limite, entretien, relance), ses interlocuteurs et son statut. Ces informations se retrouvent généralement dispersées entre tableurs, e-mails, notes et calendriers.

Le mini-projet 2 du module Cloud demande de **déployer une application Web sur un fournisseur Cloud public**. CareerTrack a été développée puis déployée sur **Amazon Web Services (AWS)** pour répondre à ce besoin.

### 1.2 Problématique

> Comment proposer à un étudiant un outil unique, sécurisé et accessible en ligne pour centraliser et piloter ses candidatures, et comment déployer cet outil de manière fiable, reproductible et sécurisée sur une infrastructure Cloud publique ?

Cette problématique comporte deux volets :

- **Fonctionnel** : centraliser les candidatures, les entreprises, les contacts, les échéances et les relances, et mesurer l'avancement (taux de réponse, taux d'acceptation).
- **Infrastructure** : exécuter l'application sur une machine virtuelle Cloud avec un serveur Web, une base de données persistante, un accès réseau filtré et des communications chiffrées (HTTPS).

### 1.3 Objectifs

| Objectifs pédagogiques (Cloud) | Objectifs fonctionnels (application) |
|---|---|
| Comprendre les services d'un fournisseur Cloud public | Centraliser candidatures, entreprises et contacts |
| Créer et configurer une machine virtuelle Linux | Suivre l'avancement (tableau, Kanban, calendrier) |
| Déployer une application Web conteneurisée | Ne manquer aucune échéance (rappels, notifications) |
| Configurer un serveur Web et une base de données | Mesurer les résultats (statistiques, exports) |
| Assurer la persistance des données | Garantir la confidentialité (comptes isolés) |
| Sécuriser les accès réseau et les communications | Offrir une interface moderne et responsive |
| Mettre en place HTTPS | |
| Documenter et valider le déploiement | |

### 1.4 Solution proposée

La solution s'organise en trois couches.

1. **Application Web** : CareerTrack est une application Flask (Python) avec une base MySQL. Elle propose un tableau de bord, la gestion complète des candidatures, des entreprises, des contacts et des rappels, une vue Kanban, un calendrier, des statistiques et des exports CSV et Excel.
2. **Conteneurisation** : l'application tourne dans trois conteneurs Docker orchestrés par Docker Compose : Nginx (reverse proxy), Gunicorn/Flask et MySQL 8.4. MySQL et Gunicorn sont placés sur un réseau interne, et les données sont stockées dans un volume persistant.
3. **Déploiement Cloud** : une instance **AWS EC2 t3.small** sous **Ubuntu Server 24.04 LTS**, dans la région Paris (`eu-west-3`), héberge la pile Docker. Le dispositif comprend :
   - un Security Group restrictif ;
   - un accès SSH par clé ;
   - un certificat TLS **Let's Encrypt** délivré pour l'adresse IP publique ;
   - un renouvellement automatique du certificat via Certbot ;
   - des cookies de session sécurisés.

Application déployée : **https://13.38.91.160**. L'adresse IPv4 publique n'est pas une Elastic IP : elle peut changer après un arrêt puis un redémarrage de l'instance (voir [Limites](#17-limites-et-perspectives)).

---

## 2. Contexte académique

| Élément | Valeur |
|---|---|
| Projet | Mini-projet 2 — Déploiement d'une application Web sur AWS / Azure / Google Cloud |
| Établissement | École Nationale de l'Intelligence Artificielle et du Digital (ENIAD) |
| Formation | Cycle ingénieur en Intelligence Artificielle |
| Année universitaire | 2026-2027 |
| Type | Projet individuel |
| Réalisé par | Doua Aouannar |
| Fournisseur Cloud | Amazon Web Services (AWS) — Amazon EC2, modèle IaaS |
| Application | CareerTrack |

---

## 3. Fonctionnalités

Toutes les fonctionnalités ci-dessous sont implémentées dans le code (`app/`) et couvertes, pour la plupart, par la suite de tests (`tests/`).

| Module | Fonctionnalités réalisées |
|---|---|
| **Page d'accueil** | Présentation, fonctionnalités, aperçu illustratif, boutons « Commencer gratuitement » et « Se connecter », footer |
| **Authentification** | Inscription (nom, e-mail, mot de passe + confirmation), connexion, déconnexion en POST, « Se souvenir de moi », affichage du mot de passe, jauge de robustesse, unicité de l'e-mail, limitation des tentatives (5 échecs / 15 min) |
| **Tableau de bord** | Message de bienvenue, 8 compteurs, taux de réponse et taux d'acceptation, 4 graphiques Chart.js (statut, mois, domaine, évolution), dernières candidatures, prochains entretiens, prochaines relances, dates limites proches, accès rapides |
| **Candidatures** | Ajout, consultation, modification, suppression ; recherche ; filtres (statut, domaine, contrat, priorité, entreprise) ; 7 tris ; pagination ; changement rapide de statut en AJAX ; 21 champs (dates, source, mode de travail, priorité, notes…) |
| **Vue Kanban** | 8 colonnes (une par statut), glisser-déposer (SortableJS), mise à jour du statut en AJAX avec jeton CSRF, retour automatique de la carte en cas d'erreur, filtre texte |
| **Entreprises** | Ajout, consultation, modification, suppression ; logo par URL ou initiales ; recherche ; filtres secteur et pays ; tri ; pagination ; fiche détaillée (historique, contacts, statistiques par statut) ; suppression bloquée si des candidatures ou des contacts sont liés |
| **Contacts** | Ajout, consultation, modification, suppression ; vue cartes ou tableau ; recherche ; filtre par entreprise ; candidatures liées |
| **Calendrier** | FullCalendar (mois, semaine, jour, liste) ; entretiens, tests techniques, dates limites, relances et rappels ; une couleur par type d'événement ; détail d'un événement ; ajout d'un rappel en cliquant sur un jour |
| **Rappels et relances** | Ajout, consultation, modification, suppression ; onglets En retard, Aujourd'hui, À venir, Terminés ; marquage « terminé » ; cloche de notifications avec compteur, actualisée chaque minute, sans service externe |
| **Statistiques** | KPI et 7 graphiques (mois, statut, évolution, domaine, entreprise, source, pays) ; filtres de période ; formules documentées ; division par zéro gérée ; export CSV et Excel (`.xlsx`, openpyxl) |
| **Profil** | Modification du nom, de l'e-mail et du mot de passe ; thème clair ou sombre enregistré en base ; date d'inscription ; suppression du compte après saisie du mot de passe et de « SUPPRIMER » |
| **Interface** | Interface en français, sidebar rétractable, mode sombre, toasts, fenêtres de confirmation, états vides illustrés, pages d'erreur 400, 403, 404 et 500, design responsive |

**Statuts** : À postuler, Envoyée, En cours de traitement, Entretien, Test technique, Acceptée, Refusée, Sans réponse.

**Domaines** : IA, Machine Learning, Deep Learning, Data Science, Data Engineering, Generative AI, LLM et RAG, Computer Vision, NLP, MLOps, Cloud Computing, Développement Web, DevOps, Business Intelligence, Autre.

---

## 4. Technologies et versions

Versions relevées dans `requirements.txt`, les templates (CDN), le `Dockerfile`, les fichiers Compose et sur l'instance AWS.

### Backend

| Technologie | Version | Rôle |
|---|---|---|
| Python | 3.12 (image `python:3.12-slim`) | Langage |
| Flask | 3.1.3 | Framework Web |
| Flask-SQLAlchemy | 3.1.1 | Intégration de l'ORM |
| SQLAlchemy | `>=2.0.30,<2.2` (2.1.10 installée dans l'image Docker) | ORM |
| Flask-Login | 0.6.3 | Sessions et authentification |
| Flask-WTF / WTForms | 1.3.0 / `>=3.1,<3.4` | Formulaires, validation, CSRF |
| Flask-Migrate (Alembic) | 4.1.0 | Migrations du schéma |
| PyMySQL + cryptography | 1.2.4 / `>=42.0` | Pilote MySQL |
| python-dotenv | `>=1.0` | Variables d'environnement |
| email-validator | `>=2.1` | Validation des e-mails |
| openpyxl | 3.1.5 | Export Excel |
| Gunicorn | 23.0.0 | Serveur WSGI de production |
| Pytest | `>=8.0` (`requirements-dev.txt`) | Tests |

### Frontend (CDN jsDelivr)

| Technologie | Version |
|---|---|
| HTML5, CSS3 (feuilles dédiées), JavaScript ES6 (Fetch API) | — |
| Bootstrap | 5.3.3 |
| Bootstrap Icons | 1.11.3 |
| Chart.js | 4.4.1 |
| FullCalendar | 6.1.15 |
| SortableJS | 1.15.2 |
| Google Fonts | Inter |

### Infrastructure

| Technologie | Version |
|---|---|
| MySQL (conteneur) | `mysql:8.4` |
| Nginx (conteneur) | `nginx:1.27-alpine` |
| Docker Engine / Compose (AWS) | 29.10.1 / v5.8.1 |
| Docker Engine / Compose (PC Windows) | 29.5.2 / v5.1.3 |
| Git (AWS) | 2.43.0 |
| Ubuntu Server | 24.04 LTS |
| Certbot (snap) | 5.11.0 |
| Autorité de certification | Let's Encrypt (profil `shortlived`) |

---

## 5. Architecture applicative

L'application suit le modèle **Application Factory** de Flask (`create_app()` dans `app/__init__.py`), avec un blueprint par domaine fonctionnel et une séparation claire entre les modèles, les formulaires, les services et les templates.

```mermaid
flowchart LR
    B["Navigateur<br/>Jinja2 + Bootstrap + JS"] -->|"HTML / Fetch + jeton CSRF"| R["Blueprints Flask<br/>app/routes/"]
    R --> F["Formulaires Flask-WTF<br/>app/forms/"]
    R --> S["Services<br/>statistiques, notifications, exports"]
    R --> M["Modèles SQLAlchemy<br/>app/models/"]
    S --> M
    M -->|PyMySQL| DB[("MySQL 8<br/>utf8mb4")]
```

| Blueprint | Préfixe | Rôle |
|---|---|---|
| `main` | `/` | Page d'accueil, sonde `/healthz` |
| `auth` | `/auth` | Inscription, connexion, déconnexion |
| `dashboard` | `/dashboard` | Tableau de bord |
| `applications` | `/applications` | Candidatures, Kanban, exports |
| `companies` | `/companies` | Entreprises |
| `contacts` | `/contacts` | Contacts |
| `reminders` | `/reminders` | Rappels et relances |
| `calendar` | `/calendar` | Calendrier |
| `analytics` | `/analytics` | Statistiques |
| `profile` | `/profile` | Profil et paramètres |
| `api` | `/api` | Endpoints JSON (statistiques, événements, statut, Kanban, rappels, notifications, contacts, thème) |

### Modèle de données

```mermaid
erDiagram
    USERS ||--o{ COMPANIES : possede
    USERS ||--o{ CONTACTS : possede
    USERS ||--o{ APPLICATIONS : possede
    USERS ||--o{ REMINDERS : possede
    COMPANIES ||--o{ CONTACTS : emploie
    COMPANIES ||--o{ APPLICATIONS : recoit
    CONTACTS |o--o{ APPLICATIONS : "suit (facultatif)"
    APPLICATIONS |o--o{ REMINDERS : "concerne (facultatif)"
```

| Table | Clés étrangères et règles |
|---|---|
| `users` | `email` unique |
| `companies` | `user_id` en `ON DELETE CASCADE` |
| `contacts` | `user_id` en `CASCADE`, `company_id` en `RESTRICT` |
| `applications` | `user_id` en `CASCADE`, `company_id` en `RESTRICT`, `contact_id` en `SET NULL` |
| `reminders` | `user_id` en `CASCADE`, `application_id` en `SET NULL` |

Toutes les tables sont en `utf8mb4` / `utf8mb4_unicode_ci` et indexées sur `user_id`, `status` et les dates. Un écouteur SQLAlchemy `before_flush` vérifie que deux objets liés appartiennent toujours au même utilisateur.

---

## 6. Architecture technique de déploiement

```mermaid
flowchart TB
    U["Utilisateur / Navigateur"] -->|"HTTPS 443"| SG
    ADM["PC administrateur<br/>Windows + VS Code"] -->|"SSH 22 (clé PEM, IP /32)"| SG
    ADM -->|"HTTP 8080 (IP /32)"| SG
    LE["Let's Encrypt<br/>(ACME)"] -->|"validation HTTP-01 port 80"| SG
    GH["GitHub<br/>AouannarDoua/CareerTrack"] -->|"git pull"| EC2

    subgraph AWS["AWS — Europe (Paris) eu-west-3"]
      SG["Security Group<br/>launch-wizard-1<br/>22 · 80 · 443 · 8080"]
      subgraph EC2["EC2 t3.small — Ubuntu Server 24.04 LTS"]
        CB["Certbot (snap)<br/>timer de renouvellement + hook reload-nginx.sh"]
        CERT[("/etc/letsencrypt<br/>certificats")]
        subgraph DOCKER["Docker Engine / Docker Compose"]
          subgraph FRONT["réseau careertrack_frontend"]
            N["careertrack-nginx<br/>:8080 → redirection 301<br/>:443 → TLS + reverse proxy"]
          end
          subgraph BACK["réseau careertrack_backend (internal)"]
            A["careertrack-app<br/>Gunicorn / Flask :8000"]
            D[("careertrack-db<br/>MySQL 8.4 :3306")]
          end
          V[("volume<br/>careertrack_mysql_data")]
        end
        EBS[("Amazon EBS gp3 20 GiB<br/>chiffré (aws/ebs)")]
      end
    end

    SG --> N
    SG -->|"port 80 de l'hôte"| CB
    CB --> CERT
    CERT -.->|"montage lecture seule"| N
    CB -.->|"docker exec nginx -s reload"| N
    N -->|"HTTP interne"| A
    A -->|"MySQL 3306"| D
    D --- V
    V --- EBS
```

Répartition des ports sur l'instance :

| Port de l'hôte | Service | Exposition |
|---|---|---|
| 443 | Nginx (TLS) | Public (`0.0.0.0/0`) |
| 8080 | Nginx (HTTP), redirection `301` vers `https://13.38.91.160` | IP de l'administrateur uniquement (`/32`) |
| 80 | Réservé à Certbot `--standalone` (validation ACME) | Public (`0.0.0.0/0`), utilisé seulement pendant l'émission ou le renouvellement |
| 22 | SSH | IP de l'administrateur uniquement (`/32`) |
| 3306, 33060, 8000 | MySQL et Gunicorn | **Non publiés** (réseau Docker interne) |

> Le port 80 de l'hôte ne redirige pas les visiteurs vers HTTPS. La redirection HTTP → HTTPS est configurée sur le port **8080**. Les visiteurs accèdent directement à `https://13.38.91.160`.

---

## 7. Structure du projet

```text
CareerTrack/
├── app/
│   ├── __init__.py              # Application factory, ProxyFix, erreurs, en-têtes de sécurité
│   ├── extensions.py            # db, migrate, login_manager, csrf
│   ├── constants.py             # statuts, domaines, contrats, sources, couleurs
│   ├── models/                  # user, company, contact, application, reminder
│   ├── routes/                  # main, auth, dashboard, applications, companies,
│   │                            # contacts, reminders, calendar, analytics, profile, api
│   ├── forms/                   # auth, application, company, contact, reminder, profile
│   ├── services/                # analytics_service, notification_service, export_service
│   ├── utils/                   # helpers (IDOR, limiteur de connexion), validators
│   ├── templates/               # base, landing, layouts/, components/, pages par module, errors/
│   └── static/                  # css/ (7 fichiers), js/ (8 fichiers), images/ (logo, favicon, illustrations)
├── database/init.sql            # création des bases et de l'utilisateur MySQL (installation locale)
├── docker/
│   ├── entrypoint.sh            # attente MySQL, migrations, données de démo, Gunicorn
│   ├── gunicorn.conf.py         # paramètres Gunicorn
│   └── mysql-init/01-create-test-database.sh
├── migrations/                  # Alembic — révision 0001_initial
├── nginx/
│   ├── default.conf             # configuration locale (HTTP)
│   └── aws.conf                 # configuration AWS (redirection 8080 → HTTPS, TLS sur 443)
├── scripts/
│   ├── seed.py                  # données de démonstration (idempotent)
│   └── reload-nginx.sh          # hook de renouvellement TLS (copie versionnée)
├── tests/                       # 11 modules Pytest + conftest.py
├── Dockerfile                   # étapes builder / runtime / test
├── docker-compose.yml           # pile locale
├── docker-compose.aws.yml       # pile AWS (fichier Compose complet, pas un override)
├── .env.example                 # variables de l'installation locale
├── .env.docker.example          # variables de la pile Docker
├── .dockerignore  .gitattributes  .gitignore
├── config.py                    # DevelopmentConfig, ProductionConfig, TestingConfig
├── run.py                       # point d'entrée (app = create_app(...))
├── requirements.txt  requirements-dev.txt  pytest.ini
├── README.md  README_DOCKER.md  README_AWS.md
```

---

## 8. Installation locale sans Docker

**Prérequis** : Windows 10/11, Python 3.10 ou plus récent, MySQL 8 (8.4 utilisé), VS Code.

```powershell
# 1. Environnement virtuel et dépendances
python -m venv venv
.\venv\Scripts\Activate.ps1
pip install -r requirements-dev.txt

# 2. Base et utilisateur MySQL
#    (remplacez d'abord replace_with_password dans database/init.sql)
$env:Path += ";C:\Program Files\MySQL\MySQL Server 8.4\bin"
Get-Content .\database\init.sql | mysql -u root -p

# 3. Configuration
Copy-Item .env.example .env
python -c "import secrets; print(secrets.token_hex(32))"   # à coller dans SECRET_KEY
#    Renseignez aussi MYSQL_PASSWORD (même valeur que dans init.sql)

# 4. Tables, données de démonstration, lancement
flask db upgrade
python scripts/seed.py
python run.py
```

L'application est disponible sur **http://127.0.0.1:5000**. Compte de démonstration : `demo@example.com` / `Demo1234!` (données fictives).

| Problème rencontré en local | Solution |
|---|---|
| `mysql` n'est pas reconnu | Ajouter `C:\Program Files\MySQL\MySQL Server 8.4\bin` au `PATH` |
| `Can't connect to MySQL server on 'localhost:3306'` | Serveur non configuré : lancer MySQL Configurator, ou démarrer le service `MySQL84` |
| `Access denied for user 'root'@'localhost' (using password: NO)` | Se connecter avec `-p` et le mot de passe root défini à l'installation |

---

## 9. Installation locale avec Docker

Le guide complet se trouve dans **[README_DOCKER.md](README_DOCKER.md)**. En résumé :

```powershell
Copy-Item .env.docker.example .env.docker      # puis renseigner SECRET_KEY et les mots de passe
docker compose build
docker compose up -d
docker compose ps                               # 3 services "healthy"
```

L'application est disponible sur **http://localhost:8080**. Si le port 8080 est déjà occupé, ajoutez `HTTP_PORT=9090` dans le fichier `.env` local : c'est la configuration utilisée sur le PC de développement, accessible sur `http://localhost:9090`.

---

## 10. Variables d'environnement

| Variable | Local (`.env`) | Docker (`.env.docker`) | Description |
|---|---|---|---|
| `SECRET_KEY` | ✔ | ✔ | Clé Flask (sessions, CSRF). Obligatoire |
| `MYSQL_HOST` / `MYSQL_PORT` | `localhost` / `3306` | imposé `db` / `3306` par Compose | Serveur MySQL |
| `MYSQL_DATABASE` | ✔ | ✔ | Base principale (`careertrack`) |
| `MYSQL_USER` / `MYSQL_PASSWORD` | ✔ | ✔ | Compte applicatif dédié (`careertrack_user`) |
| `MYSQL_ROOT_PASSWORD` | — | ✔ | Mot de passe root du conteneur MySQL |
| `MYSQL_TEST_DATABASE` | — | ✔ | Base de test séparée (`careertrack_test`) |
| `SEED_DEMO_DATA` | — | ✔ | `true` en local, **`false` en production AWS** |
| `SESSION_COOKIE_SECURE` | — | ✔ | **`true` en production AWS** (HTTPS) |
| `GUNICORN_WORKERS` / `THREADS` / `TIMEOUT` | — | ✔ | `1` / `8` / `60` |
| `FLASK_APP` / `FLASK_CONFIG` | `run.py` / `development` | `production` (imposé) | Point d'entrée et configuration |
| `HTTP_PORT` | facultatif | — | Port HTTP publié par Nginx (défaut 8080) |
| `TEST_DATABASE_URL` | facultatif | — | URL complète d'une base MySQL de test |

Les fichiers `.env` et `.env.docker` sont ignorés par Git et exclus du contexte de build Docker. Seuls les modèles `.env.example` et `.env.docker.example` sont versionnés.

---

## 11. Base de données et migrations

- **Moteur** : MySQL 8, en `utf8mb4`.
- **ORM** : SQLAlchemy.
- **Migrations** : Flask-Migrate (Alembic), avec une révision initiale `migrations/versions/0001_initial_schema.py` qui crée les 5 tables, les index et les clés étrangères.

| Contexte | Commande |
|---|---|
| Local | `flask db upgrade` |
| Docker / AWS | Exécutée automatiquement par `docker/entrypoint.sh` à chaque démarrage. Seules les migrations manquantes sont appliquées |
| Révision courante | `flask db current` → `0001_initial (head)` |
| Données de démonstration | `python scripts/seed.py` : idempotent, ne crée pas de doublons. `--reset` régénère le compte de démo |

Le schéma est géré **exclusivement** par les migrations. Le script `docker/mysql-init/01-create-test-database.sh` crée seulement la base de test et ses droits, sans aucune table.

---

## 12. Services Docker

| Service | Conteneur | Image | Port | Réseaux | Healthcheck |
|---|---|---|---|---|---|
| `db` | `careertrack-db` | `mysql:8.4` | 3306 (interne) | backend | `SELECT 1` en TCP avec le compte applicatif |
| `app` | `careertrack-app` | `careertrack-app:latest` (Dockerfile, cible `runtime`) | 8000 (interne) | backend | `GET /healthz`, qui vérifie aussi MySQL |
| `nginx` | `careertrack-nginx` | `nginx:1.27-alpine` | local : `8080:80` · AWS : `8080:80` et `443:443` | frontend + backend | `GET /nginx-health` |
| `tests` (profil `test`) | `careertrack-tests` | `careertrack-tests:latest` (cible `test`) | — | backend | — |

Points clés :

- **Utilisateur** : l'application s'exécute avec un utilisateur non-root (`careertrack`, UID 10001).
- **Ordre de démarrage** : `depends_on` avec `condition: service_healthy`, donc db → app → nginx.
- **Redémarrage** : `restart: unless-stopped`.
- **Persistance** : le volume `careertrack_mysql_data` contient les données MySQL.
- **Isolation** : le réseau `careertrack_backend` est `internal: true`.

Détails dans [README_DOCKER.md](README_DOCKER.md).

---

## 13. Tests disponibles

La suite Pytest (`tests/`) compte 11 modules et 69 fonctions de test. Certaines sont paramétrées, ce qui donne **86 tests collectés** :

| Module | Couverture fonctionnelle |
|---|---|
| `test_auth.py` | Inscription, unicité de l'e-mail, validation, connexion, « Se souvenir de moi », redirection `next` sûre, limitation des tentatives, déconnexion en POST |
| `test_applications.py` | Ajout, consultation, modification, suppression ; validation ; recherche, filtres, tri, pagination ; changement de statut par API ; Kanban ; contacts d'une entreprise |
| `test_companies.py` | Ajout, consultation, modification, suppression ; validation ; suppression bloquée si des éléments sont liés ; filtres et pagination |
| `test_contacts.py` | Ajout, consultation, modification, suppression ; validation ; détachement des candidatures ; filtres |
| `test_reminders.py` | Ajout, consultation, modification, suppression ; API de complétion ; création depuis le calendrier ; catégories ; notifications ; événements du calendrier |
| `test_analytics.py` | Calcul des indicateurs, division par zéro, filtre de période, isolation |
| `test_export.py` | Export CSV et Excel, protection contre l'injection de formules |
| `test_isolation.py` | Isolation stricte entre utilisateurs (IDOR, API, formulaires, couche modèle, suppression de compte) |
| `test_security.py` | Routes privées, réponses 401 de l'API, pages d'erreur, en-têtes de sécurité, XSS, injection SQL, CSRF (formulaires et API JSON) |
| `test_profile.py` | Profil, mot de passe, thème, suppression du compte |

```powershell
# Local, base SQLite en mémoire (aucun MySQL requis)
pytest

# Docker, base MySQL séparée careertrack_test
docker compose --profile test run --rm --build tests
```

**Résultats réellement obtenus** :

| Environnement | Résultat |
|---|---|
| SQLite en mémoire et MariaDB 10.11 (environnement de développement de l'assistant) | 86 passed |
| PC Windows, conteneur `tests` sur MySQL 8.4 (`careertrack_test`) | **86 passed** (72,6 s) |
| Instance AWS EC2 | Non exécuté. La validation AWS repose sur les tests de déploiement (§ 16) |

Aucun taux de couverture de code n'a été mesuré.

---

## 14. Déploiement AWS — synthèse

Le guide pas à pas complet se trouve dans **[README_AWS.md](README_AWS.md)**.

| Élément | Configuration |
|---|---|
| Service | Amazon EC2, modèle IaaS |
| Région / zone | Europe (Paris) `eu-west-3` / `eu-west-3a` |
| Instance | `CareerTrack-Server`, t3.small (2 vCPU, 2 GiB) |
| Système | Ubuntu Server 24.04 LTS, x86_64 |
| Stockage | EBS gp3 20 GiB, 3000 IOPS, 125 MiB/s, chiffré (`aws/ebs`) |
| Réseau | VPC et sous-réseau par défaut, IPv4 publique `13.38.91.160` (non Elastic) |
| Security Group | `launch-wizard-1` : 22 et 8080 limités à l'IP de l'administrateur, 80 et 443 publics |
| Base de données | MySQL 8.4 en conteneur sur la même instance (pas d'Amazon RDS) |
| HTTPS | Let's Encrypt, certificat pour l'adresse IP, profil `shortlived` (environ 6 jours), Certbot 5.11.0 (snap) |
| Renouvellement | `snap.certbot.renew.timer` et hook `reload-nginx.sh`. Simulation réussie, premier renouvellement réel à vérifier |
| Fichiers spécifiques | `docker-compose.aws.yml`, `nginx/aws.conf`, `scripts/reload-nginx.sh` |

Démarrage sur le serveur :

```bash
sudo docker compose --env-file .env.docker -f docker-compose.aws.yml up -d --build
```

---

## 15. Sécurité

Les mesures ci-dessous ont été mises en place et vérifiées. Elles ne remplacent pas un audit de sécurité complet, qui n'a pas été réalisé.

### Application (vérifié dans le code)

| Mesure | Implémentation |
|---|---|
| Hachage des mots de passe | Werkzeug `generate_password_hash` / `check_password_hash` |
| Protection CSRF | `CSRFProtect` global ; champ caché dans les formulaires ; en-tête `X-CSRFToken` pour les requêtes Fetch |
| Injection SQL | Requêtes paramétrées via l'ORM ; jokers `%` et `_` échappés dans les recherches |
| XSS | Échappement automatique Jinja2, `textContent` / `escapeHtml` côté JavaScript, URL limitées à `http(s)` |
| En-têtes HTTP (Flask) | `Content-Security-Policy`, `X-Frame-Options: DENY`, `X-Content-Type-Options: nosniff`, `Referrer-Policy` |
| Isolation des données | Filtrage par `user_id` ; `get_owned_or_404` (renvoie 404 pour les objets d'autrui, contre l'IDOR) ; choix des formulaires limités aux données de l'utilisateur ; contrôle `before_flush` |
| Limitation de connexion | 5 échecs en 15 minutes par couple IP + e-mail. Derrière Nginx, `ProxyFix` (un seul saut de confiance) récupère la vraie IP, et un `X-Forwarded-For` falsifié ne permet pas de contourner la limite |
| Méthodes HTTP | Toute modification ou suppression passe par POST, avec une confirmation modale |
| Redirections | Le paramètre `next` est limité au même hôte |
| Exports | Les cellules commençant par `=`, `+`, `-`, `@`… sont neutralisées |
| Cookies | `HttpOnly` et `SameSite=Lax` ; **`Secure` en production** (`SESSION_COOKIE_SECURE=true`) |
| Mode debug | Désactivé dans `ProductionConfig` |

### Conteneurs et infrastructure

| Mesure | Mise en œuvre |
|---|---|
| Accès SSH | Paire de clés RSA (`careertrack-key.pem`, jamais versionnée) ; port 22 limité à l'IP de l'administrateur (`/32`) |
| Port 8080 | Limité à l'IP de l'administrateur (`/32`) |
| Exposition publique | Seuls les ports 443 (HTTPS) et 80 (validation ACME) sont ouverts à tous |
| Services internes | MySQL (3306/33060) et Gunicorn (8000) ne sont pas publiés ; réseau `careertrack_backend` interne |
| TLS | Certificat Let's Encrypt ; `ssl_protocols TLSv1.2 TLSv1.3` ; certificats montés en lecture seule dans Nginx |
| Stockage | Volume EBS chiffré (`aws/ebs`) |
| Secrets | Générés avec `openssl rand` ; `.env.docker` en `chmod 600` ; ignorés par Git (`.env.docker`, `*.bak`, `*.pem`, `*.key`) ; absents de l'image Docker |
| Production | Données de démonstration désactivées (`SEED_DEMO_DATA=false`) |
| Processus | Utilisateur non-root dans le conteneur applicatif ; Gunicorn comme serveur WSGI |
| Supervision de base | Healthchecks des 3 conteneurs |
| GitHub | Fine-grained Personal Access Token limité au dépôt CareerTrack (Contents : Read and write) |

---

## 16. Résultats obtenus

| Test | Résultat |
|---|---|
| Suite Pytest locale (Docker, MySQL 8.4) | 86 passed |
| Pile Docker locale : 3 conteneurs healthy et persistance après `down` / `up` | Réussi |
| Création de l'instance EC2 / vérifications d'état AWS | Réussi / 3/3 |
| Connexion SSH | Réussi |
| Installation de Docker et test `hello-world` | Réussi |
| Clonage GitHub et validation `docker compose config` | Réussi |
| Construction des images et démarrage des conteneurs | Réussi |
| Healthchecks Flask/Gunicorn, MySQL et Nginx | Healthy |
| Premier accès HTTP (`curl -I http://localhost:8080`) | 200 OK |
| Accès depuis le navigateur, création d'entreprises et de candidatures | Réussi |
| Persistance après recréation des conteneurs sur AWS | Réussi |
| Certificat TLS staging puis production | Réussi |
| `nginx -t` | Réussi |
| Accès HTTPS (`curl` sans `-k`, navigateur) | 200 OK |
| Cookie `Secure` / `HttpOnly` / `SameSite=Lax` | Activé |
| Redirection HTTP 8080 vers HTTPS | 301 |
| Renouvellement TLS simulé (`--dry-run --run-deploy-hooks`) | Réussi |
| **Premier renouvellement TLS réel** | **À vérifier** |
| Séparation des configurations locale et AWS | Réussi |
| Protection des fichiers sensibles (`git check-ignore`) | Vérifiée |
| Push GitHub, Pull Request #2 fusionnée | Réussi |
| Synchronisation AWS / GitHub / PC (`610be4b`) | Réussi |

---

## 17. Limites et perspectives

### Limites de l'architecture actuelle

- **Une seule instance EC2** : pas de haute disponibilité, de Load Balancer ni d'Auto Scaling.
- **MySQL sur la même instance** que l'application : pas d'Amazon RDS.
- **Pas de nom de domaine ni d'Elastic IP** : l'adresse IPv4 publique peut changer après un Stop/Start, ce qui rendrait invalides le certificat et `nginx/aws.conf`, où l'adresse IP est écrite en dur.
- **Certificat IP de courte durée** (environ 6 jours) : le premier renouvellement réel reste à observer.
- **Pas de sauvegarde externe** de la base confirmée : le volume Docker n'est pas une sauvegarde.
- **Pas de supervision applicative avancée** ni de pipeline CI/CD de déploiement automatique.
- **Tests sur AWS** : la suite Pytest n'a pas été exécutée sur l'instance.
- **Limiteur de connexion en mémoire** : il se réinitialise au redémarrage du conteneur et ne s'applique qu'à un seul processus Gunicorn.

### Perspectives (non réalisées)

- Elastic IP et nom de domaine avec Route 53, et adresse ou domaine paramétrés dans Nginx.
- Migration de MySQL vers Amazon RDS, avec sauvegardes automatiques.
- Amazon CloudWatch (logs, métriques, alertes) et AWS Secrets Manager.
- Pipeline CI/CD avec GitHub Actions (tests, build, déploiement).
- Application Load Balancer, Amazon ECS ou Kubernetes, Infrastructure as Code avec Terraform.
- Tests de charge et tests de sécurité (scan de vulnérabilités, en-têtes TLS).

---

## 18. Captures d'écran

Aucune capture n'est encore versionnée. Captures recommandées pour le compte rendu, à placer dans un dossier `docs/screenshots/` à créer :

| Capture suggérée | Contenu |
|---|---|
| Page d'accueil | `https://13.38.91.160` avec le cadenas HTTPS |
| Tableau de bord | Compteurs et graphiques |
| Vue Kanban | Colonnes par statut |
| Calendrier | Vue mensuelle avec événements |
| Statistiques | Graphiques et filtres de période |
| Console AWS EC2 | Instance `CareerTrack-Server` en cours d'exécution, vérifications 3/3 |
| Security Group | Règles entrantes `launch-wizard-1` (IP personnelle masquée) |
| Terminal | `docker compose ps` (3 services healthy) et `certbot certificates` |

Pour les afficher dans ce README : `![Tableau de bord](docs/screenshots/dashboard.png)`.

---

## 19. Liens utiles

| Ressource | Lien |
|---|---|
| Application déployée | https://13.38.91.160 |
| Dépôt GitHub | https://github.com/AouannarDoua/CareerTrack |
| Guide Docker | [README_DOCKER.md](README_DOCKER.md) |
| Guide AWS | [README_AWS.md](README_AWS.md) |
| Documentation Flask | https://flask.palletsprojects.com/ |
| Documentation Docker Compose | https://docs.docker.com/compose/ |
| Amazon EC2 | https://docs.aws.amazon.com/ec2/ |
| Let's Encrypt | https://letsencrypt.org/docs/ |
| Certbot | https://eff-certbot.readthedocs.io/ |

---

## 20. Auteur

**Doua Aouannar**
Cycle ingénieur en Intelligence Artificielle — École Nationale de l'Intelligence Artificielle et du Digital (ENIAD)
Mini-projet 2 : Déploiement d'une application Web sur le Cloud — Année universitaire 2026-2027

GitHub : [AouannarDoua](https://github.com/AouannarDoua)
