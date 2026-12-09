# CareerTrack — Dockerisation

Navigation : [README.md](README.md) (présentation du projet) · **README_DOCKER.md** (ce guide) · [README_AWS.md](README_AWS.md) (déploiement AWS EC2 + HTTPS)

Ce document décrit la phase de conteneurisation du mini-projet : faire tourner CareerTrack dans trois conteneurs Docker, en local, avec une configuration directement réutilisable sur un serveur Ubuntu. Le déploiement sur AWS EC2 et la configuration HTTPS sont décrits dans [README_AWS.md](README_AWS.md).

**État de cette phase** : terminée et validée sur le PC de développement (Windows, Docker Desktop, Docker Engine 29.5.2, Compose v5.1.3) :

- les 3 conteneurs sont `healthy` ;
- l'application est accessible via Nginx ;
- `86 passed` dans le conteneur de tests ;
- les données persistent après `down` / `up`.

Ce travail a été fusionné dans `main` (Pull Request #1).

### Configurations Docker du dépôt

| Fichier | Usage | Nginx | Ports publiés |
|---|---|---|---|
| `docker-compose.yml` | Développement et tests en local (HTTP) | `nginx/default.conf` | `${HTTP_PORT:-8080}:80` |
| `docker-compose.aws.yml` | Production sur AWS EC2 (HTTPS), voir [README_AWS.md](README_AWS.md) | `nginx/aws.conf` + `/etc/letsencrypt:ro` | `${HTTP_PORT:-8080}:80` et `443:443` |

`docker-compose.aws.yml` est un fichier Compose **complet et indépendant**, pas un override. Les services `db`, `app` et `tests` y sont identiques à ceux de `docker-compose.yml`. Toute modification de ces services doit donc être reportée dans les deux fichiers.

---

## 1. Architecture

```mermaid
flowchart LR
    U["Navigateur<br/>http://localhost:8080"] -->|"HTTP :8080 → :80"| N

    subgraph host["Machine hôte (Docker Desktop / EC2)"]
      subgraph front["réseau careertrack_frontend"]
        N["careertrack-nginx<br/>nginx:1.27-alpine<br/>reverse proxy + fichiers statiques"]
      end
      subgraph back["réseau careertrack_backend (internal: true)"]
        A["careertrack-app<br/>Python 3.12 + Gunicorn<br/>Flask CareerTrack :8000"]
        D[("careertrack-db<br/>MySQL 8.4<br/>:3306 non publié")]
      end
      V[("volume<br/>careertrack_mysql_data")]
    end

    N -->|"proxy_pass http://app:8000"| A
    A -->|"mysql+pymysql://…@db:3306"| D
    D --- V
```

Le flux d'une requête est : **Navigateur → Nginx → Gunicorn/Flask → MySQL**.

| Conteneur | Image | Rôle | Exposition |
|---|---|---|---|
| `careertrack-nginx` | `nginx:1.27-alpine` | Reçoit les requêtes HTTP, sert directement `/static/` avec cache, transmet le reste à Gunicorn avec les en-têtes `X-Forwarded-*`, bloque `/healthz` depuis l'extérieur | **Seul port publié** : `${HTTP_PORT:-8080}:80` |
| `careertrack-app` | `careertrack-app:latest` (construite par le `Dockerfile`) | Attend MySQL, applique les migrations, insère les données de démo si demandé, puis lance Gunicorn (`run:app`) en utilisateur non-root | Port 8000, visible uniquement sur le réseau interne |
| `careertrack-db` | `mysql:8.4` | Stocke les données dans un volume persistant. Le script d'initialisation crée uniquement la base de test | Aucun port publié |
| `careertrack-tests` (profil `test`) | `careertrack-tests:latest` (cible `test`) | Lance Pytest sur la base séparée `careertrack_test` | Aucun, conteneur jetable |

Réseaux :

- **`careertrack_frontend`** : seul Nginx y est connecté, c'est par ce réseau que passe le port publié.
- **`careertrack_backend`** : réseau `internal: true`. Les conteneurs `app` et `db` n'ont aucune route vers l'extérieur, et aucun port n'y est publié.

## 2. Fichiers de cette phase

### Fichiers ajoutés

| Fichier | Contenu |
|---|---|
| `Dockerfile` | Build en 3 étapes : `builder` (wheels), `runtime` (image finale non-root avec Gunicorn), `test` (runtime + pytest) |
| `.dockerignore` | Exclut les secrets (`.env*`), venv, caches, logs, Git, documentation et fichiers Docker du contexte de build |
| `docker-compose.yml` | Services `db`, `app`, `nginx` et `tests` (profil), deux réseaux, un volume, healthchecks, `depends_on` conditionnels, `restart` |
| `nginx/default.conf` | Reverse proxy, fichiers statiques, timeouts, gzip, téléchargements, `/healthz` bloqué |
| `docker/entrypoint.sh` | Attente réelle de MySQL, `flask db upgrade`, données de démo facultatives, `exec` de la commande |
| `docker/gunicorn.conf.py` | Paramètres Gunicorn surchargeables par variables d'environnement |
| `docker/mysql-init/01-create-test-database.sh` | Création de la base de test et des droits associés, exécutée une seule fois quand le volume est vide |
| `.env.docker.example` | Modèle des variables de la pile Docker |
| `.gitattributes` | Force les fins de ligne LF sur `*.sh`, le `Dockerfile` et les `.conf`, même sous Windows |
| `README_DOCKER.md` | Ce document |

### Fichiers modifiés (à remplacer)

| Fichier | Modification | Raison |
|---|---|---|
| `config.py` | Ajout de `ProductionConfig` (`DEBUG=False`, `PROXY_FIX_HOPS`, cookies `Secure` activables) et de l'entrée `"production"`. `TestingConfig` peut construire l'URL MySQL de test à partir de `MYSQL_TEST_DATABASE` | Mode production dans le conteneur, et tests sur une base MySQL séparée sans écrire le mot de passe dans une URL |
| `app/__init__.py` | Application de `werkzeug.middleware.proxy_fix.ProxyFix` si `PROXY_FIX_HOPS` est défini (production uniquement) | Derrière Nginx, l'adresse IP réelle (utilisée par la limitation de connexion), le schéma et l'hôte doivent venir des en-têtes du proxy, avec une seule source de confiance |
| `app/routes/main.py` | Nouvelle route `GET /healthz` qui exécute `SELECT 1` et renvoie 200 ou 503 | Healthcheck du conteneur `app`, qui vérifie aussi la connexion à MySQL |
| `requirements.txt` | Ajout de `gunicorn==23.0.0` | Serveur WSGI de production. Il s'installe sans problème sous Windows : `python run.py` reste utilisable en local |
| `.gitignore` | Ajout de `.env.docker` | Ne jamais envoyer les secrets Docker sur GitHub |

Le design, les routes, les modèles, les migrations et les fonctionnalités n'ont pas été modifiés. Le lancement sans Docker (`python run.py` avec la configuration `development`) fonctionne toujours.

## 3. Prérequis

- Windows 10/11 avec **Docker Desktop** (backend WSL2), Docker Engine 29 et Docker Compose v5. Vérification :
  ```powershell
  docker version
  docker compose version
  docker run --rm hello-world
  ```
- Une connexion Internet au premier build, pour télécharger `python:3.12-slim`, `mysql:8.4`, `nginx:1.27-alpine` et les paquets PyPI.
- Le port **8080** libre. Sinon, définissez `HTTP_PORT` (voir § 5).

> Le service MySQL84 installé sous Windows n'entre pas en conflit avec la pile : le conteneur MySQL ne publie aucun port sur la machine.

## 4. Installation pas à pas (PowerShell, à la racine du projet)

### 4.1 Copier les fichiers de cette phase

Décompressez `CareerTrack_Docker.zip` **à la racine de CareerTrack**, puis acceptez de remplacer les 5 fichiers modifiés.

### 4.2 Préparer les variables d'environnement Docker

```powershell
Copy-Item .env.docker.example .env.docker
python -c "import secrets; print(secrets.token_hex(32))"
```

Ouvrez `.env.docker` et remplacez :

- `SECRET_KEY` par la clé générée ;
- `MYSQL_PASSWORD` par le mot de passe de l'utilisateur applicatif `careertrack_user` ;
- `MYSQL_ROOT_PASSWORD` par le mot de passe root du conteneur MySQL. Choisissez-en un différent du précédent.

> Évitez le caractère `$` dans les mots de passe : Docker Compose l'interprète. Les caractères `@`, `:`, `/` et `#` sont acceptés, `config.py` les encode automatiquement.

### 4.3 Construire l'image

```powershell
docker compose build
```

### 4.4 Démarrer les conteneurs

```powershell
docker compose up -d
```

Le premier démarrage prend 30 à 60 secondes, le temps que MySQL initialise son volume. L'ordre est garanti par les healthchecks : `db` healthy → `app` healthy → `nginx`.

### 4.5 Vérifier l'état

```powershell
docker compose ps
```

Résultat attendu : les trois services `careertrack-db`, `careertrack-app` et `careertrack-nginx` sont `running (healthy)`. Dans la colonne PORTS, seul Nginx affiche `0.0.0.0:8080->80/tcp`.

### 4.6 Ouvrir l'application

Ouvrez **http://localhost:8080** et connectez-vous avec `demo@example.com` / `Demo1234!` (si `SEED_DEMO_DATA=true`).

## 5. Variables d'environnement

Le fichier `.env.docker` est lu par les conteneurs `db`, `app` et `tests`. Il est exclu de Git et du contexte de build Docker.

| Variable | Utilisée par | Description |
|---|---|---|
| `SECRET_KEY` | app | Clé Flask (sessions, CSRF). Obligatoire : l'entrypoint s'arrête si elle manque |
| `SESSION_COOKIE_SECURE` | app | `true` uniquement quand le site est servi en HTTPS |
| `SEED_DEMO_DATA` | app | `true` : insère le compte et les données de démo au démarrage. Le script est idempotent, il ne crée jamais de doublons |
| `MYSQL_DATABASE` | db + app | Base principale (`careertrack`) |
| `MYSQL_USER` / `MYSQL_PASSWORD` | db + app | Utilisateur dédié à CareerTrack, créé par l'image MySQL avec des droits limités à ses bases |
| `MYSQL_ROOT_PASSWORD` | db | Mot de passe root, jamais utilisé par l'application |
| `MYSQL_TEST_DATABASE` | db (init) + tests | Base de test séparée (`careertrack_test`) |
| `GUNICORN_WORKERS` / `GUNICORN_THREADS` / `GUNICORN_TIMEOUT` | app | Paramètres Gunicorn (défauts : 1 / 8 / 60) |
| `HTTP_PORT` | compose | Port publié par Nginx (défaut 8080). À définir dans le terminal : `$env:HTTP_PORT = "9090"` |

`MYSQL_HOST=db` et `FLASK_CONFIG=production` sont imposés dans `docker-compose.yml` : l'application utilise le nom du service `db`, jamais `localhost`.

> **Important** : MySQL ne lit `MYSQL_DATABASE`, `MYSQL_USER`, `MYSQL_PASSWORD`, `MYSQL_ROOT_PASSWORD` et le script `docker/mysql-init` **qu'à la création du volume**. Si vous changez un mot de passe ensuite, voyez la section « Erreurs fréquentes ».

## 6. Commandes Docker et Docker Compose

| Objectif | Commande |
|---|---|
| Construire l'image | `docker compose build` |
| Démarrer en arrière-plan | `docker compose up -d` |
| Construire et démarrer | `docker compose up -d --build` |
| État des conteneurs | `docker compose ps` |
| Logs de tous les services | `docker compose logs -f` |
| Logs d'un service | `docker compose logs -f app` (ou `db`, `nginx`) |
| 50 dernières lignes | `docker compose logs --tail 50 app` |
| Statut d'un healthcheck | `docker inspect --format '{{.State.Health.Status}}' careertrack-app` |
| Détail d'un healthcheck | `docker inspect --format '{{json .State.Health}}' careertrack-db` |
| Shell dans le conteneur app | `docker compose exec app sh` |
| Console MySQL | `docker compose exec db mysql -u careertrack_user -p careertrack` |
| Arrêter (données conservées) | `docker compose stop` |
| Redémarrer | `docker compose restart` |
| Supprimer les conteneurs (données conservées) | `docker compose down` |
| Supprimer aussi les données (**irréversible**) | `docker compose down -v` |

## 7. Volumes et réseaux

- **Volume `careertrack_mysql_data`** : contient `/var/lib/mysql`. Il survit à `stop`, `restart`, `down` et aux reconstructions d'image. Seul `docker compose down -v` (ou `docker volume rm careertrack_mysql_data`) le supprime.
  ```powershell
  docker volume ls
  docker volume inspect careertrack_mysql_data
  ```
- **Montages en lecture seule** :
  - `./nginx/default.conf` pour la configuration Nginx ;
  - `./app/static` pour les fichiers statiques servis par Nginx ;
  - `./docker/mysql-init` pour l'initialisation de MySQL.
- **Réseaux** :
  ```powershell
  docker network ls
  docker network inspect careertrack_backend
  ```
  `careertrack_backend` affiche `"Internal": true` et contient `careertrack-app`, `careertrack-db` et `careertrack-nginx`.

## 8. Initialisation de la base de données

1. **Première création du volume** : l'image MySQL crée la base `careertrack` et l'utilisateur `careertrack_user`, puis exécute `docker/mysql-init/01-create-test-database.sh`. Ce script crée seulement la base `careertrack_test` et ses droits, **aucune table**.
2. **À chaque démarrage de `app`**, `docker/entrypoint.sh` :
   - attend que MySQL accepte réellement une connexion avec le compte applicatif (jusqu'à 90 s) ;
   - exécute `flask db upgrade`, qui n'applique que les migrations manquantes. Au deuxième démarrage, aucune migration n'est relancée ;
   - exécute `python scripts/seed.py` si `SEED_DEMO_DATA=true`. Le script vérifie l'existence de chaque élément, il n'y a donc ni doublon ni suppression ;
   - lance Gunicorn avec `exec` : Gunicorn devient le PID 1 et reçoit correctement les signaux d'arrêt.
3. Le schéma est géré **uniquement par Flask-Migrate**. Ainsi, le script SQL d'initialisation n'entre jamais en conflit avec les migrations.

## 9. Procédure de test

### 9.1 Healthchecks

```powershell
docker compose ps
docker inspect --format '{{.State.Health.Status}}' careertrack-db
docker inspect --format '{{.State.Health.Status}}' careertrack-app
docker inspect --format '{{.State.Health.Status}}' careertrack-nginx
```

Les trois doivent afficher `healthy`.

### 9.2 Communication Flask ↔ MySQL

```powershell
docker compose exec app python -c "import urllib.request; print(urllib.request.urlopen('http://127.0.0.1:8000/healthz').read().decode())"
docker compose exec app flask db current
```

Résultat attendu :

- `{"database":"ok","status":"ok"}` ;
- `0001_initial (head)`.

### 9.3 Application via Nginx

```powershell
(Invoke-WebRequest http://localhost:8080/nginx-health -UseBasicParsing).Content
(Invoke-WebRequest http://localhost:8080/ -UseBasicParsing).StatusCode
(Invoke-WebRequest http://localhost:8080/static/css/main.css -UseBasicParsing).Headers["Expires"]
```

Résultat attendu : `ok`, `200`, puis une date d'expiration (le fichier statique est servi par Nginx).

`/healthz` n'est pas accessible depuis l'extérieur : `http://localhost:8080/healthz` renvoie 404.

Ensuite, dans le navigateur, vérifiez le parcours complet : connexion, candidatures, Kanban (glisser-déposer), entreprises, contacts, calendrier, rappels, statistiques, exports CSV et Excel, thème sombre, déconnexion.

### 9.4 MySQL n'est pas exposé

```powershell
docker compose port db 3306
docker ps --format "table {{.Names}}\t{{.Ports}}"
```

La première commande ne renvoie aucune adresse publiée. Dans la seconde, seul `careertrack-nginx` affiche `0.0.0.0:8080->80/tcp`.

### 9.5 Migrations (manuelles si besoin)

```powershell
docker compose exec app flask db upgrade
docker compose exec app flask db current
```

### 9.6 Données de démonstration (manuelles si besoin)

```powershell
docker compose exec app python scripts/seed.py
docker compose exec app python scripts/seed.py --reset
```

La première commande est idempotente. La seconde régénère les données du compte de démo.

### 9.7 Tests unitaires sur une base de test séparée

```powershell
docker compose --profile test run --rm --build tests
```

Cette commande construit l'image de test, attend MySQL et lance les 86 tests Pytest sur `careertrack_test`. Résultat attendu : `86 passed`. La base principale `careertrack` n'est jamais modifiée.

Pour lancer les mêmes tests hors Docker, sur SQLite en mémoire : `pytest`.

### 9.8 Persistance des données

```powershell
# 1. Créez une entreprise "Test Persistance" dans l'application, puis :
docker compose down
docker compose up -d
docker compose exec db mysql -u careertrack_user -p careertrack -e "SELECT name FROM companies WHERE name='Test Persistance';"
```

L'entreprise doit toujours être présente. Dans les logs (`docker compose logs app`), aucune ligne `Running upgrade` n'apparaît au second démarrage, et le seed indique `Aucun doublon créé`.

### 9.9 Arrêter et redémarrer

```powershell
docker compose stop
docker compose start
docker compose restart app
```

### 9.10 Reconstruire après une modification du code

```powershell
docker compose up -d --build app
docker compose logs -f app
```

- **Code Python** : il est copié dans l'image, il faut donc reconstruire avec la commande ci-dessus.
- **Fichiers statiques** (CSS, JS, images) : ils sont montés depuis `./app/static` et pris en compte immédiatement (Ctrl+F5 dans le navigateur).
- **Configuration Nginx** : appliquez-la avec `docker compose restart nginx`.

## 10. Choix techniques

| Choix | Justification |
|---|---|
| `python:3.12-slim` + build multi-étapes | Image officielle légère, compatible avec toutes les dépendances. Les wheels sont construites dans une étape séparée, et la couche `requirements.txt` reste en cache tant que les dépendances ne changent pas |
| Utilisateur `careertrack` (UID 10001) | Le processus applicatif ne tourne jamais en root |
| Gunicorn `gthread`, 1 worker × 8 threads | Serveur WSGI de production. Un seul processus garde exacte la limitation des tentatives de connexion (stockée en mémoire). Configurable par `GUNICORN_WORKERS` |
| Commande `run:app` | `run.py` est le véritable point d'entrée : il expose `app = create_app(FLASK_CONFIG)` |
| `ProxyFix` avec 1 saut de confiance | Nginx ajoute `X-Forwarded-For`. Flask ne prend que la dernière valeur, ajoutée par Nginx : un client ne peut donc pas usurper son IP pour contourner la limitation de connexion |
| `resolver 127.0.0.11` + `proxy_pass` avec variable | Nginx résout `app` à chaque requête : un conteneur `app` recréé, avec une nouvelle IP, est retrouvé sans redémarrer Nginx |
| Fichiers statiques servis par Nginx | Ils ne consomment aucun thread Python et sont mis en cache 7 jours |
| Réseau `backend` en `internal: true` | MySQL et Gunicorn sont injoignables depuis la machine hôte et Internet. Seul Nginx est publié |
| Healthcheck MySQL en TCP sur `127.0.0.1` avec le compte applicatif | Il ne devient « healthy » qu'une fois le vrai serveur démarré (pas le serveur temporaire d'initialisation) et le compte créé |
| Healthcheck app sur `/healthz` | Il vérifie le processus et la connexion à la base. `/healthz` est bloqué par Nginx |
| `restart: unless-stopped` | Redémarrage automatique après un crash ou un redémarrage de Docker, sans relancer un service arrêté volontairement |
| `env_file: .env.docker` partagé par `db` et `app` | Les identifiants sont définis à un seul endroit, aucun secret n'est dans l'image ou dans le YAML |
| LF forcé (`.gitattributes`) + `sed` dans le Dockerfile | Évite l'erreur `exec format error` ou `/bin/sh^M` quand le dépôt est cloné sous Windows |
| Pas d'attribut `version:` dans Compose | Attribut obsolète avec Compose v2 et versions suivantes |

## 11. Erreurs fréquentes

| Symptôme | Cause et solution |
|---|---|
| `env file ... .env.docker not found` | Le fichier n'a pas été créé : `Copy-Item .env.docker.example .env.docker` |
| `Bind for 0.0.0.0:8080 failed: port is already allocated` | Le port 8080 est déjà utilisé : `$env:HTTP_PORT = "9090"; docker compose up -d`, puis ouvrez http://localhost:9090 |
| `careertrack-app` redémarre en boucle avec `SECRET_KEY is missing` | Renseignez `SECRET_KEY` dans `.env.docker`, puis `docker compose up -d` |
| `MySQL still unreachable: (1045, Access denied ...)` | Le mot de passe de `.env.docker` a changé après la création du volume. Si les données ne comptent pas : `docker compose down -v` puis `docker compose up -d`. Sinon : `docker compose exec db mysql -u root -p -e "ALTER USER 'careertrack_user'@'%' IDENTIFIED BY 'nouveau_mdp';"` |
| `502 Bad Gateway` | L'application n'est pas encore prête ou a planté : `docker compose ps` puis `docker compose logs --tail 100 app` |
| `careertrack-db` reste `starting` ou `unhealthy` | Le premier démarrage peut dépasser 60 s sur une machine lente : `docker compose logs db`. Vérifiez aussi que `MYSQL_USER` et `MYSQL_PASSWORD` ne sont pas vides |
| `exec /app/docker/entrypoint.sh: no such file or directory` ou `/bin/sh^M` | Fins de ligne CRLF. Dans VS Code, cliquez sur « CRLF » en bas à droite, choisissez « LF » et enregistrez. Faites de même pour `docker/mysql-init/*.sh`, puis `docker compose build --no-cache app` |
| La base de test n'existe pas (tests : `Unknown database 'careertrack_test'`) | Le volume a été créé avant l'ajout du script d'initialisation. Exécutez :<br>`docker compose exec db sh -c 'mysql -uroot -p"$MYSQL_ROOT_PASSWORD" -e "CREATE DATABASE IF NOT EXISTS careertrack_test CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci; GRANT ALL ON careertrack_test.* TO \"$MYSQL_USER\"@\"%\";"'` |
| Page sans style ni graphiques | Bootstrap, Chart.js et FullCalendar sont chargés depuis jsDelivr : vérifiez l'accès à Internet. Pour les fichiers locaux, `docker compose logs nginx` |
| Fichiers statiques en 404 | Docker Desktop doit pouvoir accéder au dossier du projet (Settings → Resources → File sharing). Lancez `docker compose` depuis la racine du projet |
| `Error response from daemon: ... docker_engine` | Docker Desktop n'est pas démarré, ou WSL2 est arrêté : lancez Docker Desktop et attendez « Engine running » |

## 12. Git : enregistrement de la phase sur `feature/docker`

Commandes utilisées pour enregistrer cette phase. La branche a ensuite été fusionnée dans `main` via la Pull Request #1 (commit de fusion `30ac7d7`).

```powershell
git checkout -b feature/docker
git add Dockerfile .dockerignore .gitattributes docker-compose.yml nginx/default.conf `
        docker/entrypoint.sh docker/gunicorn.conf.py docker/mysql-init/01-create-test-database.sh `
        .env.docker.example README_DOCKER.md `
        config.py app/__init__.py app/routes/main.py requirements.txt .gitignore
git status            # .env et .env.docker ne doivent PAS apparaître
git commit -m "feat(docker): conteneurisation Nginx + Gunicorn + MySQL avec healthchecks et tests"
git push -u origin feature/docker
```

Si le dépôt contenait déjà des scripts avec des fins de ligne CRLF, normalisez-les une fois après avoir ajouté `.gitattributes` :

```powershell
git add --renormalize .
git commit -m "chore: normalisation des fins de ligne (LF)"
```

> Lors du commit sous Windows, Git affiche des avertissements « LF will be replaced by CRLF » pour les fichiers Python et Markdown. Ils sont sans conséquence. Les fichiers sensibles aux fins de ligne (`*.sh`, `Dockerfile`, `*.conf`, `docker-compose.yml`) n'apparaissent pas dans ces avertissements : ils sont protégés en LF par `.gitattributes`.

---

## 13. Résultats obtenus en local

| Vérification (PC Windows, Docker Desktop) | Résultat |
|---|---|
| `docker compose build` | Image `careertrack-app:latest` construite |
| `docker compose up -d` puis `docker compose ps` | `careertrack-db`, `careertrack-app` et `careertrack-nginx` **healthy** |
| Port 8080 déjà occupé sur le PC | Résolu avec `HTTP_PORT=9090` dans le fichier `.env` local → http://localhost:9090 |
| `docker compose --profile test run --rm --build tests` | **86 passed** (72,6 s), sur la base `careertrack_test` |
| Persistance (`down` puis `up`, entreprise « Test Persistance ») | Données conservées (11 entreprises en base) |
| `git push -u origin feature/docker` | Commit `85fdcef`, 15 fichiers |

Pour la suite (instance EC2, Security Group, certificat Let's Encrypt, redirection HTTPS), voir **[README_AWS.md](README_AWS.md)**.
