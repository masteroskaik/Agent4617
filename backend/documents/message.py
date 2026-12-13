"""Message d'accompagnement (objet + corps) à envoyer avec le CV et la lettre.

Texte volontairement déterministe : il ne contient que ce qui figure dans
profil_candidat.py et dans l'offre, jamais une affirmation inventée sur toi."""

from backend.documents import profil_candidat as profil


def generer_message(
    poste: str, entreprise: str, projet_phare_nom: str, formation: str | None = None
) -> dict:
    """`formation` : phrase du profil retenu (voir profils.texte_formation)."""
    nom_projet = projet_phare_nom.split(" — ")[0].strip()
    formation = formation or f"Master 1 Intelligence Artificielle, {profil.FORMATION[0][1]}"

    objet = f"Candidature au poste de {poste} – {profil.NOM_COMPLET}"
    corps = (
        "Madame, Monsieur,\n\n"
        f"Je vous adresse ma candidature pour le poste de {poste} au sein de "
        f"{entreprise}. Vous trouverez ci-joints mon CV et ma lettre de "
        "motivation.\n\n"
        f"Étudiant en {formation}, je développe des applications "
        "mobiles, des backends et des outils d'automatisation. Parmi mes "
        f"réalisations, {nom_projet} est celle qui correspond le mieux à votre "
        "offre.\n\n"
        "Je reste disponible pour un entretien à votre convenance et vous "
        "remercie de l'attention portée à ma candidature.\n\n"
        "Cordialement,\n"
        f"{profil.NOM_COMPLET}\n"
        f"{profil.TELEPHONES}\n"
        f"{profil.EMAIL}\n"
    )
    return {"objet": objet, "corps": corps}
