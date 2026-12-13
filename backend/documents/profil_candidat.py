
from pathlib import Path

NOM_COMPLET = "RAZAFIMAHATRATRA Livanirina Bernardin"
INITIALES = "RB"
TITRE = "Data Analyst / Data Engineer (en formation) — Développeur Flutter"

EMAIL = "masteroskaik@gmail.com"
TELEPHONES = "034 86 192 21 · 033 35 130 05"
LOCALISATION = "Fianarantsoa, Madagascar"
GITHUB = "github.com/masteroskaik"
PORTFOLIO = "portfolioflutter.vercel.app"  # vide = non affiché sur le CV

PROFIL = (
    "Développeur Flutter avancé (M'Ôskaik Studio) en reconversion vers la data. "
    "Je construis actuellement Agent 4617, un pipeline complet de collecte, "
    "nettoyage, classification et extraction automatisée d'offres d'emploi — "
    "de l'ingestion multi-source (API, Telegram, import manuel) jusqu'à "
    "l'extraction fine par LLM. À l'aise sur toute la chaîne : mobile, "
    "backend, données, et notions DevSecOps."
)

FORMATION = [
    ("Master 1 — Mention Intelligence Artificielle", "ENI — Université de Fianarantsoa", "En cours"),
]

CERTIFICATIONS = [
    "Cybersécurité — SecNumacadémie (ANSSI)",
    "Cybersécurité — Orange Digital Center (octobre 2026)",
    "Python — FreeCodeCamp",
    "Python — Kaggle Learn",
    "Machine Learning Explainability — Kaggle Learn",
    "Développement Fullstack JavaScript — Open Fullstack",
]

COMPETENCES = {
    "Développement mobile": ["Flutter (avancé)", "GoRouter", "Provider"],
    "Backend & Data": ["Python", "FastAPI", "SQLAlchemy", "PostgreSQL", "Node.js"],
    "IA & Automatisation": ["LLM (Groq)", "spaCy", "OCR", "Telethon"],
    "Sécurité & DevOps": ["Notions DevSecOps", "AES-256 / JWT", "Docker", "Git / CI"],
}

POINTS_FORTS = [
    "Autonomie — conception et livraison en solo d'Agent 4617, de l'architecture aux tests.",
    "Polyvalence — mobile (Flutter), backend (FastAPI), data (pipelines, LLM).",
    "Rigueur — pipeline testé (pytest) avant chaque nouvelle source de données.",
]

STATS = [
    {"num": "100%", "label": "Infra gratuite (Render + Vercel + Neon)"},
    {"num": "3", "label": "Sources de collecte automatisées"},
    {"num": "0", "label": "Framework RAG — développé from scratch"},
]

PROJETS_POOL = [
    {
        "nom": "CyberThreat RAG — Plateforme de Cyber Threat Intelligence",
        "periode": "cyberthreat-rag.vercel.app",
        "tags": ["cybersecurite", "data", "ia", "rag", "llm", "backend"],
        "pitch": (
            "un système RAG développé entièrement from scratch (sans LangChain "
            "ni LlamaIndex), qui agrège des sources de cybersécurité reconnues "
            "(NVD, CISA KEV, MITRE ATT&CK) pour générer des rapports de menace "
            "sourcés, déployé en production à 100% gratuitement"
        ),
        "desc": (
            "Système RAG complet sans framework (ni LangChain ni LlamaIndex) : NVD, CISA KEV et "
            "MITRE ATT&CK dans PostgreSQL/pgvector, recherche hybride (vectorielle + full-text, "
            "fusion RRF), reranking Cohere, rapports sourcés par LLM (Groq). API FastAPI "
            "sécurisée (JWT), dashboard React, export Word. Déploiement CI/CD (Render, Vercel, "
            "Neon), 100 % infrastructure gratuite."
        ),
    },
    {
        "nom": "Agent 4617 — Veille emploi Data/IA automatisée",
        "periode": "2026",
        "tags": ["data", "ia", "automatisation", "backend", "python"],
        "pitch": (
            "un pipeline complet qui collecte, nettoie et classe automatiquement "
            "des offres d'emploi depuis plusieurs sources, jusqu'à l'extraction "
            "fine par LLM, avec une architecture testée et conçue pour accueillir "
            "de nouvelles sources sans rien casser"
        ),
        "desc": (
            "Pipeline de bout en bout : collecte d'offres (Telegram, API France Travail, import "
            "manuel avec OCR Tesseract), nettoyage, classification par mots-clés, extraction par "
            "LLM (Groq). Base d'offres structurées exposée par une API FastAPI, plus de 150 tests "
            "automatisés (pytest), architecture enfichable pour ajouter une source sans toucher "
            "au pipeline."
        ),
    },
]

ASSETS_DIR = Path(__file__).parent / "assets"
PHOTO_B64_PATH = ASSETS_DIR / "photo_zaton_b64.txt"


def get_photo_src() -> str:
    b64 = PHOTO_B64_PATH.read_text().strip()
    return f"data:image/jpeg;base64,{b64}"


# Langues : (langue, niveau affiché, remplissage de la barre en %).
LANGUES = [
    ("Malagasy", "Langue maternelle", 100),
    ("Français", "DELF B2", 70),
    ("Anglais", "Intermédiaire", 50),
]

CENTRES_INTERET = ["Jeux", "Football", "Musique"]
