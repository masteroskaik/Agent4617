"""Routes de la candidature manuelle, pour l'interface.

Flux :
  1. POST /candidatures/preparer      annonce (texte et/ou flyer) -> analyse, message, id
  2. GET  /candidatures/{id}/documents  ZIP : CV, lettre, Message.txt, candidature.eml
  3. POST /candidatures/{id}/envoyer    envoi direct par SMTP (optionnel)

Tout est protégé par l'en-tête X-Docs-Password (comme la génération de
documents). Rien n'est écrit en base : les fichiers vivent dans le dossier
temporaire du serveur et sont effacés au bout de 2 heures."""

import json
import logging
import re
import shutil
import smtplib
import tempfile
import time
import uuid
import zipfile
from dataclasses import asdict
from pathlib import Path

from fastapi import APIRouter, Depends, File, Form, Header, HTTPException, Request, UploadFile

from backend.api.audit import domaine, journaliser
from backend.api.securite import verifier_acces
from fastapi.responses import FileResponse
from pydantic import BaseModel

from backend.documents import profil_candidat as profil
from backend.documents.envoi import (
    construire_email,
    envoyer_smtp,
    expediteur_par_defaut,
    smtp_configure,
)
from backend.documents.postuler import analyser_annonce, preparer_candidature
from backend.documents.profils import PROFILS

logger = logging.getLogger(__name__)

RACINE = Path(tempfile.gettempdir()) / "agent4617_candidatures"
DUREE_DE_VIE_SECONDES = 2 * 3600
MAX_IMAGE_OCTETS = 10 * 1024 * 1024
ID_RE = re.compile(r"^[0-9a-f]{32}$")
EMAIL_VALIDE_RE = re.compile(r"^[^@\s,;]+@[^@\s,;]+\.[^@\s,;]+$")


def verifier_mot_de_passe(request: Request, x_docs_password: str = Header(default="")) -> None:
    verifier_acces(request, x_docs_password)


router = APIRouter(
    prefix="/candidatures",
    tags=["candidatures"],
    dependencies=[Depends(verifier_mot_de_passe)],
)


def _nettoyer_anciennes() -> None:
    if not RACINE.exists():
        return
    limite = time.time() - DUREE_DE_VIE_SECONDES
    for dossier in RACINE.iterdir():
        if dossier.is_dir() and dossier.stat().st_mtime < limite:
            shutil.rmtree(dossier, ignore_errors=True)


def _dossier(candidature_id: str) -> Path:
    # L'identifiant est un uuid hexadécimal : aucun chemin ne peut s'y glisser.
    dossier = RACINE / candidature_id
    if not ID_RE.match(candidature_id) or not dossier.is_dir():
        raise HTTPException(status_code=404, detail="Candidature introuvable ou expirée.")
    return dossier


def _pdf(dossier: Path, prefixe: str) -> str:
    trouves = sorted(dossier.glob(f"{prefixe}-*.pdf"))
    if not trouves:
        raise HTTPException(status_code=404, detail="Documents introuvables.")
    return str(trouves[0])


def _adresse_valide(adresse: str | None) -> str | None:
    adresse = (adresse or "").strip()
    return adresse if EMAIL_VALIDE_RE.match(adresse) else None


@router.post("/preparer")
def preparer(
    request: Request,
    texte: str | None = Form(None),
    image: UploadFile | None = File(None),
    titre: str | None = Form(None),
    entreprise: str | None = Form(None),
    destinataire: str | None = Form(None),
    profil: str | None = Form(None),
):
    texte = (texte or "").strip()
    profil = (profil or "").strip() or None
    if profil and profil not in PROFILS:
        raise HTTPException(
            status_code=422, detail=f"Profil inconnu. Choix : {', '.join(PROFILS)}."
        )
    image_bytes = image.file.read(MAX_IMAGE_OCTETS + 1) if image else b""
    if len(image_bytes) > MAX_IMAGE_OCTETS:
        raise HTTPException(status_code=413, detail="Image trop lourde (10 Mo maximum).")
    if not texte and not image_bytes:
        raise HTTPException(status_code=422, detail="Fournir au moins un texte ou une image.")
    if destinataire and destinataire.strip() and not _adresse_valide(destinataire):
        raise HTTPException(status_code=422, detail="Adresse e-mail du destinataire invalide.")

    _nettoyer_anciennes()
    candidature_id = uuid.uuid4().hex
    dossier = RACINE / candidature_id
    dossier.mkdir(parents=True)

    annonce = analyser_annonce(texte or None, image_bytes or None)
    resultat = preparer_candidature(
        annonce,
        str(dossier),
        _adresse_valide(destinataire),
        (titre or "").strip() or None,
        (entreprise or "").strip() or None,
        profil,
    )
    (dossier / "meta.json").write_text(
        json.dumps(
            {
                "destinataire": resultat["destinataire"],
                "objet": resultat["objet"],
                "corps": resultat["corps"],
                "envoyes": [],
            },
            ensure_ascii=False,
        ),
        encoding="utf-8",
    )

    analyse = asdict(annonce)
    analyse.pop("texte_complet")
    journaliser(
        request, "candidature_preparee", candidature_id=candidature_id,
        profil=resultat["profil"], avec_image=bool(image_bytes), longueur_texte=len(texte),
    )
    return {
        "id": candidature_id,
        "analyse": analyse,
        "destinataire": resultat["destinataire"],
        "objet": resultat["objet"],
        "corps": resultat["corps"],
        "projets": resultat["projets"],
        "profil": {"id": resultat["profil"], "nom": resultat["profil_nom"]},
        "cv_condense": resultat["cv_condense"],
        "envoi_direct_disponible": smtp_configure(),
    }


@router.get("/{candidature_id}/documents")
def documents(candidature_id: str, request: Request):
    dossier = _dossier(candidature_id)
    journaliser(request, "candidature_telechargee", candidature_id=candidature_id)
    chemin_zip = dossier / "candidature.zip"
    with zipfile.ZipFile(chemin_zip, "w") as z:
        z.write(_pdf(dossier, "CV"), arcname="CV.pdf")
        z.write(_pdf(dossier, "Lettre"), arcname="Lettre_de_motivation.pdf")
        z.write(dossier / "message.txt", arcname="Message.txt")
        z.write(dossier / "candidature.eml", arcname="candidature.eml")
    return FileResponse(chemin_zip, media_type="application/zip", filename="candidature.zip")


class EnvoiIn(BaseModel):
    destinataire: str | None = None
    objet: str | None = None
    corps: str | None = None


@router.post("/{candidature_id}/envoyer")
def envoyer(candidature_id: str, donnees: EnvoiIn, request: Request):
    dossier = _dossier(candidature_id)
    meta_path = dossier / "meta.json"
    meta = json.loads(meta_path.read_text(encoding="utf-8"))

    destinataire = _adresse_valide(donnees.destinataire or meta["destinataire"])
    if not destinataire:
        raise HTTPException(status_code=422, detail="Destinataire manquant ou invalide.")
    # Un objet ne peut pas contenir de saut de ligne (injection d'en-têtes).
    objet = " ".join((donnees.objet or meta["objet"]).split())
    corps = donnees.corps or meta["corps"]

    if not smtp_configure():
        raise HTTPException(
            status_code=503,
            detail="L'envoi direct n'est pas configuré (SMTP_* dans .env) : "
            "télécharge le ZIP et utilise candidature.eml.",
        )
    if destinataire.lower() in (e.lower() for e in meta["envoyes"]):
        raise HTTPException(status_code=409, detail=f"Déjà envoyé à {destinataire}.")

    message = construire_email(
        expediteur_par_defaut(profil.EMAIL),
        destinataire,
        objet,
        corps,
        [_pdf(dossier, "CV"), _pdf(dossier, "Lettre")],
    )
    try:
        envoyer_smtp(message)
    except (smtplib.SMTPException, OSError):
        logger.exception("Échec de l'envoi SMTP")
        raise HTTPException(
            status_code=502, detail="L'envoi a échoué : vérifie la configuration SMTP."
        )

    meta["envoyes"].append(destinataire)
    meta_path.write_text(json.dumps(meta, ensure_ascii=False), encoding="utf-8")
    journaliser(
        request, "candidature_envoyee", candidature_id=candidature_id,
        destinataire_domaine=domaine(destinataire),
    )
    return {"statut": "envoye", "destinataire": destinataire}
