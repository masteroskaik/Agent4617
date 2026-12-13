
from dataclasses import asdict, dataclass, field
from datetime import datetime

from sqlalchemy.orm import Session

from backend.db.models import MessageBrut, JobOffer
from backend.processing.candidature import (
    choose_application_url,
    extract_contract_type,
    extract_deadline,
    extract_duration,
    extract_urls,
    extract_whatsapp,
)
from backend.processing.cleaning import combine_texte_et_ocr, normalize_unicode
from backend.processing.scoring import calculer_match_score
from backend.processing.filtering import classify, extract_fields_by_rules
from backend.processing.llm_extraction import extract_fields_llm
from backend.processing.ocr import extract_text_from_image


@dataclass
class SourceMeta:
    """Ce que la source connaît mieux que le texte : liens cachés derrière un
    texte (Telegram), lien du message d'origine, date de publication, champs
    structurés d'un feed (France Travail)."""

    liens: list[str] = field(default_factory=list)
    source_url: str | None = None
    published_at: datetime | None = None
    application_url: str | None = None
    contract_type: str | None = None


def _clip(valeurs: dict) -> dict:
    """Coupe chaque texte à la taille de sa colonne. Groq renvoie parfois un
    niveau d'études ou un salaire plus long que le VARCHAR de la base : sans
    ça, PostgreSQL refuse l'insertion et l'offre est perdue."""
    for colonne in JobOffer.__table__.columns:
        valeur = valeurs.get(colonne.name)
        longueur = getattr(colonne.type, "length", None)
        if isinstance(valeur, str) and longueur and len(valeur) > longueur:
            valeurs[colonne.name] = valeur[: longueur - 1].rstrip() + "…"
    return valeurs


def process_message(
    db: Session,
    source: str,
    texte: str | None = None,
    image_bytes: bytes | None = None,
    meta: SourceMeta | None = None,
) -> dict:
    texte_ocr = extract_text_from_image(image_bytes) if image_bytes else None

    doublon = (
        db.query(MessageBrut)
        .filter(MessageBrut.texte == texte, MessageBrut.texte_ocr == texte_ocr)
        .first()
        if (texte or texte_ocr)
        else None
    )
    if doublon and (doublon.statut == "ecarte" or doublon.offre is not None):
        return {"statut": "doublon", "message_brut_id": doublon.id}

    if doublon:
        # Traitement interrompu (coupure de la base entre l'enregistrement du
        # message et celui de l'offre) : on le reprend. Sans ça, la nouvelle
        # tentative verrait un « doublon » et l'offre serait perdue.
        message_brut = doublon
    else:
        message_brut = MessageBrut(
            source=source,
            texte=texte,
            texte_ocr=texte_ocr,
            statut="non_traite",
        )
        db.add(message_brut)
        db.commit()
        db.refresh(message_brut)

    meta = meta or SourceMeta()
    texte_complet = combine_texte_et_ocr(texte, texte_ocr)

    # Les URLs, le WhatsApp, la date limite... s'extraient du texte BRUT :
    # clean_text retire les URLs, donc cette étape doit venir avant lui.
    brut = normalize_unicode("\n\n".join(p for p in (texte, texte_ocr) if p))
    liens_source = [u for u in meta.liens if u.lower().startswith(("http://", "https://"))]
    urls = liens_source + [u for u in extract_urls(brut) if u not in liens_source]
    application_url = meta.application_url or choose_application_url(urls)
    contract_type = meta.contract_type or extract_contract_type(brut)

    classification = classify(texte_complet)

    if not classification.is_relevant:
        message_brut.statut = "ecarte"
        db.commit()
        return {"statut": "ecarte", "message_brut_id": message_brut.id}

    message_brut.statut = "pertinent"
    db.commit()

    champs_regles = extract_fields_by_rules(texte_complet)
    champs_connus = {
        k: v for k, v in asdict(champs_regles).items() if k != "entreprise"
    }
    champs_llm = extract_fields_llm(texte_complet, champs_connus)

    titre = champs_llm.titre or champs_regles.titre
    entreprise = champs_llm.entreprise or champs_regles.entreprise
    lieu = champs_regles.lieu or champs_llm.lieu

    valeurs = dict(
        message_brut_id=message_brut.id,
        titre=titre,
        entreprise=entreprise,
        lieu=lieu,
        contact_email=champs_regles.contact_email,
        contact_phone=champs_regles.contact_phone,
        experience_level=champs_regles.experience_level,
        categorie=classification.categorie,
        is_relevant=True,
        salary=champs_llm.salary,
        education_level=champs_llm.education_level,
        work_mode=champs_llm.work_mode,
        soft_skills=champs_llm.soft_skills,
        benefits=champs_llm.benefits,
        summary=champs_llm.summary,
        # Score calculé à partir de TON profil (le « match_score » du LLM était
        # inventé : il ne connaît pas ton profil).
        match_score=calculer_match_score(
            titre,
            f"{texte_complet}\n{champs_llm.stack_technique or ''}",
            champs_regles.experience_level,
            lieu,
        ).score,
        stack_technique=champs_llm.stack_technique,
        missions=champs_llm.missions,
        application_url=application_url,
        source_url=meta.source_url,
        whatsapp=extract_whatsapp(urls, brut),
        contract_type=contract_type[:100] if contract_type else None,
        duration=None if contract_type == "CDI" else extract_duration(brut),
        application_deadline=extract_deadline(brut),
        published_at=meta.published_at,
    )
    offre = JobOffer(**_clip(valeurs))
    db.add(offre)
    db.commit()
    db.refresh(offre)

    return {"statut": "pertinent", "message_brut_id": message_brut.id, "offre": offre}
