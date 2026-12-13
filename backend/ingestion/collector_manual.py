
from sqlalchemy.orm import Session

from backend.ingestion.pipeline import process_message


def import_manual(
    db: Session,
    texte: str | None = None,
    image_bytes: bytes | None = None,
) -> dict:
    return process_message(db, source="manuel", texte=texte, image_bytes=image_bytes)
