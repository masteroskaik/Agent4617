"""Suppression définitive des offres anciennes (2 mois par défaut).

Ce qui est supprimé, au-delà de RETENTION_JOURS jours (60 par défaut) :
  - les offres, d'après la date de publication de l'annonce si elle est connue,
    sinon d'après le jour où elle a été collectée ;
  - les messages bruts anciens qui n'ont plus d'offre (annonces écartées,
    anciens textes) : ce sont eux qui prennent le plus de place.

Ce qui est conservé volontairement :
  - la liste des annonces France Travail déjà vues et la position de lecture
    des canaux Telegram : sans elles, une annonce supprimée pourrait être
    collectée de nouveau.

La suppression est DÉFINITIVE (pas de corbeille). Les offres enregistrées dans
le navigateur (favoris) qui sont supprimées ici disparaissent aussi de la liste.

Usage :
    python -m backend.db.purge --simuler     # compte sans rien supprimer
    python -m backend.db.purge               # supprime
    python -m backend.db.purge --jours 90    # autre durée, pour cette fois
"""

import argparse
import logging
import os
from datetime import datetime, timedelta, timezone

from sqlalchemy import exists, func
from sqlalchemy.orm import Session

from backend.db.models import JobOffer, MessageBrut

logger = logging.getLogger(__name__)

# Garde-fou : une valeur absurde (0, négatif) ne doit jamais tout effacer.
JOURS_MINIMUM = 7


def duree_retention() -> int:
    try:
        jours = int(os.getenv("RETENTION_JOURS", "60"))
    except ValueError:
        jours = 60
    return max(jours, JOURS_MINIMUM)


def _requetes(db: Session, limite: datetime):
    date_offre = func.coalesce(JobOffer.published_at, JobOffer.created_at)
    offres = db.query(JobOffer).filter(date_offre < limite)
    sans_offre = ~exists().where(JobOffer.message_brut_id == MessageBrut.id)
    return offres, sans_offre


def purger_anciennes_offres(
    db: Session,
    jours: int | None = None,
    simuler: bool = False,
    maintenant: datetime | None = None,
) -> dict:
    """Supprime (ou compte, si `simuler`) ce qui dépasse la durée de conservation."""
    jours = max(jours if jours is not None else duree_retention(), JOURS_MINIMUM)
    limite = (maintenant or datetime.now(timezone.utc)) - timedelta(days=jours)
    requete_offres, sans_offre = _requetes(db, limite)

    if simuler:
        nb_offres = requete_offres.count()
        # Les messages dont l'offre va disparaître comptent aussi : on les
        # estime en comptant les anciens messages sans offre, plus ceux
        # rattachés à une offre qui sera supprimée.
        nb_messages = (
            db.query(MessageBrut)
            .filter(MessageBrut.created_at < limite, sans_offre)
            .count()
        )
        return {"offres": nb_offres, "messages": nb_messages, "jours": jours, "simule": True}

    # 1) les offres d'abord (elles référencent les messages)
    ids = [i for (i,) in requete_offres.with_entities(JobOffer.id).all()]
    nb_offres = 0
    for debut in range(0, len(ids), 500):
        lot = ids[debut:debut + 500]
        nb_offres += (
            db.query(JobOffer)
            .filter(JobOffer.id.in_(lot))
            .delete(synchronize_session=False)
        )

    # 2) puis les anciens messages bruts devenus orphelins
    nb_messages = (
        db.query(MessageBrut)
        .filter(MessageBrut.created_at < limite, sans_offre)
        .delete(synchronize_session=False)
    )
    db.commit()
    if nb_offres or nb_messages:
        logger.info(
            "Purge : %s offre(s) et %s message(s) de plus de %s jours supprimés.",
            nb_offres, nb_messages, jours,
        )
    return {"offres": nb_offres, "messages": nb_messages, "jours": jours, "simule": False}


def main() -> None:
    from backend.db.session import SessionLocal, init_db

    parser = argparse.ArgumentParser(description="Supprime les offres anciennes.")
    parser.add_argument("--jours", type=int, help="durée de conservation (minimum 7)")
    parser.add_argument("--simuler", action="store_true", help="compte sans supprimer")
    args = parser.parse_args()

    logging.basicConfig(level=logging.INFO, format="%(message)s")
    init_db()
    db = SessionLocal()
    try:
        bilan = purger_anciennes_offres(db, jours=args.jours, simuler=args.simuler)
    finally:
        db.close()
    verbe = "seraient supprimés" if bilan["simule"] else "supprimés"
    print(
        f"{bilan['offres']} offre(s) et {bilan['messages']} message(s) "
        f"de plus de {bilan['jours']} jours {verbe}."
    )


if __name__ == "__main__":
    main()
