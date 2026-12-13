"""Recalcule le match_score de toutes les offres déjà en base, sans Groq.

    python -m backend.db.recalculer_scores

À lancer une fois après la mise à jour du score (les anciennes offres gardent
sinon le score inventé par le LLM), et chaque fois que tu modifies les poids
dans backend/processing/scoring.py ou tes compétences."""

import logging

from sqlalchemy.orm import Session

from backend.db.models import JobOffer
from backend.db.session import SessionLocal, init_db
from backend.processing.cleaning import combine_texte_et_ocr
from backend.processing.scoring import calculer_match_score

logger = logging.getLogger(__name__)


def _texte_de(offre: JobOffer) -> str:
    """Le texte d'origine s'il est encore là ; sinon les champs extraits."""
    if offre.message_brut and (offre.message_brut.texte or offre.message_brut.texte_ocr):
        base = combine_texte_et_ocr(offre.message_brut.texte, offre.message_brut.texte_ocr)
    else:
        base = " ".join(
            filter(None, [offre.summary, offre.missions, offre.education_level, offre.work_mode])
        )
    return f"{base}\n{offre.stack_technique or ''}"


def recalculer(db: Session) -> dict:
    total = modifiees = 0
    for offre in db.query(JobOffer).all():
        total += 1
        score = calculer_match_score(
            offre.titre, _texte_de(offre), offre.experience_level, offre.lieu
        ).score
        if offre.match_score != score:
            offre.match_score = score
            modifiees += 1
    db.commit()
    return {"offres": total, "modifiees": modifiees}


def main() -> None:
    logging.basicConfig(level=logging.INFO)
    init_db()
    db = SessionLocal()
    try:
        resultat = recalculer(db)
    finally:
        db.close()
    print(f"{resultat['offres']} offre(s) examinée(s), {resultat['modifiees']} score(s) mis à jour.")


if __name__ == "__main__":
    main()
