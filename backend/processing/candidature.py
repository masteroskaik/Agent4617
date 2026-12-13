"""Informations pour postuler sans rouvrir le message d'origine : lien de
candidature, WhatsApp, date limite, durée, type de contrat.

Fonctions pures, appelées par le pipeline sur le texte BRUT (avant clean_text,
qui retire les URLs)."""

import re
from datetime import date, timedelta
from urllib.parse import urlparse

from backend.processing.cleaning import normalize_unicode

# ---------------------------------------------------------------- liens

_URL_RE = re.compile(r"https?://[^\s<>\[\]()\"']+", re.IGNORECASE)
_BARE_URL_RE = re.compile(
    r"(?<![@\w/.])(?:www\.[^\s<>\[\]()\"']+"
    r"|(?:bit\.ly|forms\.gle|tinyurl\.com|linktr\.ee|cutt\.ly|lnkd\.in|forms\.office\.com)"
    r"/[^\s<>\[\]()\"']+)",
    re.IGNORECASE,
)
_PONCTUATION_FINALE = ".,;:!?»”’)"

# Liens de canal, de contact ou de réseau social : jamais un lien de candidature
# (les annonces recopiées de Facebook ou Telegram traînent des liens de hashtags
# et de chaînes ; « #Emploi » ressemblerait sinon à un lien de candidature).
_HOTES_EXCLUS = (
    "t.me", "telegram.me", "telegram.org", "telegram.dog", "wa.me", "whatsapp.com",
    "facebook.com", "fb.com", "fb.me", "instagram.com", "tiktok.com",
    "twitter.com", "x.com", "youtube.com", "youtu.be",
)
_INDICE_CANDIDATURE_RE = re.compile(
    r"postul|candidat|apply|recrut|career|carri|job|emploi|forms|typeform|offre",
    re.IGNORECASE,
)


def extract_urls(*textes: str | None) -> list[str]:
    """Toutes les URLs des textes, dans l'ordre d'apparition, sans doublon."""
    urls: list[str] = []
    vues: set[str] = set()
    for texte in textes:
        if not texte:
            continue
        texte = normalize_unicode(texte)
        trouvees = [(m.start(), m.group(0)) for m in _URL_RE.finditer(texte)]
        trouvees += [(m.start(), "https://" + m.group(0)) for m in _BARE_URL_RE.finditer(texte)]
        for _, url in sorted(trouvees):
            url = url.rstrip(_PONCTUATION_FINALE)
            cle = url.lower().rstrip("/")
            if len(url) > 8 and cle not in vues:
                vues.add(cle)
                urls.append(url)
    return urls


def _hote(url: str) -> str:
    return urlparse(url).netloc.lower().removeprefix("www.")


def _est_exclu(url: str) -> bool:
    hote = _hote(url)
    return any(hote == h or hote.endswith("." + h) for h in _HOTES_EXCLUS)


def choose_application_url(urls: list[str]) -> str | None:
    """Le lien qui ressemble le plus à une candidature, sinon le premier lien
    qui n'est ni Telegram ni WhatsApp."""
    candidats = [u for u in urls if not _est_exclu(u)]
    if not candidats:
        return None
    return min(
        enumerate(candidats),
        key=lambda iu: (not _INDICE_CANDIDATURE_RE.search(iu[1]), iu[0]),
    )[1]


# ------------------------------------------------------------- WhatsApp

_WA_URL_RE = re.compile(
    r"(?:wa\.me/|whatsapp\.com/send\?(?:[^\s]*&)?phone=)\+?(\d{8,15})", re.IGNORECASE
)
_WA_TEXTE_RE = re.compile(
    r"whats?\s?app[^\d+\n]{0,25}(\+?\d[\d \t.\-]{7,18}\d)", re.IGNORECASE
)


def extract_whatsapp(urls: list[str], texte: str | None) -> str | None:
    for url in urls:
        m = _WA_URL_RE.search(url)
        if m:
            chiffres = m.group(1)
            return chiffres if chiffres.startswith("0") else "+" + chiffres

    if texte:
        m = _WA_TEXTE_RE.search(normalize_unicode(texte))
        if m:
            numero = re.sub(r"[ \t.\-]", "", m.group(1))
            if 9 <= len(numero.lstrip("+")) <= 15:
                return numero
    return None


# ---------------------------------------------------------- date limite

_MOIS = {
    "janvier": 1, "février": 2, "fevrier": 2, "mars": 3, "avril": 4, "mai": 5,
    "juin": 6, "juillet": 7, "août": 8, "aout": 8, "septembre": 9,
    "octobre": 10, "novembre": 11, "décembre": 12, "decembre": 12,
}
_MOIS_RE = "|".join(_MOIS)
_DECLENCHEUR = (
    r"(?:date\s+limite"
    r"|limite\s+(?:de|des)\s+(?:d[ée]p[ôo]t|candidatures?|r[ée]ception|inscriptions?)"
    r"|avant\s+le|jusqu['’]au|au\s+plus\s+tard(?:\s+le)?|cl[ôo]ture|d[ée]lai"
    r"|deadline|dernier\s+d[ée]lai)"
)
_DATE_NUM = r"(\d{1,2})[/\-.](\d{1,2})[/\-.](\d{4})"
_DATE_LIT = rf"(\d{{1,2}})(?:er)?\s+({_MOIS_RE})(?:\s+(\d{{4}}))?"
_DEADLINE_RE = re.compile(
    rf"{_DECLENCHEUR}[^\n\d]{{0,40}}?(?:{_DATE_NUM}|{_DATE_LIT})", re.IGNORECASE
)


def extract_deadline(texte: str | None, today: date | None = None) -> str | None:
    """Date limite au format ISO (AAAA-MM-JJ), ou None. Sans année dans le
    texte, on prend la prochaine occurrence de la date."""
    if not texte:
        return None
    today = today or date.today()
    m = _DEADLINE_RE.search(normalize_unicode(texte))
    if not m:
        return None

    g = m.groups()
    try:
        if g[0]:
            jour, mois, annee = int(g[0]), int(g[1]), int(g[2])
        else:
            jour, mois = int(g[3]), _MOIS[g[4].lower()]
            annee = int(g[5]) if g[5] else today.year
            if not g[5] and date(annee, mois, jour) < today - timedelta(days=180):
                annee += 1
        return date(annee, mois, jour).isoformat()
    except ValueError:
        return None


# ---------------------------------------------------- durée et contrat

_UNITE = r"(mois|semaines?|ans?)"
_NOMBRE = r"(\d{1,2}(?:\s*(?:à|a|–|-)\s*\d{1,2})?)"
_DUREE_LABEL_RE = re.compile(
    rf"dur[ée]e(?:\s+(?:du|de\s+la)\s+(?:stage|contrat|mission|formation))?"
    rf"\s*[:\-–]?\s*(?:de\s+)?{_NOMBRE}\s*{_UNITE}\b",
    re.IGNORECASE,
)
_DUREE_TYPE_RE = re.compile(
    rf"\b(?:stage|cdd|contrat|mission|alternance)\s+(?:de|d['’])\s*{_NOMBRE}\s*{_UNITE}\b",
    re.IGNORECASE,
)


def extract_duration(texte: str | None) -> str | None:
    if not texte:
        return None
    texte = normalize_unicode(texte)
    m = _DUREE_LABEL_RE.search(texte) or _DUREE_TYPE_RE.search(texte)
    if not m:
        return None
    nombre = re.sub(r"\s*(?:à|a|–|-)\s*", "-", m.group(1))
    return f"{nombre} {m.group(2).lower()}"


_TYPES_CONTRAT = [
    ("Alternance", re.compile(r"\b(?:alternance|apprentissage)\b", re.IGNORECASE)),
    ("Stage", re.compile(r"\b(?:stage|stagiaire|internship)\b", re.IGNORECASE)),
    ("CDI", re.compile(r"\bcdi\b", re.IGNORECASE)),
    ("CDD", re.compile(r"\bcdd\b", re.IGNORECASE)),
    ("Freelance", re.compile(r"\bfree-?lance\b", re.IGNORECASE)),
]


def extract_contract_type(texte: str | None) -> str | None:
    """« Stage », « CDI », ou « Stage / CDI » si le texte propose les deux."""
    if not texte:
        return None
    trouves = [nom for nom, motif in _TYPES_CONTRAT if motif.search(texte)]
    return " / ".join(trouves) or None
