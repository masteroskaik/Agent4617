
import re
import unicodedata
from dataclasses import dataclass
from pathlib import Path

from backend.documents import profil_candidat as profil  # noqa: F401
from backend.documents.profils import PROFILS, choisir_profil, projets_du_profil
from backend.documents.cv_builder import generate_cv_pdf
from backend.documents.lettre_builder import build_lettre_pdf

MAX_PROJETS_CV = 2


@dataclass
class OffreDocuments:
    titre: str
    entreprise: str
    categorie: str = ""
    texte_complet: str = ""
    lieu: str = ""

    @classmethod
    def depuis_job_offer(cls, offre) -> "OffreDocuments":
        morceaux = [offre.summary or ""]
        if offre.message_brut:
            morceaux.append(offre.message_brut.texte or "")
            morceaux.append(offre.message_brut.texte_ocr or "")

        return cls(
            titre=offre.titre or "Poste",
            entreprise=offre.entreprise or "votre entreprise",
            categorie=offre.categorie or "",
            texte_complet=" ".join(morceaux),
            lieu=offre.lieu or "",
        )


def _slug(texte: str) -> str:
    """Nom de fichier sûr : sans accents, sans « / : ? » ni espaces."""
    ascii_ = unicodedata.normalize("NFKD", texte).encode("ascii", "ignore").decode()
    return re.sub(r"[^a-z0-9]+", "-", ascii_.lower()).strip("-")[:40] or "offre"


def selectionner_projets(
    offer: OffreDocuments, max_projets: int = MAX_PROJETS_CV, profil_id: str | None = None
) -> list[dict]:
    """Projets validés du profil retenu pour cette offre, les plus pertinents d'abord."""
    texte = f"{offer.titre} {offer.texte_complet}"
    choix = choisir_profil(offer.titre, offer.texte_complet, forcer=profil_id)
    return projets_du_profil(choix.id, texte, offer.categorie, max_projets)


def generate_documents(
    offer: OffreDocuments, output_dir: str, template: str = "2", profil_id: str | None = None
) -> dict:
    if template != "2":
        raise NotImplementedError(
            "Seul le modèle 2 (Sidebar Ronde Bleu) est branché en génération "
            "automatique pour l'instant. Les modèles 1 et 3 restent disponibles "
            "en génération manuelle (cv-templates)."
        )

    Path(output_dir).mkdir(parents=True, exist_ok=True)

    choix = choisir_profil(offer.titre, offer.texte_complet, forcer=profil_id)
    profil_data = PROFILS[choix.id]
    projets = selectionner_projets(offer, profil_id=choix.id)
    projet_phare = projets[0]

    slug = _slug(offer.entreprise)
    cv_path = str(Path(output_dir) / f"CV-{slug}.pdf")
    lettre_path = str(Path(output_dir) / f"Lettre-{slug}.pdf")

    _, cv_condense = generate_cv_pdf(projets, cv_path, profil_data)
    build_lettre_pdf(
        entreprise=offer.entreprise,
        poste=offer.titre,
        projet_phare=projet_phare,
        output_path=lettre_path,
        lieu_offre=offer.lieu,
        categorie=offer.categorie,
        profil_data=profil_data,
    )

    return {
        "cv": cv_path,
        "lettre": lettre_path,
        "projets_utilises": [p["nom"] for p in projets],
        "profil": choix.id,
        "profil_nom": choix.nom,
        "cv_condense": cv_condense,
    }
