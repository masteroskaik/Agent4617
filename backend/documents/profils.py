"""Profils de candidature : un CV et une lettre différents selon l'offre.

TOUT ce qui se règle est ici (aucun code à toucher) :
  - PROJETS  : catalogue complet. `valide: False` = projet jamais utilisé dans un
               CV tant que tu n'as pas confirmé son état (passe-le à True).
  - PROFILS  : titre, présentation, compétences, certifications, projets (dans
               l'ordre), accroche de lettre et mots-clés qui désignent le profil.

Choix du profil pour une offre : le profil dont les mots-clés apparaissent le
plus dans le TITRE de l'offre ; à égalité, celui qui en a le plus dans le texte ;
puis l'ordre de PROFILS. Aucun mot-clé : PROFIL_PAR_DEFAUT.
"""

import re
from dataclasses import dataclass, field

from backend.documents import profil_candidat as base

PROFIL_PAR_DEFAUT = "ia"

# --------------------------------------------------------------- projets
_CYBERTHREAT = next(p for p in base.PROJETS_POOL if p["nom"].startswith("CyberThreat"))
_AGENT = next(p for p in base.PROJETS_POOL if p["nom"].startswith("Agent 4617"))

PROJETS: dict[str, dict] = {
    "cyberthreat": {**_CYBERTHREAT, "valide": True},
    "agent4617": {**_AGENT, "valide": True},
    "agro_pass": {
        "nom": "AGRO PASS — Paiements et contrôle d'accès par QR code",
        "freelance": True,
        "periode": "2026 · Mission freelance",
        "tags": ["mobile", "flutter", "firebase", "backend", "securite", "web"],
        "pitch": (
            "une application Flutter de gestion des paiements et de contrôle d'entrée "
            "par QR code pour un événement universitaire, avec Firebase, deux rôles "
            "(administrateur et agent de scan) et une synchronisation dès le retour "
            "de la connexion"
        ),
        "desc": (
            "Application Flutter pour l'événement universitaire Agro 2026 (Fianarantsoa) : "
            "paiements, badges QR et contrôle d'entrée. Backend Firebase : authentification à "
            "deux rôles (administrateur, agent de scan), Firestore avec 460 étudiants, 46 "
            "compteurs temps réel mis à jour de façon atomique pour supporter les scans "
            "simultanés, alerte « accès déjà validé », synchronisation au retour de la connexion."
        ),
        "valide": True,
    },
    # --- à confirmer avant de passer `valide` à True ------------------------
    "aquaflow": {
        "nom": "AquaFlow Pro — Application de pilotage d'un lave-mains automatique",
        "periode": "2026",
        "tags": ["web", "pwa", "firebase", "javascript", "iot", "mobile"],
        "pitch": (
            "une application web (PWA) qui pilote un système de lavage et de séchage "
            "des mains automatique, avec commande vocale en français"
        ),
        "desc": (
            "Application web (PWA) pilotant un système de lavage et de séchage des mains "
            "automatique : ESP32 avec capteur de distance, communication par Firebase "
            "Realtime Database, commande vocale en français (Web Speech API) pour changer "
            "de mode."
        ),
        "valide": False,
    },
    "kinga": {
        "nom": "KINGA — Transfert de fichiers en réseau local",
        "periode": "2026",
        "tags": ["mobile", "flutter", "desktop", "reseau"],
        "pitch": (
            "une application Flutter multiplateforme de transfert de fichiers en réseau "
            "local, sans Internet, avec appairage par QR code et code PIN"
        ),
        "desc": (
            "Application Flutter multiplateforme (Android, iOS, desktop) de transfert de "
            "fichiers en réseau local sans Internet : découverte mDNS, appairage par QR "
            "code et PIN, sept écrans conçus. Version précédente (FluxTransfer) : sockets "
            "TCP, protocole binaire et découverte UDP."
        ),
        "valide": False,
    },
    "kinga_downloader": {
        "nom": "Kinga Downloader Pro — Extension de navigateur",
        "periode": "2026",
        "tags": ["web", "typescript", "javascript", "extension"],
        "pitch": "une extension de navigateur en TypeScript avec interception réseau de flux média",
        "desc": (
            "Extension de navigateur en TypeScript (version 1.1, juin 2026) avec "
            "interception au niveau réseau de flux média."
        ),
        "valide": False,
    },
    "algora": {
        "nom": "Algora M1 IA — Application d'étude avec assistant IA",
        "periode": "2026 · github.com/masteroskaik/algora",
        "tags": ["mobile", "flutter", "ia", "llm", "web", "javascript"],
        "pitch": (
            "une application d'étude du cours d'algorithmique, en Flutter pour le mobile et "
            "avec un Cloudflare Worker en JavaScript, dotée d'un assistant IA qui détecte le "
            "français et le malgache et corrige le pseudo-code"
        ),
        "desc": (
            "Application d'étude du cours Algorithmique et Complexité (M1 IA) : application "
            "mobile Flutter (coque WebView) et backend Cloudflare Worker en JavaScript avec "
            "limitation du nombre de messages par jour. Assistant IA (Groq) qui détecte le "
            "français et le malgache, corrige le pseudo-code et refuse les sujets hors cours."
        ),
        "valide": True,
    },
    "prix_alimentaires": {
        "nom": "Prix alimentaires Madagascar — Pipeline de données et prédiction",
        "periode": "2026",
        "tags": ["data", "ia", "pipeline", "dashboard"],
        "pitch": (
            "un pipeline de données de bout en bout sur les prix alimentaires à "
            "Madagascar, de l'ingestion à la prédiction et au tableau de bord"
        ),
        "desc": (
            "Pipeline de bout en bout (ingestion, stockage, modèle de prédiction, "
            "tableau de bord) sur les prix alimentaires à Madagascar à partir des données "
            "WFP/HDX, 100 % sur Cloudflare (Workers, D1, Pages)."
        ),
        "valide": False,  # à confirmer : construit ? quels résultats ?
    },
    "segmentation": {
        "nom": "Segmentation client — Analyse et optimisation marketing",
        "periode": "M1 IA",
        "tags": ["data", "ia", "analyse"],
        "pitch": "une analyse marketing par segmentation client, avec notebook et rapport",
        "desc": (
            "Projet du Master 1 IA : analyse et optimisation marketing fondées sur la "
            "segmentation client (notebook et rapport académique)."
        ),
        "valide": False,  # à compléter : méthode, données, résultat
    },
}

# ------------------------------------------------------------ certifications
SECNUM = "Cybersécurité — SecNumacadémie (ANSSI)"
PY_FCC = "Python — FreeCodeCamp"
PY_KAGGLE = "Python — Kaggle Learn"
ML_KAGGLE = "Machine Learning Explainability — Kaggle Learn"
FSO = "Développement Fullstack JavaScript — Open Fullstack (Helsinki)"
ORANGE = "Cybersécurité — Orange Digital Center (octobre 2026)"

# ------------------------------------------------------------------- formation
# Mention Intelligence Artificielle pour tous les profils ; le parcours OCC
# (Objets connectés et cybersécurité) n'est précisé que pour le profil DevOps/cyber.
FORMATION_ENI = {
    "diplome": "Master 1 — Mention Intelligence Artificielle",
    "ecole": "ENI — Université de Fianarantsoa",
    "statut": "En cours",
}
FORMATION_ENI_OCC = {**FORMATION_ENI, "parcours": "Parcours Objets connectés et cybersécurité (OCC)"}


def texte_formation(profil_id: str) -> str:
    """Formation en une phrase, pour le message d'accompagnement."""
    f = PROFILS[profil_id]["formation"]
    parcours = " (parcours Objets connectés et cybersécurité)" if f.get("parcours") else ""
    return f"Master 1 Intelligence Artificielle{parcours}, {f['ecole']}"


# ------------------------------------------------------------------ expériences
# Seuls les faits que les attestations établissent : poste, structure, période,
# modalité. Ajoute des missions précises dans `desc` quand tu me les donnes.
STAGE_ANOSY = {
    "poste": "Stage professionnel — Développeur web & DevOps",
    "structure": "Anosy TV Radiocommunications",
    "periode": "21 août – 21 sept. 2026",
    "desc": (
        "Stage de perfectionnement d'un mois, en présentiel, en développement web et "
        "DevOps. Technologies utilisées : Laravel, React, Docker et pipeline CI/CD. "
        "Validé par un certificat de réussite."
    ),
}

FREELANCE_AGRO_PASS = {
    "poste": "Mission freelance — AGRO PASS",
    "structure": "M'Ôskaik Studio",
    "periode": "2026",
    "desc": PROJETS["agro_pass"]["desc"],
}

# Profil IA : pas de Flutter (décision de l'utilisatrice) → même mission, décrite sans le framework.
FREELANCE_AGRO_PASS_SANS_FLUTTER = {
    **FREELANCE_AGRO_PASS,
    "desc": FREELANCE_AGRO_PASS["desc"].replace("Application Flutter", "Application mobile"),
}

# --------------------------------------------------------------------- profils
PROFILS: dict[str, dict] = {
    "ia": {
        "formation": FORMATION_ENI,
        "nom": "Développeur IA : RAG, LLM et automatisation",
        "titre": "Développeur IA — RAG, LLM & automatisation",
        "presentation": (
            "Développeur IA (M'Ôskaik Studio), je conçois des systèmes RAG from scratch et "
            "des pipelines d'automatisation par LLM, de l'ingestion de données à la "
            "génération de réponses sourcées, déployés à coût zéro. Étudiant en Master 1 "
            "Intelligence Artificielle, ENI Fianarantsoa."
        ),
        "competences": {
            "RAG & LLM": ["RAG from scratch", "pgvector", "Recherche hybride", "Reranking", "LLM (Groq)"],
            "Backend & Data": ["Python", "FastAPI", "PostgreSQL", "SQLAlchemy"],
            "Automatisation": ["Telethon", "OCR", "spaCy", "Pipelines de données"],
            "DevOps": ["Docker", "Git / CI"],
        },
        "certifications": [PY_KAGGLE, ML_KAGGLE, PY_FCC, SECNUM],
        "points_forts": [
            "Autonomie — conception et livraison en solo de CyberThreat RAG et d'Agent 4617.",
            "Rigueur — plus de 150 tests automatisés avant chaque nouvelle source de données.",
            "Curiosité — certifications Kaggle, ANSSI, Open Fullstack et freeCodeCamp, RAG construit sans framework.",
        ],
        "stats": [
            {"num": "100%", "label": "Infra gratuite (Render + Vercel + Neon)"},
            {"num": "0", "label": "Framework RAG — développé from scratch"},
            {"num": "3", "label": "Sources de collecte automatisées"},
        ],
        "experiences": [STAGE_ANOSY],
        "freelance": [FREELANCE_AGRO_PASS_SANS_FLUTTER],
        "projets": ["cyberthreat", "agent4617", "algora"],
        "accroche": (
            "J'ai conçu seul, sans framework, un système RAG complet, de l'ingestion de "
            "sources de sécurité à la génération de rapports sourcés, ainsi qu'un agent qui "
            "automatise la veille d'offres par LLM. Je veux mettre cette maîtrise de bout en "
            "bout au service d'une équipe qui construit des produits IA."
        ),
        "atout": "cette maîtrise de l'IA appliquée, de la donnée au déploiement,",
        "mots_cles": {
            "rag": 4, "llm": 4, "ia": 2, "intelligence artificielle": 2, "nlp": 3,
            "agent": 2, "chatbot": 3, "prompt": 2, "embeddings": 3, "vector": 3,
            "automatisation": 2, "groq": 2, "openai": 2, "langchain": 3,
            "machine learning": 1, "generative": 3, "genai": 3,
        },
    },
    "data": {
        "formation": FORMATION_ENI,
        "nom": "Data Engineer / Data Analyst",
        "titre": "Data Engineer / Data Analyst",
        "presentation": (
            "Étudiant en Master 1 Intelligence Artificielle, je construis des pipelines de données de bout en "
            "bout : collecte multi-sources, nettoyage, stockage, extraction et restitution "
            "par API. À l'aise en Python, SQL et PostgreSQL."
        ),
        "competences": {
            "Données & ETL": ["Pipelines d'ingestion", "API", "Telegram", "OCR", "Nettoyage"],
            "Langages & bases": ["Python", "SQL", "PostgreSQL", "SQLAlchemy"],
            "Analyse & ML": ["Segmentation client", "Notions de ML (Kaggle)", "spaCy"],
            "Outils": ["FastAPI", "Git / CI", "pytest"],
        },
        "certifications": [PY_KAGGLE, ML_KAGGLE, PY_FCC],
        "points_forts": [
            "Autonomie — pipeline de données conçu, testé et livré en solo.",
            "Rigueur — plus de 150 tests automatisés sur le pipeline.",
            "Communication — trois langues de travail : malagasy, français (DELF B2) et anglais.",
        ],
        "stats": [
            {"num": "3", "label": "Sources de collecte automatisées"},
            {"num": "150+", "label": "Tests automatisés (pytest)"},
            {"num": "100%", "label": "Infra gratuite (Render + Vercel + Neon)"},
        ],
        "experiences": [STAGE_ANOSY],
        "freelance": [FREELANCE_AGRO_PASS],
        "projets": ["agent4617", "cyberthreat", "prix_alimentaires", "segmentation"],
        "accroche": (
            "Mon projet Agent 4617 est un pipeline de données complet que j'ai conçu et "
            "testé seul : trois sources, nettoyage, classification, extraction et API. Je "
            "veux appliquer cette rigueur à des données d'entreprise."
        ),
        "atout": "cette maîtrise des données, de l'ingestion à la restitution,",
        "mots_cles": {
            "data engineer": 5, "data analyst": 5, "data scientist": 5, "sql": 2, "etl": 3,
            "pipeline": 2, "postgresql": 1, "pandas": 3, "power bi": 3, "spark": 3,
            "airflow": 3, "statistiques": 2, "machine learning": 2, "dashboard": 2,
            "bi": 1, "business intelligence": 3, "data": 1,
        },
    },
    "mobile_web": {
        "formation": FORMATION_ENI,
        "nom": "Développeur mobile, web et desktop",
        "titre": "Développeur mobile & web",
        "presentation": (
            "Fondateur de M'Ôskaik Studio, je développe des applications Flutter, des PWA "
            "et des extensions de navigateur, avec Firebase ou FastAPI côté serveur. J'ai "
            "livré en freelance une application de paiement et de contrôle d'accès pour un "
            "événement universitaire de 460 étudiants."
        ),
        "competences": {
            "Mobile": ["Flutter (avancé)", "Dart", "Provider", "GoRouter"],
            "Web": ["JavaScript", "TypeScript", "React", "Node.js", "Laravel (PHP)", "PWA"],
            "Backend & Cloud": ["Firebase (Auth, Firestore, Realtime DB)", "FastAPI", "Cloudflare Workers", "REST"],
            "Outils": ["Git", "Docker", "CI/CD"],
        },
        "certifications": [FSO, PY_FCC, PY_KAGGLE],
        "points_forts": [
            "Autonomie — application livrée en solo, en mission freelance.",
            "Sens des responsabilités — contrôle d'accès en direct pour un événement de 460 étudiants.",
            "Polyvalence — de l'interface mobile au serveur, en passant par le web (React, Laravel).",
        ],
        "stats": [
            {"num": "460", "label": "Étudiants gérés (AGRO PASS)"},
            {"num": "46", "label": "Compteurs temps réel (Firestore)"},
            {"num": "2", "label": "Rôles : administrateur et agent de scan"},
        ],
        "experiences": [STAGE_ANOSY],
        "freelance": [FREELANCE_AGRO_PASS],
        "projets": ["algora", "agent4617", "aquaflow", "kinga", "kinga_downloader"],
        "accroche": (
            "J'ai livré en freelance une application Flutter de paiement et de contrôle "
            "d'accès par QR code, avec Firebase, des rôles et la synchronisation au retour "
            "de la connexion. Je cherche une équipe où poursuivre ce travail de bout en "
            "bout, de l'interface au serveur."
        ),
        "atout": "cette polyvalence, de l'interface mobile au serveur,",
        "mots_cles": {
            "flutter": 5, "dart": 4, "android": 3, "ios": 3, "mobile": 3, "react": 3,
            "node.js": 2, "javascript": 2, "typescript": 2, "web": 1, "full stack": 3,
            "fullstack": 3, "pwa": 3, "firebase": 2, "desktop": 2, "electron": 3,
            "front-end": 2, "frontend": 2, "développeur web": 3, "développeur mobile": 4,
        },
    },
    "devops_cyber": {
        "formation": FORMATION_ENI_OCC,
        "nom": "DevOps, DevSecOps et cybersécurité (junior ou stage)",
        "titre": "DevOps · DevSecOps · Cybersécurité (junior)",
        "presentation": (
            "Étudiant en Master 1 Intelligence Artificielle (parcours Objets connectés et "
            "cybersécurité), formé à la cybersécurité (SecNumacadémie, Orange Digital "
            "Center) et ayant effectué un stage en développement web et DevOps, "
            "j'ai déployé en production un système de Cyber Threat Intelligence avec CI/CD "
            "sur des services gratuits. Je cherche un poste junior ou un stage DevOps ou "
            "sécurité."
        ),
        "competences": {
            "DevOps": ["Docker", "Git / CI-CD (GitHub Actions)", "Déploiement Render, Vercel, Neon"],
            "Sécurité": ["Notions DevSecOps", "JWT", "bcrypt", "AES-256", "Gestion des rôles"],
            "Veille menaces": ["NVD", "CISA KEV", "MITRE ATT&CK"],
            "Développement": ["Python", "FastAPI", "PostgreSQL"],
        },
        "certifications": [SECNUM, ORANGE, PY_KAGGLE],
        "points_forts": [
            "Rigueur — sécurité par conception : JWT, hachage bcrypt, rôles à droits limités.",
            "Fiabilité — déploiement automatisé en CI/CD (Render, Vercel, Neon) et plus de 150 tests.",
            "Autonomie — plateforme de veille sur les menaces conçue et livrée en solo.",
        ],
        "stats": [
            {"num": "3", "label": "Sources CTI (NVD, CISA KEV, MITRE ATT&CK)"},
            {"num": "100%", "label": "Infra gratuite, déploiement CI/CD"},
            {"num": "150+", "label": "Tests automatisés (pytest)"},
        ],
        "experiences": [STAGE_ANOSY],
        "freelance": [FREELANCE_AGRO_PASS],
        "projets": ["cyberthreat", "agent4617"],
        "accroche": (
            "Formé à la cybersécurité, ayant effectué un stage en développement web et "
            "DevOps et auteur d'une plateforme de veille sur les menaces déployée en CI/CD, "
            "je cherche à rejoindre une équipe DevOps ou sécurité comme junior."
        ),
        "atout": "cette culture du déploiement et de la sécurité,",
        "mots_cles": {
            "devops": 5, "devsecops": 5, "ci/cd": 3, "docker": 2, "sécurité": 1,
            "cybersécurité": 5, "cybersecurite": 5, "cyber": 3, "pentest": 4, "soc": 3,
            "siem": 3, "vulnérabilités": 2, "iso 27001": 4, "linux": 2, "kubernetes": 3,
            "terraform": 3, "ansible": 3, "sécurité informatique": 4,
        },
    },
}


# ------------------------------------------------------------------- choix
def _present(mot: str, texte: str) -> bool:
    return re.search(rf"(?<![\w.]){re.escape(mot)}(?![\w])", texte, re.IGNORECASE) is not None


@dataclass
class ChoixProfil:
    id: str
    scores: dict[str, int] = field(default_factory=dict)

    @property
    def nom(self) -> str:
        return PROFILS[self.id]["nom"]


def choisir_profil(titre: str | None, texte: str | None, forcer: str | None = None) -> ChoixProfil:
    if forcer:
        if forcer not in PROFILS:
            raise ValueError(f"Profil inconnu : {forcer}. Choix : {', '.join(PROFILS)}")
        return ChoixProfil(forcer)

    titre, texte = titre or "", texte or ""
    dans_titre: dict[str, int] = {}
    dans_texte: dict[str, int] = {}
    for pid, profil in PROFILS.items():
        t = x = 0
        for mot, poids in profil["mots_cles"].items():
            if _present(mot, titre):
                t += poids
            elif _present(mot, texte):
                x += poids
        dans_titre[pid], dans_texte[pid] = t, x

    # Le titre prime : « Ingénieur DevOps » reste un poste DevOps même si le texte
    # parle surtout de données. Le texte départage les profils à égalité de titre ;
    # en dernier recours, l'ordre de PROFILS.
    meilleur = max(PROFILS, key=lambda pid: (dans_titre[pid], dans_texte[pid]))
    scores = {pid: dans_titre[pid] * 2 + dans_texte[pid] for pid in PROFILS}
    if dans_titre[meilleur] == 0 and dans_texte[meilleur] == 0:
        return ChoixProfil(PROFIL_PAR_DEFAUT, scores)
    return ChoixProfil(meilleur, scores)


def projets_du_profil(profil_id: str, texte: str, categorie: str = "", maximum: int = 2) -> list[dict]:
    """Projets validés du profil : le projet phare d'abord, puis les plus pertinents
    pour l'offre ; à pertinence égale, l'ordre du profil. Jamais de projet non validé."""
    ordre = [
        PROJETS[i]
        for i in PROFILS[profil_id]["projets"]
        if PROJETS[i]["valide"] and not PROJETS[i].get("freelance")
    ]
    texte_bas = (texte or "").lower()

    def pertinence(projet: dict) -> int:
        return sum(
            (1 if tag in texte_bas else 0) + (2 if tag == categorie else 0)
            for tag in projet["tags"]
        )

    if not ordre:
        return []
    # Le premier projet du profil est son projet phare : il reste en tête (c'est lui
    # que la lettre met en avant, en cohérence avec l'accroche du profil). L'offre ne
    # sert qu'à choisir les projets suivants.
    suite = sorted(enumerate(ordre[1:]), key=lambda ip: (-pertinence(ip[1]), ip[0]))
    return [ordre[0]] + [p for _, p in suite][: maximum - 1]
