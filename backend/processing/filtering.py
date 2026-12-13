import re
from dataclasses import dataclass


def _mot_entier(mots: list[str]) -> re.Pattern:
    alternance = "|".join(re.escape(m) for m in sorted(mots, key=len, reverse=True))
    return re.compile(rf"\b(?:{alternance})\b", re.IGNORECASE)


TECH_STRONG_KEYWORDS = [
    "développeur", "developpeur", "programmeur", "programmation",
    "software", "data scientist", "data analyst", "data engineer",
    "big data", "intelligence artificielle", "machine learning",
    "deep learning", "python", "java", "javascript", "typescript",
    "react", "next.js", "nextjs", "angular", "vue.js", "node.js",
    "nodejs", "spring boot", "api rest", "rest api", "sql",
    "postgresql", "mysql", "mongodb", "devops", "full stack",
    "fullstack", "frontend", "backend", "kubernetes", "docker",
    "terraform", "ansible", "flutter", "sre", "devsecops",
    "site reliability", "platform engineer", "cloud engineer",
    "ingénieur cloud", "ingenieur cloud",
    "ci/cd", "cicd", "microservices", "prometheus", "grafana",
    "aws", "azure", "gcp", "github", "gitlab", "informaticien",
    "informaticienne", "webmaster", "développement web",
    "developpement web", "développement mobile", "developpement mobile",
    "développement logiciel", "stagiaire en informatique",
    "stagiaires en informatique", "stage informatique",
    "technicien informatique", "assistant informatique",
    "support informatique", "réseau informatique", "réseaux informatiques",
    "reseau informatique", "reseaux informatiques", "administrateur réseau",
    "administrateur reseau", "ingénieur réseau", "ingenieur reseau",
]

TECH_WEAK_KEYWORDS = [
    "informatique", "data", "ia", "ml", "api", "cloud", "git", "web",
    "mobile", "ux", "ui design", "monitoring", "base de données",
    "télécoms", "telecoms", "télécommunication", "télécommunications",
    "telecommunication", "telecommunications", "administrateur système",
    # Trop courants hors informatique (« smartphone Android requis » dans une
    # offre d'animatrice) : seuls, ils ne suffisent pas à classer une offre tech.
    "android", "ios",
]

# Mots qui désignent à eux seuls un métier ou un domaine de cybersécurité.
CYBER_STRONG_KEYWORDS = [
    "cyber sécurité", "cyber securite", "cyber-sécurité", "cyber-securite",
    "cybersécurité", "cybersecurite", "sécurité informatique",
    "securite informatique", "pentest", "pentesting", "pentester",
    "ethical hacking", "hacking éthique", "analyste sécurité", "rssi",
    "iso 27001", "tests d'intrusion", "test d'intrusion", "devsecops",
    "sécurité des systèmes d'information",
    "securite des systemes d'information", "analyste soc", "soc analyst",
]

# Mots qui apparaissent aussi dans des offres de développement ou de données
# (« corriger les vulnérabilités », « supervision SIEM ») : il en faut deux
# distincts pour classer une offre en cybersécurité.
CYBER_WEAK_KEYWORDS = [
    "soc", "siem", "firewall", "pare-feu", "cryptographie", "vulnérabilité",
    "vulnerabilite", "malware", "forensic", "intrusion",
]
MIN_MOTS_CLES_CYBER_FAIBLES = 2

# DevOps : la catégorie « devops » exige le mot dans le titre (début du
# texte) ou deux mots distincts, car beaucoup d'offres de données citent
# « Terraform » ou « bonnes pratiques DevOps » sans être des postes DevOps.
DEVOPS_KEYWORDS = [
    "devops", "devsecops", "sre", "site reliability", "platform engineer",
    "cloud engineer", "ingénieur cloud", "ingenieur cloud",
    "kubernetes", "terraform", "ansible", "ci/cd",
]
DEVOPS_TITRE_KEYWORDS = [
    "devops", "devsecops", "sre", "site reliability", "platform engineer",
    "cloud engineer", "ingénieur cloud", "ingenieur cloud",
]
LONGUEUR_ZONE_TITRE = 200

JOB_SIGNALS = [
    "recrute", "recrutement", "recrutons", "recrutent", "embauche",
    "cdi", "cdd", "stage", "stagiaire", "offre d'emploi",
    "offre d emploi", "poste à pourvoir", "poste a pourvoir",
    "candidature", "candidater", "nous recherchons", "recherchons un",
    "recherchons une", "recherche un", "recherche une",
    "avis de recrutement", "appel à candidature", "appel a candidature",
    "rejoindre notre équipe", "rejoindre notre equipe",
    "opportunité d'emploi", "opportunite d'emploi", "vacance de poste",
    "pré-embauche", "pre-embauche", "poste :", "profil recherché",
    "profil recherche", "missions principales",
]

TECH_STRONG_RE = _mot_entier(TECH_STRONG_KEYWORDS)
TECH_WEAK_RE = _mot_entier(TECH_WEAK_KEYWORDS)
CYBER_STRONG_RE = _mot_entier(CYBER_STRONG_KEYWORDS)
CYBER_WEAK_RE = _mot_entier(CYBER_WEAK_KEYWORDS)
DEVOPS_RE = _mot_entier(DEVOPS_KEYWORDS)
DEVOPS_TITRE_RE = _mot_entier(DEVOPS_TITRE_KEYWORDS)
JOB_SIGNAL_RE = _mot_entier(JOB_SIGNALS)

EMAIL_RE = re.compile(r"[\w.+-]+@[\w-]+\.[\w.-]+")

PHONE_RE = re.compile(
    r"(?:\+\d{1,3}[\s.-]?)?(?:\d{2,3}[\s.-]){2,4}\d{2,3}"
)

_PIN_EMOJI = "📍"

LIEU_LABEL_RE = re.compile(r"\blieux?\s*[:\-]\s*([^\n]+)", re.IGNORECASE)
_PREFIXE_LIEU_RE = re.compile(r"^lieux?\s*[:\-]\s*", re.IGNORECASE)
LIEU_PIN_RE = re.compile(rf"{_PIN_EMOJI}\s*([^\n]+)")

ENTREPRISE_RE = re.compile(
    r"(?<!d')(?<!d’)(?<!de )\b([A-ZÀ-Ý][\w&\-\.]*(?:\s+[A-ZÀ-Ý][\w&\-\.]*){0,4})\s+recrut(?:e|ent|ons)\b"
)
_ENTREPRISE_EXCLUS = {
    "nous", "on", "notre", "notre équipe", "notre equipe", "je",
    "l'équipe", "l'equipe", "qui",
}

EXPERIENCE_PATTERNS = [
    (re.compile(r"\bjunior\b", re.IGNORECASE), "junior"),
    (re.compile(r"\bsenior\b", re.IGNORECASE), "senior"),
    (re.compile(r"\bdébutant(?:e)?\b|\bdebutant(?:e)?\b", re.IGNORECASE), "débutant"),
    (re.compile(r"\bstagiaire\b|\bstage\b", re.IGNORECASE), "stage"),
    (re.compile(r"\bbac\s*\+\s*(\d)\b", re.IGNORECASE), None),
    (re.compile(r"\b(\d+)\s*ans?\s+d['’]expérience\b", re.IGNORECASE), None),
]


@dataclass
class ClassificationResult:
    is_relevant: bool
    categorie: str | None = None


@dataclass
class ExtractedFields:
    contact_email: str | None = None
    contact_phone: str | None = None
    experience_level: str | None = None
    titre: str | None = None
    entreprise: str | None = None
    lieu: str | None = None


SEUIL_LONGUEUR_SANS_SIGNAL = 250
MIN_MOTS_CLES_FAIBLES = 3


def classify(texte: str) -> ClassificationResult:
    if not texte:
        return ClassificationResult(is_relevant=False)

    strong_matches = TECH_STRONG_RE.findall(texte)
    weak_distincts = {m.lower() for m in TECH_WEAK_RE.findall(texte)}
    cyber_faibles = {m.lower() for m in CYBER_WEAK_RE.findall(texte)}

    # Un mot-clé faible isolé (ex: "outil informatique" demandé dans une
    # offre de comptable) ne suffit pas : il en faut au moins deux
    # distincts, ou un mot-clé fort (langage, framework, métier tech).
    tech_ok = bool(strong_matches) or len(weak_distincts) >= MIN_MOTS_CLES_FAIBLES
    cyber_ok = bool(CYBER_STRONG_RE.search(texte)) or (
        len(cyber_faibles) >= MIN_MOTS_CLES_CYBER_FAIBLES
    )

    if not cyber_ok and not tech_ok:
        return ClassificationResult(is_relevant=False)

    # Un message long sans aucun signal d'offre d'emploi est un post
    # générique (conseils CV, actualités), pas une offre.
    if len(texte) > SEUIL_LONGUEUR_SANS_SIGNAL and not JOB_SIGNAL_RE.search(texte):
        return ClassificationResult(is_relevant=False)

    if cyber_ok:
        return ClassificationResult(is_relevant=True, categorie="cybersecurite")

    devops_distincts = {m.lower() for m in DEVOPS_RE.findall(texte)}
    if DEVOPS_TITRE_RE.search(texte[:LONGUEUR_ZONE_TITRE]) or len(devops_distincts) >= 2:
        return ClassificationResult(is_relevant=True, categorie="devops")

    return ClassificationResult(is_relevant=True, categorie="tech")


def _extraire_telephone(texte: str) -> str | None:
    """Premier numéro plausible : de 9 à 15 chiffres. Sans ce contrôle, une
    référence d'annonce (« 25-287-09 ») ou une date (« 026-11-30 ») passait
    pour un téléphone."""
    for m in PHONE_RE.finditer(texte):
        numero = m.group(0).strip()
        if 9 <= len(re.sub(r"\D", "", numero)) <= 15:
            return numero
    return None


_NOMBRES_EN_LETTRES = {
    "un": 1, "une": 1, "deux": 2, "trois": 3, "quatre": 4, "cinq": 5,
    "six": 6, "sept": 7, "huit": 8, "neuf": 9, "dix": 10,
}
_ANNEES_RE = re.compile(
    r"\b(\d+|un|une|deux|trois|quatre|cinq|six|sept|huit|neuf|dix)\s*(?:\(\s*\d+\s*\)\s*)?ans?\s+d['’]expérience",
    re.IGNORECASE,
)
_FOURCHETTE_RE = re.compile(
    r"exp[ée]rience\s*:?\s*(?:de\s+)?(\d+)\s*(?:à|a|-)\s*(\d+)\s*ans", re.IGNORECASE
)


def _extraire_experience(texte: str) -> str | None:
    # « Expérience : 2 à 3 ans »
    fourchette = _FOURCHETTE_RE.search(texte)
    if fourchette:
        return f"{fourchette.group(1)} à {fourchette.group(2)} ans d'expérience"

    # « 3 ans d'expérience », « plus de trois (03) ans d'expérience »
    ans_match = _ANNEES_RE.search(texte)
    if ans_match:
        brut = ans_match.group(1).lower()
        nombre = int(brut) if brut.isdigit() else _NOMBRES_EN_LETTRES[brut]
        return f"{nombre} ans d'expérience"

    for pattern, label in EXPERIENCE_PATTERNS:
        if label and pattern.search(texte):
            return label

    return None


def _nettoyer_titre(ligne: str, max_len: int = 200) -> str:
    ligne = ligne.strip()
    ligne = re.sub(r"^[^\w(]+", "", ligne)
    ligne = ligne.strip(" \"'*-–—")

    if len(ligne) <= max_len:
        return ligne

    tronque = ligne[:max_len]
    dernier_espace = tronque.rfind(" ")
    if dernier_espace > 20:
        tronque = tronque[:dernier_espace]
    return tronque.rstrip() + "…"


def extract_fields_by_rules(texte: str) -> ExtractedFields:
    if not texte:
        return ExtractedFields()

    email_match = EMAIL_RE.search(texte)
    # Le point final d'une phrase ne fait pas partie de l'adresse.
    contact_email = email_match.group(0).rstrip(".") if email_match else None

    texte_sans_email = EMAIL_RE.sub("", texte)
    contact_phone = _extraire_telephone(texte_sans_email)

    experience_level = _extraire_experience(texte)

    texte_sans_pin = texte.replace(_PIN_EMOJI, "")
    label_match = LIEU_LABEL_RE.search(texte_sans_pin)
    if label_match:
        lieu = label_match.group(1).strip(" .-–—")
    else:
        pin_match = LIEU_PIN_RE.search(texte)
        lieu = (
            _PREFIXE_LIEU_RE.sub("", pin_match.group(1)).strip(" .-–—")
            if pin_match
            else None
        )

    entreprise_match = ENTREPRISE_RE.search(texte)
    entreprise = None
    if entreprise_match:
        candidat = entreprise_match.group(1).strip()
        if candidat.lower() not in _ENTREPRISE_EXCLUS:
            entreprise = candidat

    lignes = [ligne.strip() for ligne in texte.split("\n") if ligne.strip()]
    titre = _nettoyer_titre(lignes[0]) if lignes else None

    return ExtractedFields(
        contact_email=contact_email,
        contact_phone=contact_phone,
        experience_level=experience_level,
        titre=titre,
        entreprise=entreprise,
        lieu=lieu,
    )
