"""Score d'adéquation d'une offre avec TON profil (0 à 1), calculé sans LLM.

Le score est prévisible et se règle ici : les mots-clés et leurs poids viennent
de profil_candidat.py (compétences) et de tes cibles (IA, data, DevOps, cyber).
Il sert à classer les offres, pas à décider à ta place : une offre à 0,3 reste
visible, elle est juste plus bas dans la liste.

    base 20  (offre déjà jugée pertinente)
  + compétences communes       jusqu'à 60
  + niveau demandé             de -30 à +10  (senior, années d'expérience, junior)
  + lieu                       +10 (Madagascar ou télétravail complet)
"""

import re
from dataclasses import dataclass, field

BASE = 20
MAX_COMPETENCES = 60
FACTEUR_COMPETENCES = 1.7

# mot-clé -> poids. Les compétences de ton profil pèsent le plus ; un outil que
# tu ne maîtrises pas (Kubernetes, Terraform, Ansible...) ne rapporte rien et ne
# pénalise pas non plus : le score mesure ce que tu as, pas ce qui te manque.
MOTS_PROFIL: dict[str, int] = {
    "flutter": 10, "dart": 6, "mobile": 4, "android": 4, "firebase": 3,
    "python": 8, "fastapi": 6, "sqlalchemy": 3, "postgresql": 4, "postgres": 4,
    "sql": 3, "node.js": 4, "nodejs": 4, "api rest": 3,
    "rag": 8, "llm": 8, "intelligence artificielle": 6, "machine learning": 6,
    "nlp": 5, "ocr": 3, "spacy": 3, "ia": 5,
    "data analyst": 5, "data engineer": 5, "data": 2, "pipeline": 3, "pipelines": 3,
    "docker": 5, "git": 3, "ci/cd": 4, "devops": 6, "devsecops": 8,
    "cybersécurité": 6, "cybersecurite": 6, "sécurité informatique": 5,
    "linux": 2, "automatisation": 3,
}

MOTS_SENIOR_TITRE = re.compile(
    r"\b(senior|sénior|confirm[ée]e?|lead|tech lead|architecte|manager|"
    r"responsable|expert|principal|directeur|head of)\b",
    re.IGNORECASE,
)
MOTS_JUNIOR = re.compile(
    r"\b(junior|d[ée]butant[e]?|stage|stagiaire|alternance|alternant[e]?|"
    r"sans exp[ée]rience)\b",
    re.IGNORECASE,
)
ANNEES_RE = re.compile(r"(\d+)(?:\s*(?:à|a|-)\s*\d+)?\s*ans", re.IGNORECASE)

LIEUX_MADAGASCAR = re.compile(
    r"\b(madagascar|antananarivo|tananarive|tana|fianarantsoa|toamasina|tamatave|"
    r"mahajanga|majunga|antsirabe|antsiranana|diego[- ]suarez|toliara|tul[ée]ar)\b",
    re.IGNORECASE,
)
TELETRAVAIL_COMPLET = re.compile(
    r"((full|100\s?%|totalement|enti[èe]rement)\s*(remote|t[ée]l[ée]travail)"
    r"|t[ée]l[ée]travail\s+(complet|total|int[ée]gral)|remote\s+first)",
    re.IGNORECASE,
)


@dataclass
class ScoreResult:
    score: float
    raisons: list[str] = field(default_factory=list)


def _mot_present(mot: str, texte: str) -> bool:
    return re.search(rf"(?<![\w.]){re.escape(mot)}(?![\w])", texte, re.IGNORECASE) is not None


def _annees_demandees(experience: str | None) -> int | None:
    if not experience:
        return None
    m = ANNEES_RE.search(experience)
    return int(m.group(1)) if m else None


def calculer_match_score(
    titre: str | None,
    texte: str,
    experience_level: str | None = None,
    lieu: str | None = None,
) -> ScoreResult:
    titre = titre or ""
    ensemble = f"{titre}\n{texte}"
    raisons: list[str] = []

    # --- compétences communes (un mot dans le titre compte 50 % de plus)
    trouves = [m for m in MOTS_PROFIL if _mot_present(m, ensemble)]
    total = sum(
        MOTS_PROFIL[m] * (1.5 if _mot_present(m, titre) else 1.0) for m in trouves
    )
    points = min(MAX_COMPETENCES, total * FACTEUR_COMPETENCES)
    if trouves:
        raisons.append(f"compétences communes : {', '.join(trouves[:8])}")
    else:
        raisons.append("aucune compétence de ton profil repérée")

    # --- niveau demandé
    niveau = 0
    annees = _annees_demandees(experience_level)
    if annees is not None:
        if annees >= 5:
            niveau = -30
        elif annees >= 3:
            niveau = -15
        elif annees >= 2:
            niveau = -5
        if niveau:
            raisons.append(f"{annees} ans d'expérience demandés")
    if MOTS_SENIOR_TITRE.search(titre):
        niveau = min(niveau, -25)
        raisons.append("poste senior, lead ou responsable")
    elif niveau == 0 and (
        MOTS_JUNIOR.search(titre) or MOTS_JUNIOR.search(experience_level or "")
    ):
        niveau = 10
        raisons.append("accessible aux débutants (junior, stage ou alternance)")

    # --- lieu
    lieu_points = 0
    zone = f"{lieu or ''}\n{ensemble}"
    if LIEUX_MADAGASCAR.search(zone):
        lieu_points = 10
        raisons.append("poste à Madagascar")
    elif TELETRAVAIL_COMPLET.search(zone):
        lieu_points = 10
        raisons.append("télétravail complet")

    brut = BASE + points + niveau + lieu_points
    return ScoreResult(score=round(max(0.0, min(100.0, brut)) / 100, 2), raisons=raisons)
