
import asyncio
import logging
from pathlib import Path

from backend.db.session import init_db
from backend.ingestion.collector_feeds import (
    FRANCE_TRAVAIL_CLIENT_ID,
    FRANCE_TRAVAIL_CLIENT_SECRET,
    collect_france_travail,
)
from backend.ingestion.collector_telegram import (
    TELEGRAM_API_HASH,
    TELEGRAM_API_ID,
    collect_all_channels,
)

LOG_DIR = Path(__file__).parent / "logs"
LOG_DIR.mkdir(exist_ok=True)

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
    handlers=[
        logging.FileHandler(LOG_DIR / "ingestion.log", encoding="utf-8"),
        logging.StreamHandler(),
    ],
)
logger = logging.getLogger("ingestion")


def _run_telegram() -> None:
    if not TELEGRAM_API_ID or not TELEGRAM_API_HASH:
        logger.info("Telegram : identifiants absents du .env, étape ignorée.")
        return

    try:
        resultats = asyncio.run(collect_all_channels())
        for r in resultats:
            logger.info(
                "Telegram [%s] : %s traité(s), %s pertinent(s), %s erreur(s)",
                r["channel"], r["traites"], r["pertinents"], r["erreurs"],
            )
    except Exception:
        logger.exception("Échec de la collecte Telegram")


def _run_france_travail() -> None:
    if not FRANCE_TRAVAIL_CLIENT_ID or not FRANCE_TRAVAIL_CLIENT_SECRET:
        logger.info("France Travail : identifiants absents du .env, étape ignorée.")
        return

    try:
        resultat = collect_france_travail()
        logger.info(
            "France Travail : %s traité(s), %s pertinente(s), %s déjà vue(s), %s erreur(s)",
            resultat["traites"], resultat["pertinents"],
            resultat["deja_vus"], resultat["erreurs"],
        )
    except Exception:
        logger.exception("Échec de la collecte France Travail")


def _run_purge() -> None:
    """Supprime les offres de plus de RETENTION_JOURS jours (60 par défaut)."""
    from backend.db.purge import purger_anciennes_offres
    from backend.db.session import SessionLocal

    db = SessionLocal()
    try:
        bilan = purger_anciennes_offres(db)
        logger.info(
            "Purge : %s offre(s) et %s message(s) de plus de %s jours supprimés.",
            bilan["offres"], bilan["messages"], bilan["jours"],
        )
    except Exception:
        logger.exception("Échec de la purge des anciennes offres")
    finally:
        db.close()


def main() -> None:
    logger.info("=== Début de l'ingestion nocturne ===")
    init_db()

    _run_telegram()
    _run_france_travail()
    _run_purge()

    logger.info("=== Fin de l'ingestion nocturne ===")


if __name__ == "__main__":
    main()
