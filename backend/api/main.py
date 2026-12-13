import logging
import os
import tempfile
import zipfile
from contextlib import asynccontextmanager
from datetime import datetime, timedelta, timezone

from fastapi import Depends, FastAPI, File, Form, HTTPException, Query, Request, Response, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from starlette.background import BackgroundTask
from sqlalchemy import func, or_
from sqlalchemy.orm import Session

from backend.api.assistant import router as assistant_router
from backend.api import audit
from backend.api.candidatures import router as candidatures_router
from backend.api.candidatures import verifier_mot_de_passe
from backend.db.models import JobOffer, MessageBrut
from backend.db.session import get_db, init_db
from backend.documents import profil_candidat as profil
from backend.documents.envoi import construire_email, ecrire_eml, expediteur_par_defaut
from backend.documents.generator import OffreDocuments, generate_documents
from backend.documents.message import generer_message
from backend.documents.profils import choisir_profil, texte_formation
from backend.ingestion.collector_manual import import_manual
from backend.api.schemas import ImportEcarteOut, ImportPertinentOut, JobOfferOut


# Une offre plus vieille que ça est considérée comme périmée.
AGE_MAX_OFFRE_JOURS = 45
MAX_IMAGE_OCTETS = 10 * 1024 * 1024


def _purger_au_demarrage() -> None:
    """Supprime les offres de plus de RETENTION_JOURS jours (voir backend/db/purge.py)."""
    from backend.db.purge import purger_anciennes_offres
    from backend.db.session import SessionLocal

    db = SessionLocal()
    try:
        purger_anciennes_offres(db)
    finally:
        db.close()


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Une base momentanément injoignable ne doit pas empêcher le serveur de
    # démarrer : les routes réessaieront la connexion à chaque requête.
    try:
        init_db()
        if os.getenv("PURGE_AU_DEMARRAGE", "1") == "1":
            _purger_au_demarrage()
    except Exception:
        logging.getLogger(__name__).exception(
            "Base injoignable au démarrage (le serveur démarre quand même)."
        )
    yield


# En production (APP_ENV=production) la documentation interactive n'est pas publiée :
# elle décrirait toutes les routes à n'importe quel visiteur.
EN_PRODUCTION = os.getenv("APP_ENV", "").lower() == "production"
app = FastAPI(
    title="Agent 4617 API",
    lifespan=lifespan,
    docs_url=None if EN_PRODUCTION else "/docs",
    redoc_url=None if EN_PRODUCTION else "/redoc",
    openapi_url=None if EN_PRODUCTION else "/openapi.json",
)

audit.configurer()
app.middleware("http")(audit.middleware)

FRONTEND_ORIGIN = os.getenv("FRONTEND_ORIGIN", "*")
app.add_middleware(
    CORSMiddleware,
    allow_origins=[FRONTEND_ORIGIN],
    allow_methods=["GET", "POST", "OPTIONS"],
    allow_headers=["Content-Type", "X-Docs-Password"],
)
if EN_PRODUCTION and FRONTEND_ORIGIN == "*":
    logging.getLogger(__name__).warning(
        "FRONTEND_ORIGIN=* en production : mets l'adresse exacte de ton site."
    )


app.include_router(candidatures_router)
app.include_router(assistant_router)


@app.get("/health")
def health():
    return {"status": "ok"}


@app.post(
    "/offers/import",
    response_model=ImportEcarteOut | ImportPertinentOut,
    # Chaque import déclenche OCR + LLM : même mot de passe que les autres
    # routes coûteuses, pour que personne ne puisse les consommer à ta place.
    dependencies=[Depends(verifier_mot_de_passe)],
)
async def import_offer(
    request: Request,
    texte: str | None = Form(None),
    image: UploadFile | None = File(None),
    db: Session = Depends(get_db),
):
    if not texte and not image:
        raise HTTPException(
            status_code=422,
            detail="Fournir au moins un texte ou une image.",
        )

    image_bytes = None
    if image:
        image_bytes = await image.read(MAX_IMAGE_OCTETS + 1)
        if len(image_bytes) > MAX_IMAGE_OCTETS:
            raise HTTPException(status_code=413, detail="Image trop lourde (10 Mo maximum).")
    if texte and len(texte) > 20_000:
        raise HTTPException(status_code=413, detail="Texte trop long (20 000 caractères maximum).")

    resultat = import_manual(db, texte=texte, image_bytes=image_bytes)
    statut = resultat["statut"] if isinstance(resultat, dict) else getattr(resultat, "statut", None)
    audit.journaliser(
        request, "import_offre", statut=statut,
        avec_image=image_bytes is not None, longueur_texte=len(texte or ""),
    )
    return resultat


# Contrats regroupés : la base garde du texte libre (« CDD - 6 Mois »),
# l'interface propose ces cinq valeurs.
CONTRATS = {
    "cdi": ["cdi"],
    "cdd": ["cdd"],
    "stage": ["stage", "stagiaire", "internship"],
    "alternance": ["alternance", "apprentissage"],
    "freelance": ["freelance", "indépendant", "mission"],
}
MODES_TRAVAIL = {
    "teletravail": ["télétravail", "teletravail", "remote", "à distance"],
    "hybride": ["hybride"],
    "presentiel": ["présentiel", "presentiel", "sur site"],
}


def _contient_un_de(colonne, mots):
    return or_(*[colonne.ilike(f"%{m}%") for m in mots])


def _offres_filtrees(
    db: Session,
    categorie=None,
    actives=False,
    score_min=None,
    q=None,
    lieu=None,
    contrat=None,
    work_mode=None,
    source=None,
):
    query = db.query(JobOffer).filter(JobOffer.is_relevant.is_(True))
    if score_min is not None:
        query = query.filter(JobOffer.match_score >= score_min)
    if categorie:
        query = query.filter(JobOffer.categorie == categorie)
    if q and q.strip():
        for mot in q.split():
            motif = f"%{mot}%"
            query = query.filter(
                or_(
                    JobOffer.titre.ilike(motif),
                    JobOffer.entreprise.ilike(motif),
                    JobOffer.lieu.ilike(motif),
                    JobOffer.stack_technique.ilike(motif),
                    JobOffer.summary.ilike(motif),
                )
            )
    if lieu and lieu.strip():
        query = query.filter(JobOffer.lieu.ilike(f"%{lieu.strip()}%"))
    if contrat:
        if contrat not in CONTRATS:
            raise HTTPException(
                status_code=422, detail=f"Contrat inconnu : {contrat}. Choix : {', '.join(CONTRATS)}"
            )
        query = query.filter(_contient_un_de(JobOffer.contract_type, CONTRATS[contrat]))
    if work_mode:
        if work_mode not in MODES_TRAVAIL:
            raise HTTPException(
                status_code=422,
                detail=f"Mode inconnu : {work_mode}. Choix : {', '.join(MODES_TRAVAIL)}",
            )
        query = query.filter(_contient_un_de(JobOffer.work_mode, MODES_TRAVAIL[work_mode]))
    if source:
        # Noms côté interface -> valeur stockée en base.
        source = {"france_travail": "feed_francetravail"}.get(source, source)
        query = query.join(MessageBrut, JobOffer.message_brut_id == MessageBrut.id).filter(
            MessageBrut.source == source
        )
    if actives:
        # Ni date limite dépassée, ni publiée il y a plus de 45 jours
        # (date de création en base si la date de publication est inconnue).
        maintenant = datetime.now(timezone.utc)
        query = query.filter(
            or_(
                JobOffer.application_deadline.is_(None),
                JobOffer.application_deadline >= maintenant.date().isoformat(),
            ),
            func.coalesce(JobOffer.published_at, JobOffer.created_at)
            >= maintenant - timedelta(days=AGE_MAX_OFFRE_JOURS),
        )
    return query


def _avec_profil_conseille(offre: JobOffer) -> JobOfferOut:
    sortie = JobOfferOut.model_validate(offre)
    texte = " ".join(
        [
            offre.summary or "",
            offre.stack_technique or "",
            offre.message_brut.texte if offre.message_brut and offre.message_brut.texte else "",
            offre.message_brut.texte_ocr if offre.message_brut and offre.message_brut.texte_ocr else "",
        ]
    )
    sortie.profil_conseille = choisir_profil(offre.titre, texte).id
    return sortie


@app.get("/offers", response_model=list[JobOfferOut])
def list_offers(
    response: Response,
    categorie: str | None = None,
    actives: bool = False,
    tri: str = "recent",
    score_min: float | None = None,
    q: str | None = None,
    lieu: str | None = None,
    contrat: str | None = None,
    work_mode: str | None = None,
    source: str | None = None,
    skip: int = Query(0, ge=0, le=100_000),
    limit: int = Query(20, ge=1, le=100),
    db: Session = Depends(get_db),
):
    query = _offres_filtrees(
        db, categorie, actives, score_min, q, lieu, contrat, work_mode, source
    )
    # Nombre total de résultats (pour « 123 offres » et « Charger plus »).
    response.headers["X-Total-Count"] = str(query.count())
    response.headers["Access-Control-Expose-Headers"] = "X-Total-Count"
    if tri == "score":
        # Les meilleures adéquations d'abord, puis les plus récentes.
        ordre = [JobOffer.match_score.desc().nullslast(), JobOffer.id.desc()]
    else:
        ordre = [JobOffer.id.desc()]
    offres = query.order_by(*ordre).offset(skip).limit(limit).all()
    return [_avec_profil_conseille(o) for o in offres]


@app.get("/offers/stats")
def offers_stats(db: Session = Depends(get_db)):
    """Chiffres du bandeau : offres valables, adéquation moyenne, nouvelles (7 jours)."""
    valables = _offres_filtrees(db, actives=True)
    total = valables.count()
    moyenne = valables.with_entities(func.avg(JobOffer.match_score)).scalar()
    meilleure = valables.with_entities(func.max(JobOffer.match_score)).scalar()
    limite = datetime.now(timezone.utc) - timedelta(days=7)
    nouvelles = valables.filter(
        func.coalesce(JobOffer.published_at, JobOffer.created_at) >= limite
    ).count()
    return {
        "offres_valables": total,
        "adequation_moyenne": round(moyenne, 2) if moyenne is not None else None,
        "meilleure_adequation": round(meilleure, 2) if meilleure is not None else None,
        "nouvelles_7_jours": nouvelles,
    }


@app.get("/offers/{offer_id}", response_model=JobOfferOut)
def get_offer(offer_id: int, db: Session = Depends(get_db)):
    offre = (
        db.query(JobOffer)
        .filter(JobOffer.id == offer_id, JobOffer.is_relevant.is_(True))
        .first()
    )
    if not offre:
        raise HTTPException(status_code=404, detail="Offre introuvable")
    return _avec_profil_conseille(offre)


@app.post("/offers/{offer_id}/documents", dependencies=[Depends(verifier_mot_de_passe)])
def generer_documents(
    offer_id: int,
    request: Request,
    template: str = "2",
    db: Session = Depends(get_db),
):
    offre = (
        db.query(JobOffer)
        .filter(JobOffer.id == offer_id, JobOffer.is_relevant.is_(True))
        .first()
    )
    if not offre:
        raise HTTPException(status_code=404, detail="Offre introuvable")

    with tempfile.TemporaryDirectory() as tmp_dir:
        offre_docs = OffreDocuments.depuis_job_offer(offre)
        resultat = generate_documents(offre_docs, tmp_dir, template=template)

        # Message d'accompagnement + mail prêt à envoyer (double-clic sur le .eml).
        message = generer_message(
            offre_docs.titre,
            offre_docs.entreprise,
            resultat["projets_utilises"][0],
            texte_formation(resultat["profil"]),
        )
        message_path = os.path.join(tmp_dir, "message.txt")
        with open(message_path, "w", encoding="utf-8") as f:
            f.write(
                f"À : {offre.contact_email or '(à renseigner)'}\n"
                f"Objet : {message['objet']}\n\n{message['corps']}"
            )
        eml_path = ecrire_eml(
            construire_email(
                expediteur_par_defaut(profil.EMAIL),
                offre.contact_email,
                message["objet"],
                message["corps"],
                [resultat["cv"], resultat["lettre"]],
            ),
            os.path.join(tmp_dir, "candidature.eml"),
        )

        zip_path = os.path.join(tmp_dir, "documents.zip")
        with zipfile.ZipFile(zip_path, "w") as z:
            z.write(resultat["cv"], arcname="CV.pdf")
            z.write(resultat["lettre"], arcname="Lettre_de_motivation.pdf")
            z.write(message_path, arcname="Message.txt")
            z.write(eml_path, arcname="candidature.eml")

        zip_final = tempfile.NamedTemporaryFile(delete=False, suffix=".zip")
        with open(zip_path, "rb") as src:
            zip_final.write(src.read())
        zip_final.close()

    audit.journaliser(
        request, "documents_generes", offre_id=offer_id, profil=resultat["profil"],
    )
    return FileResponse(
        zip_final.name,
        # Le fichier temporaire est effacé une fois envoyé (sinon le disque se remplit).
        background=BackgroundTask(os.remove, zip_final.name),
        media_type="application/zip",
        filename=f"candidature-{offre.entreprise or offer_id}.zip",
    )
