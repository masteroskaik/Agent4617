
import io
import logging

from PIL import Image
import pytesseract

logger = logging.getLogger(__name__)

TESSERACT_LANGS = "fra+eng"


def extract_text_from_image(image_bytes: bytes) -> str:
    try:
        image = Image.open(io.BytesIO(image_bytes))
        texte = pytesseract.image_to_string(image, lang=TESSERACT_LANGS)
        return texte.strip()
    except Exception:
        logger.exception("Échec de l'OCR sur l'image fournie")
        return ""
