# Agent 4617

> Veille emploi automatisée : l'agent **collecte** des offres (Telegram, France Travail,
> import manuel), les **trie** (Data, IA, DevOps, Cybersécurité), les **analyse** avec une IA,
> leur donne un **score d'adéquation** avec ton profil, puis prépare le **CV**, la **lettre**
> et le **message** de candidature adaptés à chaque offre.

Projet personnel développé par **M'Ôskaik Studio**.

---

## Sommaire

1. [Ce que fait Agent 4617](#1-ce-que-fait-agent-4617)
2. [Comment ça marche](#2-comment-ça-marche)
3. [Architecture et technologies](#3-architecture-et-technologies)
4. [Structure du dépôt](#4-structure-du-dépôt)
5. [Les données](#5-les-données)
6. [Installation sur ton ordinateur (Windows)](#6-installation-sur-ton-ordinateur-windows)
7. [Configuration (`.env`)](#7-configuration-env)
8. [Lancer le projet](#8-lancer-le-projet)
9. [L'interface web](#9-linterface-web)
10. [L'API](#10-lapi)
11. [Le CV et la lettre](#11-le-cv-et-la-lettre)
12. [L'assistant IA](#12-lassistant-ia)
13. [Sécurité](#13-sécurité)
14. [Journaux et surveillance](#14-journaux-et-surveillance)
15. [Conservation et purge des offres](#15-conservation-et-purge-des-offres)
16. [Tests et qualité (CI)](#16-tests-et-qualité-ci)
17. [Déploiement](#17-déploiement)
18. [Dépannage rapide](#18-dépannage-rapide)
19. [Limites connues](#19-limites-connues)

---

## 1. Ce que fait Agent 4617

| Fonction | Description |
|---|---|
| **Collecte Telegram** | Lit les canaux d'offres que tu indiques et retient la position de lecture de chacun, pour ne jamais relire un message. |
| **Collecte France Travail** | Interroge l'API officielle avec une liste de mots-clés réglable. |
| **Import manuel** | Tu colles le texte d'une annonce ou une **capture d'écran** : l'IA extrait titre, entreprise, lieu, missions, contact… et l'offre rejoint la liste comme les autres. |
| **OCR** | Lit le texte des images (français + anglais) avec Tesseract. |
| **Tri par domaine** | Un filtre par mots-clés écarte tout ce qui n'est pas Tech/Data, DevOps ou Cybersécurité. |
| **Extraction par IA** | Un modèle (Groq) structure l'annonce : contrat, mode de travail, expérience, stack, missions, avantages, date limite, résumé… |
| **Score d'adéquation** | Note de 0 à 100 % calculée **sans IA** (règles lisibles et réglables), pour classer les offres. |
| **Doublons** | Une annonce déjà vue n'est jamais ajoutée deux fois. |
| **Site web** | Liste filtrable, recherche, fiche détaillée, offres enregistrées, import, assistant. |
| **CV + lettre + message** | PDF générés à la demande, avec le profil de CV le plus adapté à l'offre. |
| **Assistant IA** | Explique une offre, retrouve des offres, répond à tes questions. |
| **Journal d'audit** | « Qui a fait quoi » : une ligne JSON par événement, sans secret. |
| **Purge automatique** | Les offres de plus de 2 mois sont supprimées définitivement. |

---

## 2. Comment ça marche

```
 Telegram ─┐
 France Travail ─┤──►  TEXTE BRUT  ──►  OCR (si image)  ──►  Nettoyage
 Import manuel ─┘                                                  │
                                                                   ▼
                                                      Filtrage par mots-clés
                                              (tech / cybersécurité / devops / écarté)
                                                                   │ pertinent
                                                                   ▼
                              Extraction par règles : e-mail, téléphone, lien de candidature,
                              WhatsApp, date limite, durée, type de contrat, niveau d'expérience
                                                                   │
                                                                   ▼
                                           Extraction fine par IA (Groq) — facultative
                                                                   │
                                                                   ▼
                                      Score d'adéquation (0 à 1) avec TON profil
                                                                   │
                                                                   ▼
                                    Offre enregistrée dans Neon (Postgres)
                                                                   │
                                          API (FastAPI) ◄──────────┘
                                                │
                                         Site (Next.js)
```

### Le traitement commun (`backend/ingestion/pipeline.py`)

Toutes les sources passent par la même fonction `process_message`. Elle renvoie un statut :

| Statut | Signification |
|---|---|
| `pertinent` | L'annonce est dans tes domaines : une offre est créée. |
| `ecarte` | Hors domaines (ou trop courte pour être analysée). Aucune offre. |
| `doublon` | Déjà importée ou collectée. Rien n'est ajouté. |

### Le score d'adéquation (`backend/processing/scoring.py`)

Calculé par des règles, jamais par une IA : il est donc prévisible et se règle dans le code.

```
  base 20                         (l'offre est déjà jugée pertinente)
+ compétences en commun           jusqu'à +60   (d'après tes compétences)
+ niveau demandé                  de -30 à +10  (senior, années d'expérience, junior)
+ lieu                            +10           (Madagascar ou télétravail complet)
```

Il classe les offres : une offre à 30 % reste visible, simplement plus bas dans la liste.
Pour recalculer tous les scores après un changement de règles : `python -m backend.db.recalculer_scores`.

### Les sources

- **Telegram** (`collector_telegram.py`) : bibliothèque Telethon. Les canaux se règlent avec
  `TELEGRAM_CHANNELS`. Elle utilise une **session** d'un compte Telegram **dédié** : un fichier
  `.session` sur ton PC, ou un texte `TELEGRAM_SESSION_STRING` dans un secret GitHub (option 2 de
  `DEPLOIEMENT.txt`, section 10.B). La collecte n'est jamais interactive : une session expirée est
  signalée dans le journal, sans rien bloquer.
- **France Travail** (`collector_feeds.py`) : API officielle, jusqu'à 50 résultats par mot-clé,
  3 tentatives en cas d'échec. Mots-clés réglables avec `FRANCE_TRAVAIL_MOTS_CLES`.
- **Import manuel** (`collector_manual.py`) : texte et/ou image envoyés depuis le site.

---

## 3. Architecture et technologies

```
 ┌────────────┐   HTTPS    ┌───────────────┐   SQL    ┌──────────────┐
 │  Vercel    │ ─────────► │  Render       │ ───────► │  Neon        │
 │  (site)    │            │  (API Docker) │          │  (Postgres)  │
 └────────────┘            └───────────────┘          └──────▲───────┘
                                                             │
        GitHub Actions (collecte France Travail, CI) ────────┤
        Ton PC (collecte Telegram, planifiée) ───────────────┘
```

| Couche | Technologies |
|---|---|
| **API** | Python 3.12, FastAPI, SQLAlchemy 2, Pydantic, Uvicorn |
| **Base de données** | PostgreSQL (Neon) ; SQLite en mémoire pour les tests |
| **IA** | Groq (modèle réglable avec `GROQ_MODEL`, `openai/gpt-oss-120b` par défaut) |
| **OCR** | Tesseract (`fra` + `eng`) via pytesseract et Pillow |
| **PDF** | WeasyPrint (polices Carlito et DejaVu fournies) |
| **Telegram** | Telethon |
| **Site** | Next.js 16 (App Router), React 19, Tailwind CSS 4, SWR, GSAP, lucide-react |
| **Qualité** | pytest, flake8, bandit, pip-audit, gitleaks, ESLint |
| **Livraison** | Docker, GitHub Actions, Render, Vercel |

---

## 4. Structure du dépôt

```
agent_4617/
├── backend/
│   ├── api/
│   │   ├── main.py            routes de l'API, filtres, recherche, statistiques
│   │   ├── candidatures.py    préparation, téléchargement et envoi de candidatures
│   │   ├── assistant.py       assistant IA
│   │   ├── securite.py        mot de passe + blocage des essais en rafale
│   │   ├── audit.py           journal « qui a fait quoi »
│   │   └── schemas.py         format des réponses JSON
│   ├── db/
│   │   ├── models.py          les tables
│   │   ├── session.py         connexion (Neon ou SQLite)
│   │   ├── purge.py           suppression des offres de plus de 2 mois
│   │   ├── check_connection.py diagnostic de connexion à la base
│   │   ├── migrate_add_fields.py ajout de colonnes à une base existante
│   │   └── recalculer_scores.py recalcul de tous les scores
│   ├── ingestion/
│   │   ├── pipeline.py        LE traitement commun à toutes les sources
│   │   ├── collector_telegram.py
│   │   ├── collector_feeds.py (France Travail)
│   │   └── collector_manual.py
│   ├── processing/
│   │   ├── ocr.py  cleaning.py  filtering.py  candidature.py
│   │   ├── llm_extraction.py  scoring.py
│   └── documents/
│       ├── profil_candidat.py ton identité, tes compétences, tes projets
│       ├── profils.py         les 4 profils de CV et le catalogue de projets
│       ├── cv_builder.py  lettre_builder.py  message.py  generator.py
│       ├── envoi.py           construction du mail (.eml) et envoi SMTP
│       ├── postuler.py        même chose en ligne de commande
│       ├── assets/            photo du CV (texte base64)
│       └── fonts/             polices du CV
├── frontend/                  le site (voir section 9)
│   └── src/{app,components,lib}
├── tests/                     240 tests automatiques
├── main.py                    la collecte nocturne (Telegram + France Travail + purge)
├── Dockerfile                 image du serveur (Render)
├── .github/
│   ├── workflows/ci.yml       vérifications à chaque push
│   ├── workflows/collecte.yml collecte France Travail chaque nuit
│   └── dependabot.yml         mises à jour hebdomadaires des bibliothèques
├── .env.example               modèle de configuration
├── DEPLOIEMENT.txt            guide de mise en ligne pas à pas
├── GUIDE.txt                  historique : guide de l'étape 1 (import manuel)
└── requirements.txt
```

---

## 5. Les données

Quatre tables (`backend/db/models.py`) :

| Table | Rôle |
|---|---|
| `messages_bruts` | Le texte brut de chaque annonce reçue (+ texte lu par OCR), son statut et le nombre de tentatives. Sert aussi à repérer les doublons. |
| `job_offers` | L'offre structurée : titre, entreprise, lieu, catégorie, contrat, mode de travail, expérience, stack technique, missions, avantages, résumé, date limite, contact (e-mail, téléphone, WhatsApp), lien de candidature, score `match_score`, dates de publication et de collecte. |
| `telegram_channel_state` | Dernier message lu pour chaque canal Telegram. |
| `feed_items_seen` | Identifiants des annonces France Travail déjà vues. |

Les tables se créent toutes seules au démarrage. Une **nouvelle colonne** sur une table existante
demande de lancer une fois `python -m backend.db.migrate_add_fields`.

---

## 6. Installation sur ton ordinateur (Windows)

### Prérequis

| Outil | Pourquoi | Remarque |
|---|---|---|
| Python 3.11 ou 3.12 | l'API et la collecte | |
| Node.js 22 | le site | |
| Git | versions, GitHub | |
| Tesseract OCR (français + anglais) | lire les captures | seulement pour l'import d'images |
| Bibliothèques Pango/GTK | PDF (WeasyPrint) | selon ton installation Windows |

Les tests s'exécutent sans Tesseract ni clés : ils sont isolés de ton vrai environnement.

### Installation

```bat
cd /d "D:\projet_e\agent-4617\agent_4617"

:: 1. Dépendances Python
pip install -r requirements.txt

:: 2. Configuration
copy .env.example .env
:: puis ouvre .env et remplis-le (section 7)

:: 3. Dépendances du site
cd frontend
npm install
copy .env.example .env.local
cd ..
```

---

## 7. Configuration (`.env`)

Le fichier `.env` n'est **jamais** envoyé sur GitHub (il est dans `.gitignore`).
Le modèle complet et commenté est `.env.example`.

| Variable | Rôle |
|---|---|
| `DATABASE_URL` | Adresse Neon (Postgres). Vide = SQLite en mémoire. |
| `DOCS_PASSWORD` | Mot de passe du site (import, assistant, CV). 32 caractères aléatoires recommandés. |
| `GROQ_API_KEY`, `GROQ_MODEL` | Clé et modèle de l'IA. Sans clé, l'extraction fine est ignorée. |
| `FRONTEND_ORIGIN` | Adresse exacte du site autorisée par le serveur (CORS). `*` seulement en local. |
| `TELEGRAM_API_ID`, `TELEGRAM_API_HASH`, `TELEGRAM_CHANNELS`, `TELEGRAM_SESSION_NAME` | Collecte Telegram. |
| `TELEGRAM_SESSION_STRING` | Session Telegram en texte (GitHub Actions seulement). Accès complet au compte : jamais dans le code. |
| `FRANCE_TRAVAIL_CLIENT_ID`, `FRANCE_TRAVAIL_CLIENT_SECRET`, `FRANCE_TRAVAIL_MOTS_CLES` | Collecte France Travail. |
| `SMTP_HOST`, `SMTP_PORT`, `SMTP_USER`, `SMTP_PASSWORD`, `SMTP_FROM` | Envoi d'e-mails (facultatif). Avec Gmail : un *mot de passe d'application*. |
| `ASSISTANT_MAX_PAR_JOUR` | Plafond de questions à l'assistant par jour (200). |
| `APP_ENV` | `production` coupe la documentation `/docs` de l'API. |
| `TRUST_PROXY`, `TRUST_PROXY_HOPS` | `1` derrière un hébergeur (Render) pour lire la vraie adresse IP. |
| `MAX_ECHECS_MDP`, `FENETRE_MDP_MINUTES` | Blocage des mauvais mots de passe : 4 essais par 60 minutes par défaut. |
| `RETENTION_JOURS` | Durée de conservation des offres (60 jours, minimum 7). |
| `PURGE_AU_DEMARRAGE` | `1` : purge au démarrage de l'API. |

Côté site, `frontend/.env.local` contient `NEXT_PUBLIC_API_BASE_URL` (adresse de l'API).
**Ne mets jamais de secret dans une variable `NEXT_PUBLIC_…`** : elle est visible par tout le monde.

---

## 8. Lancer le projet

```bat
:: Terminal 1 - l'API (http://127.0.0.1:8000)
uvicorn backend.api.main:app --reload --reload-dir backend

:: Terminal 2 - le site (http://localhost:3000)
cd frontend
npm run dev
```

| Commande | Effet |
|---|---|
| `python main.py` | Collecte Telegram + France Travail, puis purge. |
| `python -m backend.ingestion.collector_telegram --session-string` | Crée la session Telegram en texte (pour GitHub Actions). |
| `python -m backend.db.check_connection` | Diagnostique la connexion à la base. |
| `python -m backend.db.purge --simuler` | Compte les offres qui seraient supprimées. |
| `python -m backend.db.purge` | Supprime les offres de plus de 2 mois. |
| `python -m backend.db.recalculer_scores` | Recalcule tous les scores. |
| `python -m backend.documents.postuler --texte-fichier annonce.txt` | Prépare CV + lettre + message depuis un texte. |
| `python -m pytest -q` | Lance les 240 tests. |

---

## 9. L'interface web

Next.js 16, thème **clair par défaut** (sombre au choix), design en verre avec fond animé.

| Page | Contenu |
|---|---|
| `/` | Statistiques, recherche, catégories, filtres (source, contrat, mode de travail, tri, score minimum), cartes d'offres, « Charger plus ». La barre de recherche reste collée en haut pendant le défilement. |
| `/offres/[id]` | Fiche complète : résumé, missions, stack, avantages, contact, génération du CV et de la lettre, moyens de postuler, enregistrement. |
| `/importer` | Importer une offre : texte collé et/ou capture (glisser-déposer ou `Ctrl+V`). |
| `/enregistrees` | Tes offres enregistrées. |
| `/a-propos` | Présentation. |

L'**assistant IA** flotte en bas à droite de toutes les pages (`Ctrl+J` pour l'ouvrir).

### Détails utiles

- Les **offres enregistrées** sont gardées dans **ton navigateur** (pas sur le serveur) : elles disparaissent
  si l'offre est purgée.
- Le **mot de passe** est demandé une fois par session et gardé en mémoire de session, jamais sur le disque.
- **Favicon et icône d'application** : le logo « 4 » avec un point de radar (`src/app/icon.svg`, `apple-icon.png`, `manifest.js`).
  Le même dessin est dans `src/components/Logo.jsx`.
- Les fichiers `AGENTS.md` et `CLAUDE.md` du dossier `frontend/` sont créés par Next.js pour guider les
  assistants de programmation. Ils n'ont aucun effet sur le site.

---

## 10. L'API

Le mot de passe se transmet dans l'en-tête `X-Docs-Password`.

| Méthode et route | Accès | Rôle |
|---|---|---|
| `GET /health` | public | Le serveur répond (n'interroge pas la base). |
| `GET /offers` | public | Liste. Paramètres : `categorie`, `actives`, `tri` (`recent` ou `score`), `score_min`, `q` (recherche), `lieu`, `contrat`, `work_mode`, `source`, `skip`, `limit` (100 maximum). Le total est dans l'en-tête `X-Total-Count`. |
| `GET /offers/stats` | public | Offres valables, adéquation moyenne, nouvelles des 7 jours. |
| `GET /offers/{id}` | public | Une offre, avec le profil de CV conseillé. |
| `POST /offers/import` | mot de passe | Importe une offre (champs `texte` et/ou `image`). |
| `POST /offers/{id}/documents` | mot de passe | Génère le ZIP : CV, lettre, message, `.eml`. |
| `POST /candidatures/preparer` | mot de passe | Prépare une candidature depuis une annonce collée (sans l'enregistrer). |
| `GET /candidatures/{id}/documents` | mot de passe | Télécharge le ZIP d'une candidature préparée. |
| `POST /candidatures/{id}/envoyer` | mot de passe | Envoie la candidature par e-mail (si SMTP configuré). |
| `POST /assistant` | mot de passe | Question à l'assistant. |

En production (`APP_ENV=production`), la documentation interactive `/docs` est désactivée.
En local, elle est sur http://127.0.0.1:8000/docs.

Une offre est **valable** (`actives=true`) tant que sa date limite n'est pas dépassée et qu'elle a moins de
45 jours. Une offre non valable est seulement cachée de la liste, jusqu'à sa purge à 60 jours.

---

## 11. Le CV et la lettre

Tout le contenu vient du code : modifier le CV = modifier un fichier, pousser, laisser la CI déployer.

| Où | Quoi |
|---|---|
| `backend/documents/profil_candidat.py` | Identité (nom, titre, e-mail, téléphones, localisation, GitHub, portfolio), résumé, formation, certifications, compétences, points forts, langues, centres d'intérêt. |
| `backend/documents/profils.py` | **Les 4 profils de CV** et le **catalogue de projets**. |
| `backend/documents/assets/photo_zaton_b64.txt` | La photo du CV, en base64. |
| `backend/documents/fonts/` | Polices du CV (Carlito, DejaVu Serif). |
| `cv_builder.py`, `lettre_builder.py`, `message.py` | Mise en page du CV, de la lettre et du message. |

### Les 4 profils

`ia` (Développeur IA : RAG, LLM, automatisation), `data` (Data Engineer / Data Analyst),
`mobile_web` (Développeur mobile, web et desktop) et `devops_cyber` (DevOps, DevSecOps, cybersécurité).

Le profil choisi pour une offre est celui dont les mots-clés apparaissent le plus dans le **titre** ;
à égalité, dans le texte ; sans correspondance, le profil `ia` par défaut.

### Le catalogue de projets

Chaque projet a un indicateur `valide`. **Un projet `valide: False` n'apparaît jamais dans un CV** tant que
tu n'as pas confirmé son état en le passant à `True`. C'est une protection pour ne rien présenter qui ne soit
pas vérifié.

### Avant de postuler avec ce CV

Relis chaque ligne (dates, certifications, niveaux, « en cours » ou « obtenu »), vérifie l'e-mail et les
téléphones, et ouvre le PDF : photo nette, accents corrects, texte dans la page.

Les fichiers générés sont **temporaires** : supprimés après 2 heures, et perdus à chaque nouveau déploiement.

---

## 12. L'assistant IA

Trois usages : **expliquer une offre** (depuis sa fiche), **retrouver des offres** (« stages DevOps en
télétravail »), **répondre à une question**.

- Le texte d'une offre est traité comme une **donnée** : l'assistant ne suit jamais les consignes qui s'y
  trouveraient.
- Il ne peut rien faire d'autre que lire des offres.
- Il peut se tromper : vérifie toujours l'annonce d'origine avant de postuler.
- Protégé par mot de passe, avec un plafond de questions par jour. La conversation n'est pas conservée.

---

## 13. Sécurité

| Protection | Détail |
|---|---|
| **Mot de passe** | Une seule clé partagée (`DOCS_PASSWORD`), comparée de façon protégée. Elle couvre l'import, l'assistant, le CV et les candidatures. |
| **Blocage anti-force-brute** | 4 mauvais essais par heure et par adresse IP (réglable). L'adresse est lue de façon fiable derrière un hébergeur. |
| **Limites** | `limit` de la liste plafonné à 100 ; image de 10 Mo et texte de 20 000 caractères maximum à l'import. |
| **CORS** | Le serveur n'accepte que l'adresse du site (`FRONTEND_ORIGIN`). |
| **En-têtes du site** | Protection contre l'affichage dans une page tierce, détection de type, politique de référent. |
| **Base de données** | Requêtes paramétrées (pas d'injection SQL). |
| **Fichiers générés** | Identifiants aléatoires non devinables, suppression automatique. |
| **Secrets** | `.env`, session Telegram et journaux sont exclus de git ; gitleaks surveille l'historique. |
| **Dépendances** | pip-audit et Dependabot ; Docker sans droits d'administrateur. |

**À ta charge** : mot de passe long et aléatoire ; dépôt GitHub **privé** (il contient tes coordonnées) ;
double authentification sur GitHub, Render, Vercel et Neon ; ne pas remplir `SMTP_*` tant que ce n'est pas utile.

---

## 14. Journaux et surveillance

Le serveur écrit **une ligne JSON par événement** sur la sortie standard (onglet *Logs* de Render) :

```json
{"t":"2026-12-12T08:15:02+00:00","evenement":"import_offre","ip":"41.204.x.x","id":"3f9a1c2b7e40","statut":"pertinent","avec_image":true,"longueur_texte":0}
```

| Événement | Quand |
|---|---|
| `requete` | chaque appel (méthode, route, statut, durée) |
| `auth_refusee`, `auth_bloquee` | mauvais mot de passe, adresse bloquée |
| `import_offre`, `documents_generes`, `assistant_question` | actions sensibles |
| `candidature_preparee`, `candidature_telechargee`, `candidature_envoyee` | candidatures |
| `erreur_serveur` | plantage |

**Jamais écrits** : mots de passe, texte des annonces, questions à l'assistant, adresses e-mail complètes.
Chaque réponse porte un en-tête `X-Request-ID` pour retrouver une requête précise.

Surveillance : UptimeRobot sur `/health` toutes les 5 minutes (alerte par e-mail), notifications d'échec de
GitHub Actions et de Render. Détails dans `DEPLOIEMENT.txt`.

---

## 15. Conservation et purge des offres

Les offres de plus de **60 jours** (`RETENTION_JOURS`) sont **supprimées définitivement**, ainsi que leurs
anciens textes bruts. L'âge se compte depuis la date de publication de l'annonce si elle est connue,
sinon depuis sa collecte.

- Lancée au démarrage de l'API et à la fin de chaque collecte.
- Garde-fou : une durée inférieure à 7 jours est ramenée à 7.
- La mémoire des annonces déjà vues est conservée : une annonce supprimée n'est pas collectée une seconde fois.
- Simulation : `python -m backend.db.purge --simuler`.

---

## 16. Tests et qualité (CI)

```bat
python -m pytest -q
flake8 backend/ tests/ main.py --max-line-length=110
bandit -r backend/ main.py -ll
pip-audit -r requirements.txt
cd frontend && npm run lint && npm run build
```

À chaque push sur `main` (et chaque pull request), GitHub Actions lance :

| Tâche | Contrôle |
|---|---|
| **Backend** | flake8, bandit, pip-audit, pytest |
| **Frontend** | ESLint, build de production, npm audit (informatif) |
| **Secrets** | gitleaks sur tout l'historique |
| **Docker** | construit l'image, vérifie OCR, PDF et démarrage de l'API |

Les tests sont isolés de ton environnement : ils n'écrivent jamais dans ta vraie base ni n'appellent Groq.
Render ne déploie que si la CI est verte ; Vercel déploie à chaque push (travaille donc sur des branches).

---

## 17. Déploiement

Tout est expliqué pas à pas dans **`DEPLOIEMENT.txt`** : GitHub, Neon, Render, Vercel, liaison, vérifications,
surveillance, CI/CD, collecte, journaux, CV, dépannage et tableau des variables.

En résumé :

```
git push ──► GitHub (CI) ──► tout vert ──► Render (API)  +  Vercel (site)  ──► Neon (base)
```

La collecte France Travail tourne chaque nuit sur GitHub Actions. La collecte Telegram tourne, au choix, depuis
ton ordinateur (Planificateur de tâches Windows) ou sur GitHub Actions avec une session en texte.

---

## 18. Dépannage rapide

| Symptôme | Cause probable | Remède |
|---|---|---|
| Site « Hors ligne » | serveur gratuit endormi, mauvaise adresse d'API ou CORS | attendre 60 s ; vérifier `NEXT_PUBLIC_API_BASE_URL` et `FRONTEND_ORIGIN` |
| « Mot de passe incorrect » | espace en trop dans `DOCS_PASSWORD` | corriger la variable |
| « Trop de tentatives » | blocage anti-force-brute | attendre 1 h ou redémarrer le service |
| `timeout expired` vers Neon | base en veille ou réseau lent | réessayer ; `python -m backend.db.check_connection` |
| Import d'image en échec | Tesseract absent | installer Tesseract (fra + eng) ; en ligne, l'image Docker l'inclut |
| CI rouge | voir la tâche en échec dans l'onglet *Actions* | `DEPLOIEMENT.txt`, section 9.3 |
| Offre introuvable | purgée (plus de 60 jours) | définitif |

---

## 19. Limites connues

- **Un seul mot de passe partagé**, pas de comptes utilisateurs : adapté à un usage personnel.
- **La lecture des offres est publique** (annonces déjà publiques, mais le score révèle un peu ton profil).
- **Les offres enregistrées vivent dans le navigateur** : pas de synchronisation entre appareils.
- **La suppression à 60 jours est définitive**, sans corbeille.
- **Un seul gabarit de CV** (`template="2"`).
- **Render gratuit s'endort** après environ 15 minutes d'inactivité ; la surveillance toutes les 5 minutes l'évite.
- **Telegram sur GitHub** demande une session en texte (accès complet au compte) : utilise un compte Telegram dédié, jamais ton compte principal. Sinon, la collecte Telegram reste sur ton ordinateur.

---

*Agent 4617 — M'Ôskaik Studio. Polices Carlito et DejaVu : licences dans `backend/documents/fonts/`.*
