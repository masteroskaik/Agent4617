
import logging
import os
import sys
import time
from datetime import datetime

import requests
from sqlalchemy.exc import OperationalError
from sqlalchemy.orm import Session

from backend.db.models import FeedItemSeen
from backend.db.session import SessionLocal, engine, init_db
from backend.ingestion.pipeline import SourceMeta, process_message

logger = logging.getLogger(__name__)

SOURCE_NAME = "feed_francetravail"

FRANCE_TRAVAIL_CLIENT_ID = os.getenv("FRANCE_TRAVAIL_CLIENT_ID")
FRANCE_TRAVAIL_CLIENT_SECRET = os.getenv("FRANCE_TRAVAIL_CLIENT_SECRET")

TOKEN_URL = (
    "https://entreprise.francetravail.fr/connexion/oauth2/access_token"
    "?realm=/partenaire"
)
SEARCH_URL = "https://api.francetravail.io/partenaire/offresdemploi/v2/offres/search"

# Mots-clés alignés sur le profil (Flutter, IA/RAG, Python, data).
# Surchargeable sans toucher au code : FRANCE_TRAVAIL_MOTS_CLES="flutter,python,..."
_MOTS_CLES_PAR_DEFAUT = [
    "flutter",
    "développeur mobile",
    "intelligence artificielle",
    "python",
    "data analyst",
    "data engineer",
    "devops",
    "devsecops",
    "cybersécurité",
]
REQUETES_MOTS_CLES = [
    m.strip()
    for m in os.getenv("FRANCE_TRAVAIL_MOTS_CLES", "").split(",")
    if m.strip()
] or _MOTS_CLES_PAR_DEFAUT

MAX_RESULTATS_PAR_REQUETE = 50
MAX_TENTATIVES_BASE = 3


def _avec_reprise(appel, tentatives: int = 3):
    """Rejoue un appel HTTP si le réseau coupe (DNS, timeout) : les coupures
    sont fréquentes sur cette connexion."""
    for essai in range(1, tentatives + 1):
        try:
            return appel()
        except (requests.ConnectionError, requests.Timeout):
            if essai == tentatives:
                raise
            logger.warning("Réseau coupé, nouvelle tentative %s/%s", essai + 1, tentatives)
            time.sleep(3 * essai)


def _get_access_token() -> str | None:
    if not FRANCE_TRAVAIL_CLIENT_ID or not FRANCE_TRAVAIL_CLIENT_SECRET:
        return None

    data = {
        "grant_type": "client_credentials",
        "client_id": FRANCE_TRAVAIL_CLIENT_ID,
        "client_secret": FRANCE_TRAVAIL_CLIENT_SECRET,
        "scope": "api_offresdemploiv2 o2dsoffre",
    }
    headers = {"Content-Type": "application/x-www-form-urlencoded"}

    try:
        response = _avec_reprise(
            lambda: requests.post(TOKEN_URL, data=data, headers=headers, timeout=30)
        )
        response.raise_for_status()
        return response.json()["access_token"]
    except Exception:
        logger.exception("Échec de l'authentification France Travail")
        return None


def _search(headers: dict, mots_cles: str, limite: int) -> list[dict]:
    """Une requête de recherche. L'API répond 204 (sans corps) quand il n'y a
    aucun résultat : ce n'est pas une erreur."""
    params = {"motsCles": mots_cles, "range": f"0-{limite - 1}"}
    response = _avec_reprise(
        lambda: requests.get(SEARCH_URL, headers=headers, params=params, timeout=30)
    )
    if response.status_code == 204:
        return []
    if response.status_code not in (200, 206):
        response.raise_for_status()
    return response.json().get("resultats", [])


def _offre_to_texte(offre: dict) -> str:
    contrat = offre.get("typeContratLibelle", "")
    experience = offre.get("experienceLibelle", "")
    duree = offre.get("dureeTravailLibelle", "")
    parties = [
        offre.get("intitule", ""),
        (offre.get("entreprise") or {}).get("nom", ""),
        (offre.get("lieuTravail") or {}).get("libelle", ""),
        f"Contrat : {contrat}" if contrat else "",
        f"Expérience : {experience}" if experience else "",
        f"Durée du travail : {duree}" if duree else "",
        offre.get("description", ""),
    ]
    contact = offre.get("contact") or {}
    if contact.get("courriel"):
        parties.append(f"Contact : {contact['courriel']}")

    return "\n\n".join(p for p in parties if p)


def _parse_date(valeur: str | None) -> datetime | None:
    try:
        return datetime.fromisoformat(valeur.replace("Z", "+00:00")) if valeur else None
    except ValueError:
        return None


def _offre_to_meta(offre: dict) -> SourceMeta:
    """Champs structurés de France Travail : plus fiables que le texte, et
    c'est le seul endroit où on trouve le lien de l'offre."""
    url_postulation = (offre.get("contact") or {}).get("urlPostulation")
    url_origine = (offre.get("origineOffre") or {}).get("urlOrigine")
    return SourceMeta(
        liens=[u for u in (url_postulation, url_origine) if u],
        source_url=url_origine,
        application_url=url_postulation or url_origine,
        contract_type=offre.get("typeContratLibelle") or offre.get("typeContrat"),
        published_at=_parse_date(offre.get("dateCreation")),
    )


def _already_seen(db: Session, external_id: str) -> bool:
    return (
        db.query(FeedItemSeen)
        .filter(FeedItemSeen.source == SOURCE_NAME, FeedItemSeen.external_id == external_id)
        .first()
        is not None
    )


def _mark_seen(db: Session, external_id: str) -> None:
    db.add(FeedItemSeen(source=SOURCE_NAME, external_id=external_id))
    db.commit()


def _traiter_offre(db: Session, offre: dict) -> dict:
    """process_message avec reprise si la connexion à la base est coupée."""
    for essai in range(1, MAX_TENTATIVES_BASE + 1):
        try:
            return process_message(
                db,
                source=SOURCE_NAME,
                texte=_offre_to_texte(offre),
                meta=_offre_to_meta(offre),
            )
        except OperationalError:
            db.rollback()
            engine.dispose()
            if essai == MAX_TENTATIVES_BASE:
                raise
            logger.warning(
                "Connexion à la base coupée, nouvelle tentative %s/%s",
                essai + 1, MAX_TENTATIVES_BASE,
            )
            time.sleep(3 * essai)


def collect_france_travail() -> dict:
    resultat = {"traites": 0, "pertinents": 0, "erreurs": 0, "deja_vus": 0}

    token = _get_access_token()
    if not token:
        logger.warning(
            "Pas de jeton France Travail (identifiants absents ou invalides, "
            "ou réseau coupé : voir l'erreur plus haut) : collecte feed ignorée."
        )
        return resultat

    db = SessionLocal()

    try:
        for i, mots_cles in enumerate(REQUETES_MOTS_CLES):
            # Le jeton expire au bout d'environ 25 minutes, et une collecte
            # (appels Groq compris) peut durer plus longtemps : on le renouvelle
            # à chaque mot-clé (erreur 401 sinon).
            if i > 0:
                token = _get_access_token() or token
            headers = {"Authorization": f"Bearer {token}"}
            try:
                offres = _search(headers, mots_cles, MAX_RESULTATS_PAR_REQUETE)
            except Exception:
                logger.exception(
                    "Échec de la requête France Travail pour '%s'", mots_cles
                )
                resultat["erreurs"] += 1
                time.sleep(1)
                continue

            for offre in offres:
                external_id = offre.get("id")
                if not external_id:
                    continue

                # Une offre en échec n'arrête ni la requête ni les suivantes :
                # sans rollback, la session resterait inutilisable.
                try:
                    if _already_seen(db, external_id):
                        resultat["deja_vus"] += 1
                        continue

                    result = _traiter_offre(db, offre)
                    _mark_seen(db, external_id)

                    resultat["traites"] += 1
                    if result["statut"] == "pertinent":
                        resultat["pertinents"] += 1
                except Exception:
                    db.rollback()
                    logger.exception(
                        "Échec du traitement de l'offre %s (reprise à la prochaine collecte)",
                        external_id,
                    )
                    resultat["erreurs"] += 1

            time.sleep(1)

    finally:
        db.close()

    return resultat


CHAMPS_A_VERIFIER = {
    "intitule": lambda o: o.get("intitule"),
    "entreprise": lambda o: (o.get("entreprise") or {}).get("nom"),
    "lieu": lambda o: (o.get("lieuTravail") or {}).get("libelle"),
    "type de contrat": lambda o: o.get("typeContratLibelle"),
    "expérience": lambda o: o.get("experienceLibelle"),
    "durée du travail": lambda o: o.get("dureeTravailLibelle"),
    "salaire": lambda o: (o.get("salaire") or {}).get("libelle"),
    "date de création": lambda o: o.get("dateCreation"),
    "e-mail de contact": lambda o: (o.get("contact") or {}).get("courriel"),
    "lien de candidature": lambda o: (o.get("contact") or {}).get("urlPostulation"),
    "lien de l'offre d'origine": lambda o: (o.get("origineOffre") or {}).get("urlOrigine"),
}


def inspect_france_travail(limite: int = 20) -> None:
    """Mode diagnostic : aucune écriture en base, aucun appel Groq. Affiche,
    pour chaque mot-clé, combien d'offres renseignent chaque champ."""
    token = _get_access_token()
    if not token:
        print("Identifiants France Travail absents ou refusés (voir les logs).")
        return

    headers = {"Authorization": f"Bearer {token}"}
    for mots_cles in REQUETES_MOTS_CLES:
        try:
            offres = _search(headers, mots_cles, limite)
        except Exception as exc:
            print(f"\n[{mots_cles}] échec : {exc}")
            continue

        print(f"\n[{mots_cles}] {len(offres)} offre(s)")
        for nom, getter in CHAMPS_A_VERIFIER.items():
            n = sum(1 for o in offres if getter(o))
            print(f"  {nom:<26} {n}/{len(offres)}")
        if offres:
            print(f"  exemple : {offres[0].get('intitule')} — "
                  f"{(offres[0].get('lieuTravail') or {}).get('libelle')}")
        time.sleep(1)


def main():
    logging.basicConfig(level=logging.INFO)

    if "--inspect" in sys.argv:
        inspect_france_travail()
        return

    init_db()

    resultat = collect_france_travail()
    print(
        f"France Travail : {resultat['traites']} offre(s) traitée(s), "
        f"{resultat['pertinents']} pertinente(s), "
        f"{resultat['deja_vus']} déjà vue(s), "
        f"{resultat['erreurs']} erreur(s)"
    )


if __name__ == "__main__":
    main()
