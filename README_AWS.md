# CareerTrack — Déploiement sur AWS EC2 avec HTTPS

> Guide complet et reproductible du déploiement de CareerTrack sur **Amazon EC2** (région Paris), avec Docker Compose, Nginx, MySQL 8.4 et un certificat **Let's Encrypt** délivré pour l'adresse IP publique.

![AWS](https://img.shields.io/badge/AWS-EC2%20t3.small-FF9900?logo=amazonaws&logoColor=white)
![Ubuntu](https://img.shields.io/badge/Ubuntu-24.04%20LTS-E95420?logo=ubuntu&logoColor=white)
![Docker](https://img.shields.io/badge/Docker-29.10.1-2496ED?logo=docker&logoColor=white)
![TLS](https://img.shields.io/badge/TLS-1.2%20%7C%201.3-003A70?logo=letsencrypt&logoColor=white)

Navigation : [README.md](README.md) (présentation du projet) · [README_DOCKER.md](README_DOCKER.md) (conteneurisation) · **README_AWS.md** (ce guide)

> **Convention** : les commandes marquées ✅ ont été **exécutées lors du déploiement réel**. Les commandes marquées 📘 sont des **instructions complémentaires** de référence (procédure officielle, procédure recommandée), utiles pour reproduire ou maintenir le déploiement. Aucun secret réel (mot de passe, clé, token, cookie) n'apparaît dans ce document.

---

## Sommaire

1. [Présentation de l'infrastructure](#1-présentation-de-linfrastructure)
2. [Prérequis](#2-prérequis)
3. [Création de l'instance EC2](#3-création-de-linstance-ec2)
4. [Stockage EBS](#4-stockage-ebs)
5. [Security Group](#5-security-group)
6. [Connexion SSH](#6-connexion-ssh)
7. [Installation de Docker et Git](#7-installation-de-docker-et-git)
8. [Clonage du projet](#8-clonage-du-projet)
9. [Configuration des secrets](#9-configuration-des-secrets)
10. [Déploiement Docker](#10-déploiement-docker)
11. [Architecture réseau](#11-architecture-réseau)
12. [Persistance des données](#12-persistance-des-données)
13. [Installation de Certbot](#13-installation-de-certbot)
14. [Obtention du certificat TLS](#14-obtention-du-certificat-tls)
15. [Configuration Nginx HTTPS](#15-configuration-nginx-https)
16. [Sécurisation des cookies](#16-sécurisation-des-cookies)
17. [Redirection HTTP vers HTTPS](#17-redirection-http-vers-https)
18. [Script de renouvellement TLS](#18-script-de-renouvellement-tls)
19. [Renouvellement automatique](#19-renouvellement-automatique)
20. [Séparation des configurations locale et AWS](#20-séparation-des-configurations-locale-et-aws)
21. [Commandes d'administration](#21-commandes-dadministration)
22. [Workflow Git et GitHub](#22-workflow-git-et-github)
23. [Tests de validation](#23-tests-de-validation)
24. [Problèmes rencontrés et solutions](#24-problèmes-rencontrés-et-solutions)
25. [Gestion des coûts](#25-gestion-des-coûts)
26. [Sécurité](#26-sécurité)
27. [Limites et améliorations futures](#27-limites-et-améliorations-futures)
28. [Procédure de mise à jour](#28-procédure-de-mise-à-jour)
29. [Arrêt sans perte de données](#29-arrêt-sans-perte-de-données)

---

## 1. Présentation de l'infrastructure

Le déploiement suit un modèle **IaaS (Infrastructure as a Service)**. AWS fournit la machine virtuelle, le stockage et le réseau. Le système d'exploitation, Docker, les conteneurs, Nginx, MySQL et les certificats sont installés et administrés manuellement.

Ce choix d'EC2 donne un contrôle direct sur :

- le système d'exploitation ;
- les services installés et les conteneurs ;
- le réseau et le filtrage des ports ;
- la configuration TLS.

La base MySQL tourne dans un **conteneur Docker sur la même instance**. Aucun service Amazon RDS n'est utilisé.

```mermaid
flowchart TB
    U["Utilisateur / Navigateur"] -->|"HTTPS 443"| SG
    ADM["PC administrateur<br/>Windows · PowerShell · VS Code"] -->|"SSH 22 · clé careertrack-key.pem · IP /32"| SG
    ADM -->|"HTTP 8080 · IP /32"| SG
    LE["Let's Encrypt<br/>serveur ACME"] -->|"validation HTTP-01 · port 80"| SG
    GH["GitHub<br/>AouannarDoua/CareerTrack"] -->|"git clone / git pull"| HOST

    subgraph AWS["AWS — Europe (Paris) eu-west-3 · zone eu-west-3a · VPC par défaut"]
      SG["Security Group launch-wizard-1<br/>22 (IP /32) · 8080 (IP /32) · 80 · 443"]
      subgraph HOST["EC2 CareerTrack-Server · t3.small · Ubuntu Server 24.04 LTS · 13.38.91.160"]
        CB["Certbot 5.11.0 (snap)<br/>snap.certbot.renew.timer"]
        HOOK["/etc/letsencrypt/renewal-hooks/deploy/<br/>reload-nginx.sh"]
        CERT[("/etc/letsencrypt/live/13.38.91.160/<br/>fullchain.pem · privkey.pem")]
        subgraph DOCKER["Docker Engine 29.10.1 · Compose v5.8.1 · docker-compose.aws.yml"]
          subgraph FRONT["réseau careertrack_frontend"]
            N["careertrack-nginx (nginx:1.27-alpine)<br/>8080→80 : redirection 301<br/>443→443 : TLS + reverse proxy + /static/"]
          end
          subgraph BACK["réseau careertrack_backend (internal: true)"]
            A["careertrack-app<br/>Gunicorn / Flask :8000"]
            D[("careertrack-db<br/>MySQL 8.4 :3306")]
          end
          V[("volume careertrack_mysql_data")]
        end
        EBS[("Amazon EBS gp3 · 20 GiB · chiffré aws/ebs")]
      end
    end

    SG -->|"443 et 8080"| N
    SG -->|"80 (Certbot --standalone)"| CB
    CB -->|"émission / renouvellement"| CERT
    CERT -.->|"montage :ro"| N
    CB -->|"deploy hook"| HOOK
    HOOK -.->|"docker exec nginx -s reload"| N
    N -->|"proxy_pass http://app:8000"| A
    A -->|"mysql+pymysql · db:3306"| D
    D --- V
    V --- EBS
```

---

## 2. Prérequis

| Élément | Détail |
|---|---|
| Compte AWS | Compte personnel, Free Plan avec 100 USD de crédits initiaux |
| Poste administrateur | Windows, PowerShell, VS Code, client OpenSSH (intégré à Windows) |
| Code source | Dépôt GitHub https://github.com/AouannarDoua/CareerTrack (branche `main`) |
| Compte GitHub | Fine-grained Personal Access Token (Contents : Read and write) pour pousser depuis le serveur |
| Connaissances | Bases de Linux, de Docker Compose et de Git |

---

## 3. Création de l'instance EC2

L'instance a été créée depuis la console **EC2 → Launch instance**. ✅

| Paramètre | Configuration |
|---|---|
| Nom | `CareerTrack-Server` |
| Région / zone de disponibilité | Europe (Paris) `eu-west-3` / `eu-west-3a` |
| AMI | Ubuntu Server 24.04 LTS, x86_64 |
| Type d'instance | `t3.small` (2 vCPU, 2 GiB de RAM) |
| Paire de clés | `careertrack-key` (RSA, format `.pem`) |
| Réseau | VPC et sous-réseau par défaut, attribution automatique d'une IPv4 publique |
| Security Group | `launch-wizard-1` (voir § 5) |
| IPv4 publique / privée | `13.38.91.160` / `172.31.11.26` |
| Utilisateur Linux | `ubuntu` |

Résultat : l'instance est **en cours d'exécution** et les **vérifications d'état sont à 3/3**.

> Le type t3.small était indiqué comme éligible à l'offre gratuite du compte. Les ressources AWS peuvent malgré tout consommer des crédits et générer des coûts (voir § 25). L'infrastructure ne doit pas être considérée comme gratuite.

---

## 4. Stockage EBS

| Paramètre | Valeur |
|---|---|
| Type de volume | Amazon EBS `gp3` |
| Capacité | 20 GiB |
| IOPS / débit | 3000 / 125 MiB/s |
| Chiffrement | Activé, clé gérée par AWS `aws/ebs` |
| Suppression à la terminaison | **Activée** : le volume est supprimé si l'instance est terminée |

Le volume Docker `careertrack_mysql_data`, qui contient la base MySQL, est stocké sur ce disque EBS. **Terminer l'instance détruit donc les données** (voir § 29).

---

## 5. Security Group

Règles entrantes de `launch-wizard-1` :

| Protocole | Port | Source | Utilisation |
|---|---|---|---|
| SSH | 22 | Adresse IP personnelle `/32` | Administration distante |
| HTTP | 80 | `0.0.0.0/0` | Validation ACME de Certbot (`--standalone`) |
| HTTPS | 443 | `0.0.0.0/0` | Accès public sécurisé à l'application |
| Custom TCP | 8080 | Adresse IP personnelle `/32` | Tests HTTP et redirection vers HTTPS |

**Ports non exposés** : 3306 (MySQL), 33060 (MySQL X Protocol) et 8000 (Gunicorn). Ces services ne sont joignables que sur les réseaux internes Docker.

> **Rôle du port 80** : il est réservé à Certbot pour les validations HTTP-01. Aucun conteneur ne l'utilise sur l'hôte, et il **ne redirige pas** les visiteurs vers HTTPS. La redirection configurée concerne le port **8080**.

> Si l'adresse IP publique de votre connexion Internet change, les règles 22 et 8080 doivent être mises à jour (voir § 24.1).

---

## 6. Connexion SSH

Depuis Windows PowerShell, dans VS Code : ✅

```powershell
ssh -i "$HOME\Downloads\careertrack-key.pem" ubuntu@13.38.91.160
```

La clé privée `careertrack-key.pem` reste sur le poste de l'administrateur. Elle n'est **jamais** envoyée sur GitHub (`*.pem` est dans `.gitignore`).

📘 Si OpenSSH refuse une clé « trop ouverte » sous Windows, limitez ses droits à l'utilisateur courant :

```powershell
icacls "$HOME\Downloads\careertrack-key.pem" /inheritance:r /grant:r "$($env:USERNAME):R"
```

---

## 7. Installation de Docker et Git

### 7.1 Installation depuis le dépôt APT officiel de Docker

📘 Procédure officielle Docker pour Ubuntu 24.04 LTS, utilisée comme référence :

```bash
sudo apt-get update
sudo apt-get install -y ca-certificates curl
sudo install -m 0755 -d /etc/apt/keyrings
sudo curl -fsSL https://download.docker.com/linux/ubuntu/gpg -o /etc/apt/keyrings/docker.asc
sudo chmod a+r /etc/apt/keyrings/docker.asc
echo "deb [arch=$(dpkg --print-architecture) signed-by=/etc/apt/keyrings/docker.asc] \
https://download.docker.com/linux/ubuntu $(. /etc/os-release && echo "${UBUNTU_CODENAME:-$VERSION_CODENAME}") stable" \
  | sudo tee /etc/apt/sources.list.d/docker.list > /dev/null
sudo apt-get update
```

✅ Composants installés et service activé :

```bash
sudo apt-get install -y docker-ce docker-ce-cli containerd.io docker-buildx-plugin docker-compose-plugin
sudo systemctl enable --now docker
```

### 7.2 Vérifications ✅

```bash
docker --version
docker compose version
git --version
sudo docker run hello-world
```

| Outil | Version observée |
|---|---|
| Docker Engine | 29.10.1 |
| Docker Compose | v5.8.1 |
| Git | 2.43.0 |

Le conteneur `hello-world` s'est exécuté avec succès.

> Les commandes Docker de ce guide sont précédées de `sudo`, car l'utilisateur `ubuntu` n'a pas été ajouté au groupe `docker`.

---

## 8. Clonage du projet

✅

```bash
git clone https://github.com/AouannarDoua/CareerTrack.git
cd CareerTrack
git branch -a
git checkout feature/docker
```

Le premier déploiement utilisait la branche `feature/docker`. Depuis la fusion de la Pull Request #2, **le serveur suit la branche `main`** :

```bash
git fetch origin
git checkout main
git pull --ff-only origin main
```

---

## 9. Configuration des secrets

### 9.1 Création du fichier privé ✅

```bash
cp .env.docker.example .env.docker
chmod 600 .env.docker
```

### 9.2 Génération aléatoire des secrets avec OpenSSL ✅

```bash
sed -i \
  -e "s/replace_with_secure_random_key/$(openssl rand -hex 32)/" \
  -e "s/replace_with_app_password/$(openssl rand -hex 24)/" \
  -e "s/replace_with_root_password/$(openssl rand -hex 24)/" \
  -e "s/SEED_DEMO_DATA=true/SEED_DEMO_DATA=false/" \
  .env.docker
```

Structure du fichier en production (valeurs masquées) :

```dotenv
SECRET_KEY=<64 caractères hexadécimaux générés>
SESSION_COOKIE_SECURE=true          # false au premier déploiement, true après HTTPS (§ 16)
SEED_DEMO_DATA=false                # pas de données de démonstration en production

MYSQL_DATABASE=careertrack
MYSQL_USER=careertrack_user
MYSQL_PASSWORD=<48 caractères hexadécimaux générés>
MYSQL_ROOT_PASSWORD=<48 caractères hexadécimaux générés>
MYSQL_TEST_DATABASE=careertrack_test

GUNICORN_WORKERS=1
GUNICORN_THREADS=8
GUNICORN_TIMEOUT=60
```

### 9.3 Vérifications ✅

```bash
chmod 600 .env.docker
git check-ignore .env.docker
grep -c '^[A-Z_][A-Z_0-9]*=.*replace_with_' .env.docker
```

Le `grep` renvoie **0** : aucune valeur de remplacement ne subsiste.

> Ne jamais afficher le contenu de `.env.docker` dans un terminal partagé, une capture d'écran ou un rapport.

---

## 10. Déploiement Docker

### 10.1 Premier déploiement (configuration HTTP, `docker-compose.yml`) ✅

```bash
sudo docker compose --env-file .env.docker config --quiet
sudo docker compose --env-file .env.docker up -d --build
sudo docker compose --env-file .env.docker ps
curl -I http://localhost:8080
```

| Vérification | Résultat |
|---|---|
| `careertrack-app` | healthy |
| `careertrack-db` | healthy |
| `careertrack-nginx` | healthy |
| `curl -I http://localhost:8080` | `HTTP/1.1 200 OK` |
| Navigateur `http://13.38.91.160:8080` | Application accessible ; entreprises et candidatures créées avec succès |

Au démarrage, `docker/entrypoint.sh` attend MySQL puis applique `flask db upgrade`. Comme `SEED_DEMO_DATA=false`, aucune donnée de démonstration n'est insérée.

> Les fichiers Compose déclarent `env_file: .env.docker` pour chaque service. L'option `--env-file .env.docker` sert en plus à l'interpolation des variables `${…}` du fichier Compose (par exemple `HTTP_PORT`). Elle est conservée dans toutes les commandes du serveur.

### 10.2 Déploiement final (configuration HTTPS, `docker-compose.aws.yml`)

Depuis la mise en place de HTTPS, **toutes les commandes utilisent `-f docker-compose.aws.yml`** (§ 20 et § 21) :

```bash
sudo docker compose --env-file .env.docker -f docker-compose.aws.yml up -d --build
```

---

## 11. Architecture réseau

| Réseau Docker | Type | Membres | Rôle |
|---|---|---|---|
| `careertrack_frontend` | bridge | `careertrack-nginx` | Côté public : c'est le seul réseau par lequel passent les ports publiés |
| `careertrack_backend` | bridge `internal: true` | `careertrack-nginx`, `careertrack-app`, `careertrack-db` | Côté privé : aucune route vers l'extérieur |

| Flux | Chemin |
|---|---|
| Visiteur | Internet → 443 (Security Group) → Nginx (TLS) → `http://app:8000` → MySQL `db:3306` |
| Administrateur | IP `/32` → 8080 → Nginx → `301` vers `https://13.38.91.160` |
| Let's Encrypt | Internet → 80 → Certbot `--standalone` sur l'hôte, uniquement pendant l'émission ou le renouvellement |
| Sondes internes | `/healthz` (application, bloqué par Nginx depuis l'extérieur) et `/nginx-health` (proxy) |

Nginx résout le nom `app` à chaque requête via le DNS interne de Docker (`resolver 127.0.0.11`). Un conteneur applicatif recréé est donc retrouvé sans redémarrer Nginx.

---

## 12. Persistance des données

### 12.1 Test réalisé ✅

Après création d'entreprises et de candidatures dans l'application :

```bash
sudo docker compose --env-file .env.docker down      # conteneurs et réseaux supprimés, volume conservé
sudo docker compose --env-file .env.docker up -d
sudo docker compose --env-file .env.docker ps
```

Résultat : les trois conteneurs ont été recréés. Après reconnexion, **les entreprises et les candidatures étaient toujours présentes**.

| Élément | Détail |
|---|---|
| Volume | `careertrack_mysql_data` (monté sur `/var/lib/mysql`) |
| Emplacement physique | Disque EBS de l'instance |
| À ne pas utiliser | `docker compose down -v`, qui supprime le volume et donc toutes les données |

> Ce test valide la persistance entre deux recréations de conteneurs. Il ne constitue **pas une sauvegarde** : si l'instance ou le volume EBS est supprimé, les données sont perdues.

### 12.2 Sauvegarde manuelle (recommandée, non réalisée) 📘

```bash
sudo docker compose --env-file .env.docker -f docker-compose.aws.yml exec -T db \
  sh -c 'exec mysqldump --no-tablespaces -u"$MYSQL_USER" -p"$MYSQL_PASSWORD" "$MYSQL_DATABASE"' \
  > careertrack_$(date +%Y%m%d_%H%M).sql
```

Copiez ensuite le fichier hors de l'instance, par exemple avec `scp` vers le PC administrateur, ou vers un bucket S3. Ce fichier contient des données personnelles : ne le versionnez jamais.

---

## 13. Installation de Certbot

✅

```bash
sudo snap install --classic certbot
/snap/bin/certbot --version            # certbot 5.11.0
sudo ss -ltnp '( sport = :80 or sport = :443 )'
```

Les ports 80 et 443 étaient libres avant la configuration HTTPS. Certbot fonctionne en mode `--standalone` : il démarre temporairement son propre serveur sur le port 80 de l'hôte.

---

## 14. Obtention du certificat TLS

Aucun nom de domaine n'a été acheté. Le certificat Let's Encrypt est délivré **directement pour l'adresse IPv4 publique** `13.38.91.160`, avec le profil `shortlived` qui permet les certificats pour une adresse IP.

### 14.1 Test sur l'environnement staging ✅

```bash
sudo /snap/bin/certbot certonly \
  --standalone \
  --staging \
  --preferred-profile shortlived \
  --ip-address 13.38.91.160
```

La validation de test a réussi.

### 14.2 Certificat de production ✅

```bash
sudo /snap/bin/certbot certonly \
  --standalone \
  --preferred-profile shortlived \
  --ip-address 13.38.91.160 \
  --force-renewal

sudo /snap/bin/certbot certificates
```

| Information | Valeur observée |
|---|---|
| Identifiant | `13.38.91.160` |
| Autorité de certification | Let's Encrypt |
| Type de clé | ECDSA |
| Profil | `shortlived` |
| Durée de validité | Environ 6 jours |
| Expiration du certificat initial | 16 décembre 2026, 11:41:40 UTC |
| Chaîne de certificats | `/etc/letsencrypt/live/13.38.91.160/fullchain.pem` |
| Clé privée | `/etc/letsencrypt/live/13.38.91.160/privkey.pem` |

La clé privée TLS reste sur l'instance. Elle n'est jamais versionnée (`*.key`, `*.pem` sont dans `.gitignore`).

---

## 15. Configuration Nginx HTTPS

Fichier : [`nginx/aws.conf`](nginx/aws.conf), monté dans le conteneur sur `/etc/nginx/conf.d/default.conf`. Il contient **deux blocs `server`** :

- un bloc HTTP sur le port 80 du conteneur, publié sur le port 8080 de l'hôte ;
- un bloc HTTPS sur le port 443.

### 15.1 Bloc HTTPS : directives réellement présentes

| Catégorie | Directives |
|---|---|
| Écoute et identité | `listen 443 ssl;` · `server_name 13.38.91.160;` · `server_tokens off;` · `charset utf-8;` |
| Certificats | `ssl_certificate /etc/letsencrypt/live/13.38.91.160/fullchain.pem;` · `ssl_certificate_key …/privkey.pem;` |
| TLS | `ssl_protocols TLSv1.2 TLSv1.3;` · `ssl_session_cache shared:SSL:10m;` · `ssl_session_timeout 10m;` |
| Résolution dynamique | `resolver 127.0.0.11 valid=10s ipv6=off;` · `set $careertrack_app http://app:8000;` |
| Limites et délais | `client_max_body_size 10m;` · `client_body_timeout 30s;` · `client_header_timeout 30s;` · `send_timeout 60s;` |
| Compression | `gzip on;` niveau 5, minimum 1024 octets, `gzip_proxied any`, `gzip_vary on`, types texte, CSS, JS, JSON, SVG et CSV |
| En-têtes (Nginx) | `X-Content-Type-Options: nosniff` · `Referrer-Policy: strict-origin-when-cross-origin` |
| Fichiers statiques | `location /static/` → `alias /usr/share/nginx/careertrack/static/`, `expires 7d`, `try_files $uri =404` |
| Sondes | `location = /nginx-health` → `200 ok` ; `location = /healthz` → `deny all` (sonde applicative non exposée) |
| Reverse proxy | `proxy_pass $careertrack_app;` HTTP/1.1, en-têtes `Host`, `X-Real-IP`, `X-Forwarded-For`, `X-Forwarded-Proto`, `X-Forwarded-Host` ; délais 10 s (connexion) et 60 s (envoi/lecture) ; `proxy_buffering on` pour les exports CSV/Excel ; `proxy_redirect off` |

> Les en-têtes `Content-Security-Policy` et `X-Frame-Options: DENY` ne sont **pas** ajoutés par Nginx. Ils sont émis par l'application Flask sur chaque réponse (`app/__init__.py`), et Nginx les transmet tels quels. Flask émet aussi `X-Content-Type-Options` et `Referrer-Policy`.

### 15.2 Montage des certificats et ports (`docker-compose.aws.yml`)

```yaml
  nginx:
    ports:
      - "${HTTP_PORT:-8080}:80"
      - "443:443"
    volumes:
      - ./nginx/aws.conf:/etc/nginx/conf.d/default.conf:ro
      - ./app/static:/usr/share/nginx/careertrack/static:ro
      - /etc/letsencrypt:/etc/letsencrypt:ro
```

Le dossier `/etc/letsencrypt` entier est monté en lecture seule. C'est nécessaire, car `live/` contient des liens symboliques vers `archive/`.

### 15.3 Validation ✅

```bash
sudo docker compose --env-file .env.docker -f docker-compose.aws.yml run --rm --no-deps nginx nginx -t
curl -I https://13.38.91.160
```

Résultats :

- `nginx -t` : `syntax is ok` et `test is successful` ;
- `curl` : `HTTP/1.1 200 OK`, sans l'option `-k`, donc avec une vérification complète du certificat ;
- le certificat est également accepté par le navigateur.

---

## 16. Sécurisation des cookies

Après l'activation de HTTPS, dans `.env.docker` : ✅

```dotenv
SESSION_COOKIE_SECURE=true
```

Puis recréation du seul conteneur applicatif :

```bash
sudo docker compose --env-file .env.docker up -d --no-deps --force-recreate app
```

📘 Exemple de vérification :

```bash
curl -s -D - -o /dev/null https://13.38.91.160/auth/login | grep -i '^set-cookie'
```

Résultat observé (valeur masquée) :

```text
Set-Cookie: session=[MASKED]; Secure; HttpOnly; Path=/; SameSite=Lax
```

| Attribut | Effet |
|---|---|
| `Secure` | Le cookie n'est envoyé que sur HTTPS |
| `HttpOnly` | Le cookie est inaccessible au JavaScript |
| `SameSite=Lax` | Limite l'envoi du cookie lors de requêtes provenant d'autres sites |

Dans `config.py`, `SESSION_COOKIE_SECURE=true` active aussi `REMEMBER_COOKIE_SECURE`, ce qui protège le cookie « Se souvenir de moi ».

---

## 17. Redirection HTTP vers HTTPS

Bloc HTTP de `nginx/aws.conf` (port 80 du conteneur, publié sur le port **8080** de l'hôte) :

```nginx
server {
    listen 80 default_server;
    server_name _;

    location = /nginx-health {
        access_log off;
        default_type text/plain;
        return 200 "ok\n";
    }

    location / {
        return 301 https://13.38.91.160$request_uri;
    }
}
```

Tests ✅ :

```bash
curl -I http://localhost:8080
# HTTP/1.1 301 Moved Permanently
# Location: https://13.38.91.160/

curl -s -o /dev/null -w '%{http_code}\n' https://13.38.91.160
# 200
```

- `/nginx-health` répond `200` sans redirection, car le healthcheck Docker l'appelle en HTTP à l'intérieur du conteneur.
- Le port 80 de l'**hôte** reste libre pour Certbot.
- Le port 8080 n'est ouvert qu'à l'adresse IP de l'administrateur : un visiteur ordinaire accède directement à `https://13.38.91.160`.

---

## 18. Script de renouvellement TLS

Quand Certbot renouvelle le certificat, Nginx doit être rechargé pour charger les nouveaux fichiers.

Installation réalisée ✅ :

```bash
sudo mkdir -p /etc/letsencrypt/renewal-hooks/deploy
sudo nano /etc/letsencrypt/renewal-hooks/deploy/reload-nginx.sh
sudo chmod +x /etc/letsencrypt/renewal-hooks/deploy/reload-nginx.sh
```

Contenu (identique à la copie versionnée [`scripts/reload-nginx.sh`](scripts/reload-nginx.sh)) :

```sh
#!/bin/sh
/usr/bin/docker exec careertrack-nginx nginx -s reload
```

📘 Équivalent reproductible à partir du dépôt :

```bash
sudo install -m 0755 -D scripts/reload-nginx.sh /etc/letsencrypt/renewal-hooks/deploy/reload-nginx.sh
```

Les scripts du dossier `renewal-hooks/deploy/` ne s'exécutent qu'après un renouvellement **réussi**.

---

## 19. Renouvellement automatique

Le certificat IP ne dure qu'environ **6 jours** : le renouvellement automatique est donc indispensable. Certbot (snap) installe un timer systemd. ✅

```bash
systemctl list-timers --all | grep certbot      # snap.certbot.renew.timer
sudo /snap/bin/certbot renew --dry-run --run-deploy-hooks
```

Résultat : `Congratulations, all simulated renewals succeeded`, et le rechargement de Nginx a été déclenché par le hook.

> **État réel** : le renouvellement automatique est configuré et a été **validé en simulation**. **Le premier renouvellement réel n'a pas encore été observé.**

📘 Vérification à faire après la date d'expiration initiale (16/12/2026) :

```bash
sudo /snap/bin/certbot certificates                       # nouvelle date d'expiration ?
sudo journalctl -u snap.certbot.renew.service --since "-7 days"
echo | openssl s_client -connect 13.38.91.160:443 -servername 13.38.91.160 2>/dev/null \
  | openssl x509 -noout -dates                             # date réellement servie par Nginx
```

---

## 20. Séparation des configurations locale et AWS

Pour que l'application reste utilisable en local sans certificat, les configurations ont été séparées.

| Environnement | Compose | Nginx | Ports publiés |
|---|---|---|---|
| Local (développement HTTP) | `docker-compose.yml` | `nginx/default.conf` | `${HTTP_PORT:-8080}:80` |
| AWS (production HTTPS) | `docker-compose.aws.yml` | `nginx/aws.conf` | `${HTTP_PORT:-8080}:80` et `443:443` |

Différences entre les deux fichiers Compose : seulement le service `nginx` (port 443, fichier `aws.conf`, montage `/etc/letsencrypt:ro`).

Étapes réalisées sur la branche `feature/aws-https` ✅ :

```bash
git checkout -b feature/aws-https
cp nginx/default.conf nginx/aws.conf
cp docker-compose.yml docker-compose.aws.yml
sed -i 's|./nginx/default.conf:|./nginx/aws.conf:|' docker-compose.aws.yml
# + ajout de "443:443" et du montage /etc/letsencrypt dans docker-compose.aws.yml
# + blocs HTTP (redirection) et HTTPS dans nginx/aws.conf

sudo docker compose --env-file .env.docker -f docker-compose.aws.yml config --quiet
sudo docker compose --env-file .env.docker -f docker-compose.aws.yml run --rm --no-deps nginx nginx -t
sudo docker compose --env-file .env.docker -f docker-compose.aws.yml up -d --no-deps --force-recreate nginx
git restore docker-compose.yml nginx/default.conf
```

Le test HTTPS a retourné `200` après l'activation.

> `docker-compose.aws.yml` est un **fichier Compose complet et indépendant**, pas un fichier d'override. Il s'utilise seul (`-f docker-compose.aws.yml`), jamais combiné avec `docker-compose.yml`. Toute modification commune aux deux (service `app` ou `db`, healthchecks…) doit être reportée dans les deux fichiers.

---

## 21. Commandes d'administration

Toutes les commandes s'exécutent depuis `~/CareerTrack` sur l'instance. Pour les raccourcir, 📘 vous pouvez définir un alias pour la session :

```bash
alias dcaws='sudo docker compose --env-file .env.docker -f docker-compose.aws.yml'
```

| Action | Commande complète |
|---|---|
| Démarrer ou mettre à jour | `sudo docker compose --env-file .env.docker -f docker-compose.aws.yml up -d --build` |
| État des services | `sudo docker compose --env-file .env.docker -f docker-compose.aws.yml ps` |
| Logs de tous les services | `sudo docker compose --env-file .env.docker -f docker-compose.aws.yml logs -f` |
| Logs Flask / MySQL / Nginx | `… logs -f app` · `… logs -f db` · `… logs -f nginx` |
| Arrêter sans perdre les données | `sudo docker compose --env-file .env.docker -f docker-compose.aws.yml down` |
| Recréer seulement l'application | `… up -d --no-deps --force-recreate app` |
| Tester la configuration Nginx | `… run --rm --no-deps nginx nginx -t` |
| Recharger Nginx | `sudo docker exec careertrack-nginx nginx -s reload` |
| Révision de la base | `… exec app flask db current` |
| Tester HTTPS | `curl -s -o /dev/null -w '%{http_code}\n' https://13.38.91.160` |
| Certificats | `sudo /snap/bin/certbot certificates` |
| Simuler un renouvellement | `sudo /snap/bin/certbot renew --dry-run --run-deploy-hooks` |
| Timer Certbot | `systemctl list-timers --all \| grep certbot` |
| Espace disque | `df -h /` · `sudo docker system df` |

---

## 22. Workflow Git et GitHub

```mermaid
flowchart TB
    L["Développement local<br/>PC Windows"] -->|"feature/docker · PR #1"| G["GitHub<br/>AouannarDoua/CareerTrack"]
    G -->|"git clone"| E["AWS EC2<br/>déploiement Docker"]
    E --> H["Configuration HTTPS<br/>Certbot · nginx/aws.conf"]
    H --> B["Branche feature/aws-https<br/>commit a674f8f"]
    B -->|"git push (fine-grained PAT)"| P["Pull Request #2"]
    P -->|"merge 610be4b"| M["main"]
    M -->|"git pull --ff-only"| E2["AWS EC2 synchronisé"]
    M -->|"git pull --ff-only"| L2["PC local synchronisé"]
```

| Branche | Contenu | Intégration |
|---|---|---|
| `main` | Application, Docker et configuration AWS | Branche de référence |
| `feature/docker` | Conteneurisation (commit `85fdcef`) | PR #1 → `30ac7d7` |
| `feature/aws-https` | HTTPS AWS (commit `a674f8f`) | PR #2 → `610be4b` |

### 22.1 Commit et push de la configuration AWS ✅

```bash
git add .gitignore docker-compose.aws.yml nginx/aws.conf scripts/reload-nginx.sh
git commit -m "feat(aws): secure EC2 deployment with HTTPS and automatic TLS renewal"
# 4 files changed, 231 insertions(+)
git push -u origin feature/aws-https
```

Règles ajoutées à `.gitignore` :

```gitignore
# Secrets and backup files
.env.docker
.env.docker.bak
*.bak
*.pem
*.key
```

Vérification : `git check-ignore .env.docker .env.docker.bak` renvoie les deux fichiers, ils sont donc bien ignorés.

### 22.2 Synchronisation finale ✅

```bash
# Serveur AWS
git fetch origin
git checkout main
git pull --ff-only origin main
```

```powershell
# PC local (Windows)
git fetch origin
git pull --ff-only origin main
```

| Environnement | Branche | Commit |
|---|---|---|
| AWS EC2 | `main` | `610be4b` |
| GitHub | `main` | `610be4b` |
| PC local | `main` | `610be4b` |

Les trois copies ont une arborescence de travail propre (`working tree clean`).

---

## 23. Tests de validation

| Test | Résultat |
|---|---|
| Création de l'instance EC2 | Réussi |
| Vérifications d'état AWS | 3/3 |
| Connexion SSH | Réussi |
| Installation Docker / test `hello-world` | Réussi |
| Clonage GitHub | Réussi |
| Validation `docker compose config` | Réussi |
| Construction des images / démarrage des conteneurs | Réussi |
| Healthcheck Flask/Gunicorn | Healthy |
| Healthcheck MySQL | Healthy |
| Healthcheck Nginx | Healthy |
| Premier accès HTTP (`curl -I http://localhost:8080`) | 200 OK |
| Accès depuis le navigateur | Réussi |
| Création d'entreprises / de candidatures | Réussi |
| Persistance après recréation des conteneurs | Réussi |
| Certificat TLS staging / production | Réussi |
| Validation de la syntaxe Nginx (`nginx -t`) | Réussi |
| Accès HTTPS | 200 OK |
| Validation TLS sans désactiver la vérification (sans `-k`) | Réussi |
| Cookies `Secure` / `HttpOnly` / `SameSite=Lax` | Activés |
| Redirection HTTP 8080 vers HTTPS | 301 |
| Renouvellement TLS simulé | Réussi |
| **Premier renouvellement TLS réel** | **À vérifier** |
| Séparation des configurations locale et AWS | Réussi |
| Protection des fichiers sensibles | Vérifiée |
| Push GitHub / Pull Request #2 | Réussi / fusionnée |
| Synchronisation AWS / GitHub / PC | Réussi |

> La suite Pytest (86 tests) a été exécutée avec succès en local (voir [README.md § 13](README.md#13-tests-disponibles)). Elle **n'a pas été exécutée sur l'instance AWS**. 📘 Pour le faire : `sudo docker compose --env-file .env.docker -f docker-compose.aws.yml --profile test run --rm --build tests`. Les tests utilisent la base séparée `careertrack_test`.

---

## 24. Problèmes rencontrés et solutions

### 24.1 Perte d'accès après un changement d'adresse IP personnelle

| Élément | Détail |
|---|---|
| Symptômes | `ERR_CONNECTION_TIMED_OUT` dans le navigateur ; `client_loop: send disconnect: Connection reset` en SSH |
| Diagnostic | Instance en cours d'exécution, vérifications 3/3, IPv4 publique AWS inchangée. **C'est l'adresse IP publique de la connexion Internet personnelle qui avait changé**, et les règles 22 et 8080 autorisaient encore l'ancienne adresse |
| Solution | Mise à jour des règles entrantes SSH et TCP 8080 avec la nouvelle adresse IP en `/32`, nouvelle connexion SSH, nouveau test dans le navigateur |
| Résultat | Accès rétabli, données toujours présentes |
| Enseignement | Les Security Groups filtrent par adresse source. Une IP résidentielle peut changer : pensez à vérifier « Mon IP » dans la console avant de conclure à une panne |

### 24.2 Authentification GitHub refusée lors du push

| Étape | Message | Cause / solution |
|---|---|---|
| 1 | `Invalid username or token. Password authentication is not supported for Git operations.` | GitHub n'accepte plus les mots de passe pour Git en HTTPS : il faut un Personal Access Token |
| 2 | `Permission denied` / `HTTP 403` | Le token avait la permission **Contents en lecture seule** |
| Solution | — | **Fine-grained Personal Access Token** limité au dépôt CareerTrack, avec **Contents : Read and write**, utilisé avec le nom d'utilisateur GitHub. Le push a ensuite réussi |

La valeur du token n'est jamais écrite dans un fichier versionné ni dans la documentation.

### 24.3 Modification accidentelle avant synchronisation

Sur le PC local, la ligne `set -euo pipefail` de `docker/mysql-init/01-create-test-database.sh` avait été modifiée par erreur. Le fichier a été restauré avant la synchronisation :

```powershell
git restore docker/mysql-init/01-create-test-database.sh
git pull --ff-only origin main
```

### 24.4 Dépannage rapide

| Symptôme | Piste |
|---|---|
| `502 Bad Gateway` | `… ps` puis `… logs --tail 100 app` : l'application n'est pas prête ou s'est arrêtée |
| Avertissement de certificat dans le navigateur | Certificat expiré ou non rechargé : `certbot certificates`, puis `docker exec careertrack-nginx nginx -s reload` |
| `certbot renew` échoue | Port 80 fermé dans le Security Group, ou occupé sur l'hôte : `sudo ss -ltnp '( sport = :80 )'` |
| `nginx: [emerg] cannot load certificate` | Montage `/etc/letsencrypt` absent ou chemin `live/13.38.91.160` incorrect |
| Connexion impossible (timeout) | Règles du Security Group (§ 24.1), ou instance arrêtée |

---

## 25. Gestion des coûts

| Élément | Valeur |
|---|---|
| Plan | Free Plan avec 100 USD de crédits initiaux |
| Tarif affiché t3.small Linux (calcul EC2 seul) | 0,0236 USD par heure |
| Estimation sur 24 h | environ 0,57 USD |
| Estimation sur 30 jours en continu | environ 16,99 USD |

Ces estimations **n'incluent pas** le stockage EBS, l'adresse IPv4 publique, les transferts réseau ni les autres services facturables. **Ce n'est pas la facture réelle du projet.**

Bonnes pratiques :

- **Surveiller** régulièrement *Billing and Cost Management* (crédits restants, coûts par service) et configurer un budget avec alerte.
- **Arrêter (Stop)** l'instance quand elle n'est pas utilisée : le calcul EC2 n'est plus facturé, mais le volume EBS reste facturé.
- **Différence entre Stop et Terminate** :
  - **Stop** conserve l'instance et son volume EBS, donc les données. L'IPv4 publique est libérée et **une nouvelle adresse sera attribuée au redémarrage**.
  - **Terminate** supprime définitivement l'instance et, avec la configuration actuelle, **le volume EBS et toutes les données**.
- **Vérifier les ressources restantes** après un arrêt : volumes EBS, snapshots, adresses IP (dont une éventuelle Elastic IP non associée), Security Groups.
- **Préserver les données** avant toute terminaison : export `mysqldump` (§ 12.2) copié hors de l'instance, ou snapshot EBS.

---

## 26. Sécurité

| Couche | Mesures mises en place |
|---|---|
| Accès administrateur | Authentification SSH par paire de clés RSA ; port 22 limité à l'IP de l'administrateur `/32` ; clé `.pem` jamais versionnée |
| Réseau AWS | Security Group minimal : 443 public, 80 public (ACME), 8080 et 22 limités à l'administrateur ; MySQL (3306/33060) et Gunicorn (8000) non exposés |
| Chiffrement | TLS Let's Encrypt, protocoles TLS 1.2 et TLS 1.3 uniquement ; volume EBS chiffré (`aws/ebs`) |
| Proxy | Nginx en reverse proxy (`server_tokens off`, `/healthz` bloqué, en-têtes `nosniff` et `Referrer-Policy`) ; certificats montés en lecture seule |
| Conteneurs | Isolation Docker ; réseau `backend` interne ; utilisateur non-root dans l'image applicative ; Gunicorn comme serveur WSGI ; healthchecks des 3 services |
| Secrets | Générés avec `openssl rand` ; `.env.docker` en `600` ; ignorés par Git ; jamais intégrés à l'image Docker |
| Application | CSRF, hachage des mots de passe, isolation stricte des données par utilisateur (protection IDOR), limitation des tentatives de connexion (IP réelle via `ProxyFix`), en-têtes CSP / `X-Frame-Options` émis par Flask, cookies `Secure` + `HttpOnly` + `SameSite=Lax`, mode debug désactivé |
| Production | Données de démonstration désactivées (`SEED_DEMO_DATA=false`) |
| GitHub | Fine-grained PAT limité à un seul dépôt et aux permissions nécessaires |

> Ces mesures n'ont **pas** fait l'objet d'un audit de sécurité complet ni d'un test d'intrusion.

---

## 27. Limites et améliorations futures

### Limites actuelles

| Limite | Conséquence |
|---|---|
| Une seule instance EC2, sans Load Balancer ni Auto Scaling | Pas de haute disponibilité |
| MySQL sur la même instance, pas d'Amazon RDS | Base et application partagent les mêmes ressources et le même point de défaillance |
| Pas de nom de domaine ni d'Elastic IP | L'IPv4 publique peut changer après un Stop/Start |
| IP écrite en dur dans `nginx/aws.conf` (`server_name`, redirection, chemins des certificats) | Un changement d'IP impose un nouveau certificat et la modification de la configuration |
| Certificat IP de courte durée (environ 6 jours) | Dépendance forte au renouvellement automatique, dont le premier cas réel reste à observer |
| Pas de sauvegarde externe confirmée | Risque de perte en cas de suppression de l'instance ou du volume |
| Pas de supervision applicative avancée ni de CI/CD de déploiement confirmés | Déploiements et surveillance manuels |
| Pytest non exécuté sur l'instance | Validation AWS fondée sur les tests de déploiement |

### Perspectives (non réalisées)

- Associer une **Elastic IP**, puis un **nom de domaine** avec **Route 53**, et un certificat de domaine classique (90 jours).
- Paramétrer dynamiquement l'adresse ou le domaine dans la configuration Nginx (modèle `envsubst` de l'image Nginx).
- Migrer MySQL vers **Amazon RDS**, avec des **sauvegardes automatiques**.
- **Amazon CloudWatch** (logs, métriques, alarmes) et **AWS Secrets Manager**.
- Pipeline **CI/CD avec GitHub Actions** (tests, build, déploiement).
- **Application Load Balancer**, **Amazon ECS** ou **Kubernetes**.
- **Infrastructure as Code** avec **Terraform**.
- Tests de charge et tests de sécurité.

---

## 28. Procédure de mise à jour

```bash
ssh -i "<chemin>/careertrack-key.pem" ubuntu@13.38.91.160      # depuis le PC administrateur
cd ~/CareerTrack
git status                                   # aucune modification locale attendue
git pull --ff-only origin main
sudo docker compose --env-file .env.docker -f docker-compose.aws.yml up -d --build
sudo docker compose --env-file .env.docker -f docker-compose.aws.yml ps
sudo docker compose --env-file .env.docker -f docker-compose.aws.yml logs --tail 50 app
curl -s -o /dev/null -w '%{http_code}\n' https://13.38.91.160   # 200 attendu
```

Au redémarrage, `entrypoint.sh` applique automatiquement les nouvelles migrations. Si seul `nginx/aws.conf` a changé, validez d'abord la configuration, puis rechargez Nginx :

```bash
sudo docker compose --env-file .env.docker -f docker-compose.aws.yml run --rm --no-deps nginx nginx -t
sudo docker exec careertrack-nginx nginx -s reload
```

---

## 29. Arrêt sans perte de données

| Objectif | Commande ou action | Données |
|---|---|---|
| Arrêter les conteneurs | `sudo docker compose --env-file .env.docker -f docker-compose.aws.yml down` | ✅ conservées (volume intact) |
| Mettre en pause les conteneurs | `… stop` puis `… start` | ✅ conservées |
| Arrêter l'instance | Console EC2 → **Stop instance** | ✅ conservées sur l'EBS. ⚠️ Nouvelle IPv4 publique au redémarrage |
| **À éviter** | `docker compose down -v` | ❌ volume MySQL supprimé |
| **À éviter** | Console EC2 → **Terminate instance** | ❌ instance et volume EBS supprimés |

📘 Après un Stop/Start, si l'adresse IPv4 publique a changé :

1. Mettre à jour la commande SSH et vérifier les règles du Security Group.
2. Remplacer l'ancienne adresse dans `nginx/aws.conf` : `server_name`, `return 301` et chemins `live/<IP>/`.
3. Obtenir un nouveau certificat pour la nouvelle adresse (§ 14.2), le port 80 de l'hôte devant être libre.
4. Valider avec `nginx -t`, recréer Nginx, puis tester `https://<nouvelle-IP>`.
5. Versionner la modification de `nginx/aws.conf` (branche, puis Pull Request).

L'utilisation d'une **Elastic IP** éviterait cette procédure (voir § 27).

---

*Auteure : Doua Aouannar — ENIAD, cycle ingénieur en Intelligence Artificielle — Mini-projet 2, 2026-2027.*
