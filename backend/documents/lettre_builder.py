
from datetime import date

from weasyprint import HTML

from backend.documents import profil_candidat as profil

MOIS_FR = [
    "janvier", "février", "mars", "avril", "mai", "juin",
    "juillet", "août", "septembre", "octobre", "novembre", "décembre",
]


def _date_fr(d: date) -> str:
    return f"{d.day} {MOIS_FR[d.month - 1]} {d.year}"


def _accroche(poste: str, entreprise: str, categorie: str) -> str:
    """Premier paragraphe, adapté au type d'offre. Chaque phrase s'appuie sur
    ce que contient profil_candidat.py : rien de plus que ce qui y figure."""
    if categorie == "cybersecurite":
        return f"""
    Titulaire d'une attestation de formation SecNumacadémie (ANSSI) et auteur de la plateforme
    de veille sur les menaces CyberThreat RAG, je vous adresse ma candidature pour le poste
    de {poste} au sein de {entreprise}. Étudiant en Master 1 Intelligence Artificielle,
    j'oriente mon travail vers la sécurité des systèmes, la donnée et l'automatisation, avec
    l'objectif de rejoindre une équipe où ces compétences seront utiles dès mon arrivée.
    """
    if categorie == "devops":
        return f"""
    Je vous adresse ma candidature pour le poste de {poste} au sein de {entreprise}.
    Développeur Flutter avancé, j'assure seul toute la chaîne technique de mes projets, des
    tests automatisés au déploiement (Docker, intégration continue, notions DevSecOps), et
    je souhaite mettre cette rigueur d'exploitation au service d'une équipe qui industrialise
    et fiabilise ses livraisons.
    """
    return f"""
    Actuellement en reconversion vers les métiers de la data, je vous adresse ma candidature
    pour le poste de {poste} au sein de {entreprise}. Développeur Flutter avancé de formation,
    j'ai orienté ces derniers mois mon travail personnel vers la donnée, l'intelligence
    artificielle appliquée et l'automatisation, avec l'objectif de rejoindre une équipe où
    ces compétences transversales seront utiles dès mon arrivée.
    """


def build_lettre_html(
    entreprise: str,
    poste: str,
    projet_phare: dict,
    lieu_offre: str = "",
    categorie: str = "",
    profil_data: dict | None = None,
) -> str:

    aujourdhui = _date_fr(date.today())
    # Adresse de l'entreprise : seulement si l'offre la donne. Écrire la ville du
    # candidat à la place ferait croire que l'entreprise est chez lui.
    lieu_entete = f"<br/>{lieu_offre}" if lieu_offre else ""

    d = profil_data or {}
    if d.get("accroche"):
        ouverture = (
            f"Je vous adresse ma candidature pour le poste de {poste} au sein de "
            f"{entreprise}. {d['accroche']}"
        )
    else:
        ouverture = _accroche(poste, entreprise, categorie)
    atout = d.get("atout") or "cette polyvalence — mobile, backend, données —"

    corps = f"""
    <p>Madame, Monsieur,</p>

    <p>{ouverture}</p>

    <p>
    Le projet qui illustre le mieux cette orientation est <strong>{projet_phare['nom'].split(' — ')[0]}</strong>,
    {projet_phare['pitch']}.
    </p>

    <p>
    Au-delà de ce projet, je conçois et maintiens seul l'ensemble de mes développements,
    des tests automatisés au déploiement, ce qui m'a appris à être rigoureux et autonome
    sur toute la chaîne technique. Je suis convaincu que {atout}
    et cette capacité à apprendre vite seraient un atout pour {entreprise}.
    </p>

    <p>
    Je me tiens à votre disposition pour un entretien au cours duquel je pourrai détailler
    ma démarche et mes réalisations plus en détail.
    </p>

    <p>Dans l'attente de votre retour, je vous prie d'agréer, Madame, Monsieur,
    l'expression de mes salutations distinguées.</p>
    """

    return f"""
    <html><head><meta charset="utf-8"><style>
        @page {{ size: A4; margin: 25mm 22mm; }}
        body {{ font-family: 'Times New Roman', 'DejaVu Serif', serif; font-size: 12pt;
                line-height: 1.5; color: #111; }}
        .entete {{ margin-bottom: 30px; }}
        .entete .nom {{ font-weight: bold; font-size: 13pt; }}
        .entete .ligne {{ font-size: 11pt; }}
        .destinataire {{ margin: 20px 0 30px 0; text-align: right; }}
        .lieu-date {{ text-align: right; margin-bottom: 30px; }}
        .objet {{ font-weight: bold; margin-bottom: 20px; }}
        p {{ margin: 0 0 14px 0; text-align: justify; }}
    </style></head>
    <body>
        <div class="entete">
            <div class="nom">{profil.NOM_COMPLET}</div>
            <div class="ligne">{profil.EMAIL} · {profil.TELEPHONES}</div>
            <div class="ligne">{profil.LOCALISATION}</div>
        </div>

        <div class="destinataire">
            À l'attention du service recrutement<br/>
            {entreprise}{lieu_entete}
        </div>

        <div class="lieu-date">{profil.LOCALISATION.split(',')[0]}, le {aujourdhui}</div>

        <div class="objet">Objet : Candidature au poste de {poste}</div>

        {corps}

        <p style="margin-top:40px;">{profil.NOM_COMPLET}</p>
    </body></html>
    """


def build_lettre_pdf(
    entreprise: str,
    poste: str,
    projet_phare: dict,
    output_path: str,
    lieu_offre: str = "",
    categorie: str = "",
    profil_data: dict | None = None,
) -> str:
    html = build_lettre_html(entreprise, poste, projet_phare, lieu_offre, categorie, profil_data)
    HTML(string=html).write_pdf(output_path)
    return output_path
