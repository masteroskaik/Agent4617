"""Candidature manuelle : tu colles une annonce (avec ou sans flyer), l'agent
l'analyse, puis prépare le CV, la lettre, le message d'accompagnement et le
mail prêt à envoyer.

    python -m backend.documents.postuler --presse-papiers
    python -m backend.documents.postuler --texte-fichier annonce.txt --image flyer.jpg
    python -m backend.documents.postuler --presse-papiers --envoyer

Rien n'est enregistré en base : tout reste dans le dossier candidatures/."""

import argparse
import os
import re
import subprocess
import sys
from dataclasses import asdict, dataclass, field
from datetime import date
from pathlib import Path

from backend.documents import profil_candidat as profil
from backend.documents.cv_builder import NIVEAU_MAX
from backend.documents.envoi import (
    construire_email,
    ecrire_eml,
    envoyer_smtp,
    expediteur_par_defaut,
    smtp_configure,
)
from backend.documents.generator import OffreDocuments, _slug, generate_documents
from backend.documents.profils import PROFILS, choisir_profil, texte_formation
from backend.documents.message import generer_message
from backend.processing.candidature import (
    choose_application_url,
    extract_contract_type,
    extract_deadline,
    extract_duration,
    extract_urls,
    extract_whatsapp,
)
from backend.processing.cleaning import combine_texte_et_ocr, normalize_unicode
from backend.processing.filtering import EMAIL_RE, classify, extract_fields_by_rules
from backend.processing.llm_extraction import extract_fields_llm
from backend.processing.ocr import extract_text_from_image
from backend.processing.scoring import calculer_match_score


@dataclass
class AnnonceAnalysee:
    titre: str | None = None
    entreprise: str | None = None
    lieu: str | None = None
    categorie: str = ""
    pertinente: bool = False
    emails: list[str] = field(default_factory=list)
    application_url: str | None = None
    whatsapp: str | None = None
    deadline: str | None = None
    contract_type: str | None = None
    duration: str | None = None
    contact_phone: str | None = None
    experience_level: str | None = None
    # Détails structurés par le LLM : résumé, missions, stack, salaire, diplôme...
    details: dict = field(default_factory=dict)
    # Adéquation avec TON profil (0 à 1) et ce qui l'explique.
    score: float | None = None
    raisons_score: list[str] = field(default_factory=list)
    # Profil de CV retenu pour cette offre et score de chaque profil.
    profil: str = ""
    profil_nom: str = ""
    scores_profils: dict = field(default_factory=dict)
    ocr_vide: bool = False
    texte_complet: str = ""


# Champs extraits par le LLM qui valent d'être montrés. match_score est exclu :
# il est inventé par le modèle et ne tient pas compte de ton profil.
CHAMPS_DETAILS_LLM = (
    "summary", "missions", "stack_technique", "salary",
    "education_level", "work_mode", "soft_skills", "benefits",
)


_VERBE_DEBUT_RE = re.compile(
    r"^(?:(?:offre(?:\s+d['’]emploi)?|poste(?:\s+à\s+pourvoir)?|recrutement)\s*:"
    r"|(?:recrute|recrutons|recherche|cherchons|cherche|embauche)\b)"
    r"\s*(?:(?:un|une|des|du|de la)\s+)?(?P<poste>.+)$",
    re.IGNORECASE,
)
_SOCIETE_VERBE_RE = re.compile(
    r"^(?P<societe>.+?)\s+(?:recrute|recrutons|recherche|cherche|embauche)\s+"
    r"(?:(?:un|une|des|du|de la)\s+)?(?P<poste>.+)$",
    re.IGNORECASE,
)
_LIEU_FIN_RE = re.compile(r"\s+(?:à|chez)\s+.*$", re.IGNORECASE)
# Les annonces Telegram séparent leurs rubriques par des pictogrammes (🏢 📍 📝) ;
# collées sur une seule ligne, tout ce qui suit un pictogramme est une autre rubrique.
_PICTOGRAMME_RE = re.compile("[\U0001F300-\U0001FAFF\u2600-\u27BF\u2B50\u2B55]")
_REFERENCE_RE = re.compile(r"\(\s*r[ée]f(?:[ée]rence)?\s*\.?\s*:?[^)]*\)", re.IGNORECASE)
_SOCIETE_RUBRIQUE_RE = re.compile(
    r"(?:soci[ée]t[ée]|entreprise|employeur|recruteur)\s*:\s*(?P<nom>[^\n]+)", re.IGNORECASE
)


def _avant_pictogramme(texte: str | None) -> str | None:
    if not texte:
        return texte
    return _PICTOGRAMME_RE.split(texte)[0].strip() or None


def nettoyer_poste(titre: str | None, entreprise: str | None = None) -> tuple[str | None, str | None]:
    """« BP SECURITY recrute un ANALYSTE SOC (H/F) » -> (« ANALYSTE SOC (H/F) »,
    « BP SECURITY »). Sans Groq, le titre est la première ligne brute de
    l'annonce ; on en retire le verbe, la société et le lieu."""
    if not titre:
        return titre, entreprise
    titre = _REFERENCE_RE.sub("", _avant_pictogramme(titre) or "").strip()
    if not titre:
        return None, entreprise
    m = _SOCIETE_VERBE_RE.match(titre)
    if m:
        titre, entreprise = m.group("poste"), entreprise or m.group("societe").strip()
    else:
        m = _VERBE_DEBUT_RE.match(titre)
        if m:
            titre = m.group("poste")
    titre = _LIEU_FIN_RE.sub("", titre)
    titre = re.split(r"[,.;]\s", titre + " ")[0]
    return titre.strip(" .:-–")[:90] or None, entreprise


def analyser_annonce(texte: str | None, image_bytes: bytes | None = None) -> AnnonceAnalysee:
    texte_ocr = extract_text_from_image(image_bytes) if image_bytes else None
    texte_complet = combine_texte_et_ocr(texte, texte_ocr)
    brut = normalize_unicode("\n\n".join(p for p in (texte, texte_ocr) if p))

    classification = classify(texte_complet)
    champs_regles = extract_fields_by_rules(texte_complet)
    champs_connus = {k: v for k, v in asdict(champs_regles).items() if k != "entreprise"}
    champs_llm = extract_fields_llm(texte_complet, champs_connus)

    # Toutes les adresses trouvées ; celles du texte du message passent avant
    # celles lues sur le flyer (l'OCR confond « l » et « I »).
    emails: list[str] = []
    for trouve in EMAIL_RE.findall(brut):
        adresse = trouve.rstrip(".")
        if adresse.lower() not in (e.lower() for e in emails):
            emails.append(adresse)

    urls = extract_urls(brut)
    titre, entreprise = nettoyer_poste(
        champs_llm.titre or champs_regles.titre,
        champs_llm.entreprise or champs_regles.entreprise,
    )
    if not entreprise:
        rubrique = _SOCIETE_RUBRIQUE_RE.search(brut)
        if rubrique:
            entreprise = _avant_pictogramme(rubrique.group("nom"))
    lieu = _avant_pictogramme(champs_regles.lieu or champs_llm.lieu)
    if lieu:
        lieu = re.split(r"[.;]\s", lieu + " ")[0].strip(" .;") or None
    details = {k: v for k, v in asdict(champs_llm).items() if k in CHAMPS_DETAILS_LLM and v}
    adequation = calculer_match_score(
        titre,
        f"{texte_complet}\n{details.get('stack_technique', '')}",
        champs_regles.experience_level,
        lieu,
    )
    choix = choisir_profil(titre, f"{texte_complet}\n{details.get('stack_technique', '')}")
    return AnnonceAnalysee(
        titre=titre,
        entreprise=entreprise,
        lieu=lieu,
        contract_type=extract_contract_type(brut),
        duration=extract_duration(brut),
        contact_phone=champs_regles.contact_phone,
        experience_level=champs_regles.experience_level,
        details=details,
        score=adequation.score,
        raisons_score=adequation.raisons,
        profil=choix.id,
        profil_nom=choix.nom,
        scores_profils=choix.scores,
        categorie=classification.categorie or "",
        pertinente=classification.is_relevant,
        emails=emails,
        application_url=choose_application_url(urls),
        whatsapp=extract_whatsapp(urls, brut),
        deadline=extract_deadline(brut),
        ocr_vide=bool(image_bytes) and not texte_ocr,
        texte_complet=texte_complet,
    )


def preparer_candidature(
    annonce: AnnonceAnalysee,
    dossier: str,
    destinataire: str | None = None,
    titre: str | None = None,
    entreprise: str | None = None,
    profil_id: str | None = None,
) -> dict:
    """Écrit dans `dossier` : CV, lettre, message.txt et candidature.eml.
    Le profil est choisi d'après le poste final (donc après tes corrections),
    sauf si `profil_id` est donné."""
    poste = titre or annonce.titre or "Poste"
    societe = entreprise or annonce.entreprise or "votre entreprise"
    destinataire = destinataire or (annonce.emails[0] if annonce.emails else None)

    offre = OffreDocuments(
        titre=poste,
        entreprise=societe,
        categorie=annonce.categorie,
        texte_complet=annonce.texte_complet,
        lieu=annonce.lieu or "",
    )
    docs = generate_documents(offre, dossier, profil_id=profil_id)

    message = generer_message(
        poste, societe, docs["projets_utilises"][0], texte_formation(docs["profil"])
    )
    (Path(dossier) / "message.txt").write_text(
        f"À : {destinataire or '(à renseigner)'}\nObjet : {message['objet']}\n\n{message['corps']}",
        encoding="utf-8",
    )

    email = construire_email(
        expediteur=expediteur_par_defaut(profil.EMAIL),
        destinataire=destinataire,
        objet=message["objet"],
        corps=message["corps"],
        pieces_jointes=[docs["cv"], docs["lettre"]],
    )
    eml = ecrire_eml(email, str(Path(dossier) / "candidature.eml"))

    return {
        "dossier": dossier,
        "cv": docs["cv"],
        "lettre": docs["lettre"],
        "eml": eml,
        "destinataire": destinataire,
        "objet": message["objet"],
        "corps": message["corps"],
        "projets": docs["projets_utilises"],
        "profil": docs["profil"],
        "profil_nom": docs["profil_nom"],
        "cv_condense": docs["cv_condense"],
        "email": email,
    }


# ------------------------------------------------------------------ CLI

def _lire_presse_papiers() -> str:
    resultat = subprocess.run(
        [
            "powershell", "-NoProfile", "-Command",
            "[Console]::OutputEncoding=[Text.Encoding]::UTF8; Get-Clipboard -Raw",
        ],
        capture_output=True,
        check=True,
    )
    return resultat.stdout.decode("utf-8", errors="replace")


def _lire_texte(args) -> str:
    if args.texte_fichier:
        return Path(args.texte_fichier).read_text(encoding="utf-8-sig", errors="replace")
    if args.presse_papiers:
        return _lire_presse_papiers()
    if sys.stdin.isatty():
        print("Colle l'annonce, puis Ctrl+Z et Entrée (Windows) ou Ctrl+D (Linux/Mac) :")
    return sys.stdin.read()


def _demander(question: str, defaut: str | None) -> str | None:
    """Entrée valide la valeur détectée ; sinon on tape la bonne. Sans clavier
    (tests, redirection), on garde la valeur détectée."""
    try:
        reponse = input(f"{question} [{defaut or 'vide'}] : ").strip()
    except EOFError:
        return defaut
    return reponse or defaut


def _parser(argv):
    p = argparse.ArgumentParser(description="Prépare une candidature à partir d'une annonce.")
    p.add_argument("--texte-fichier", help="fichier texte contenant l'annonce")
    p.add_argument("--presse-papiers", action="store_true", help="lire l'annonce copiée")
    p.add_argument("--image", help="flyer de l'annonce (photo ou capture d'écran)")
    p.add_argument("--destinataire", help="adresse e-mail à utiliser à la place de celle détectée")
    p.add_argument("--titre", help="intitulé du poste si la détection est fausse")
    p.add_argument("--entreprise", help="nom de l'entreprise si la détection est fausse")
    p.add_argument("--dossier", default="candidatures", help="dossier de sortie")
    p.add_argument("--envoyer", action="store_true", help="envoyer le mail après confirmation (SMTP)")
    p.add_argument(
        "--profil", choices=list(PROFILS),
        help="forcer un profil de CV (sinon choisi d'après l'offre) : " + ", ".join(PROFILS),
    )
    p.add_argument("--afficher-texte", action="store_true", help="afficher tout le texte lu (annonce + flyer)")
    return p.parse_args(argv)


def main(argv=None) -> int:
    args = _parser(argv)

    texte = _lire_texte(args).strip() if (args.texte_fichier or args.presse_papiers or not args.image) else ""
    image_bytes = Path(args.image).read_bytes() if args.image else None
    if not texte and not image_bytes:
        print("Aucune annonce reçue : fournis un texte et/ou une image.")
        return 1

    annonce = analyser_annonce(texte or None, image_bytes)

    print("\n=== Analyse de l'annonce ===")
    print(f"Poste        : {annonce.titre or 'non détecté'}")
    print(f"Entreprise   : {annonce.entreprise or 'non détectée'}")
    print(f"Lieu         : {annonce.lieu or 'non détecté'}")
    print(f"Catégorie    : {annonce.categorie or '-'}")
    print(f"Profil CV    : {annonce.profil_nom}")
    print(f"Adéquation   : {round((annonce.score or 0) * 100)} % avec ton profil")
    for raison in annonce.raisons_score:
        print(f"               - {raison}")
    print(f"Contrat      : {annonce.contract_type or 'non détecté'}")
    if annonce.duration:
        print(f"Durée        : {annonce.duration}")
    if annonce.experience_level:
        print(f"Expérience   : {annonce.experience_level}")
    print(f"E-mails      : {', '.join(annonce.emails) or 'aucun trouvé'}")
    if annonce.contact_phone:
        print(f"Téléphone    : {annonce.contact_phone}")
    if annonce.application_url:
        print(f"Lien         : {annonce.application_url}")
    if annonce.whatsapp:
        print(f"WhatsApp     : {annonce.whatsapp}")
    if annonce.deadline:
        print(f"Date limite  : {annonce.deadline}")
    libelles = (
        ("summary", "Résumé"), ("missions", "Missions"), ("education_level", "Diplôme"),
        ("salary", "Salaire"), ("work_mode", "Mode"), ("stack_technique", "Stack"),
        ("soft_skills", "Qualités"), ("benefits", "Avantages"),
    )
    for cle, libelle in libelles:
        if annonce.details.get(cle):
            print(f"{libelle:<13}: {annonce.details[cle]}")
    if not os.getenv("GROQ_API_KEY"):
        print("⚠ GROQ_API_KEY absente : seules les règles ont lu l'annonce (entreprise, missions, diplôme non extraits).")
    elif not annonce.details:
        print("⚠ Groq n'a rien renvoyé (panne réseau, quota ou annonce trop pauvre) : relance pour réessayer.")
    extrait = " ".join(annonce.texte_complet.split())
    print(f"Texte lu     : {extrait[:200]}{'…' if len(extrait) > 200 else ''}")
    if args.afficher_texte:
        print(f"\n--- Texte complet lu ---\n{annonce.texte_complet}\n--- fin ---")
    if annonce.ocr_vide:
        print("⚠ L'image n'a rien donné à la lecture (Tesseract est-il installé ? image nette ?).")
    if not annonce.pertinente:
        print("⚠ Annonce non reconnue comme offre tech (domaine hors profil ?) : candidature préparée quand même.")
    if not (args.titre or annonce.titre):
        print("⚠ Poste non détecté : ajoute --titre \"Intitulé du poste\".")

    if sys.stdin.isatty():
        print("\nVérifie (Entrée = garder la valeur détectée) :")
        args.titre = args.titre or _demander("Poste", annonce.titre)
        args.entreprise = args.entreprise or _demander("Entreprise", annonce.entreprise)
        if not args.destinataire:
            args.destinataire = _demander(
                "Envoyer à", annonce.emails[0] if annonce.emails else None
            )

    societe = args.entreprise or annonce.entreprise or "offre"
    dossier = str(Path(args.dossier) / f"{date.today().isoformat()}_{_slug(societe)}")
    resultat = preparer_candidature(
        annonce, dossier, args.destinataire, args.titre, args.entreprise, args.profil
    )

    print("\n=== Candidature prête ===")
    print(f"Dossier      : {Path(resultat['dossier']).resolve()}")
    print(f"CV           : {Path(resultat['cv']).name}")
    print(f"Lettre       : {Path(resultat['lettre']).name}")
    print(f"Profil utilisé : {resultat['profil_nom']}")
    if resultat["cv_condense"]:
        print("⚠ CV condensé pour tenir sur une page (police différente ou texte long)."
              if resultat["cv_condense"] <= NIVEAU_MAX
              else "⚠ Le CV dépasse encore une page, même condensé : le bas est coupé.")
    print(f"Projets CV   : {', '.join(resultat['projets'])}")
    print(f"Destinataire : {resultat['destinataire'] or '(aucun e-mail trouvé : renseigne-le avec --destinataire)'}")
    if len(annonce.emails) > 1:
        print(f"Autres e-mails trouvés : {', '.join(annonce.emails[1:])}")
    print(f"\nObjet : {resultat['objet']}\n\n{resultat['corps']}")
    print("Pour envoyer : double-clique candidature.eml (s'ouvre dans ton application mail,")
    print("pièces jointes comprises), ou relance avec --envoyer si le SMTP est configuré.")

    if args.envoyer:
        if not smtp_configure():
            print("\nEnvoi direct impossible : SMTP_HOST, SMTP_USER et SMTP_PASSWORD manquent dans .env.")
            return 2
        if not resultat["destinataire"]:
            print("\nEnvoi impossible : aucun destinataire (utilise --destinataire).")
            return 2
        reponse = input(f"\nEnvoyer à {resultat['destinataire']} avec le CV et la lettre ? (o/n) ")
        if reponse.strip().lower() in ("o", "oui", "y", "yes"):
            envoyer_smtp(resultat["email"])
            print("Message envoyé.")
        else:
            print("Envoi annulé : rien n'a été envoyé.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
