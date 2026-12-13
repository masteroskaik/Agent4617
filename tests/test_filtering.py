from backend.processing.filtering import classify


def test_classify_detecte_les_mots_cles_tech_habituels():
    assert classify("Recherche développeur Python confirmé").is_relevant
    assert classify("Recherche développeur Python confirmé").categorie == "tech"


def test_classify_detecte_devops():
    r = classify("Recherche un profil DevOps confirmé pour notre infra Kubernetes.")
    assert r.is_relevant
    assert r.categorie == "devops"


def test_classify_detecte_le_vocabulaire_devops_cloud_sre_sans_le_mot_devops():
    """Angle mort identifié : une offre DevOps/Cloud/SRE n'emploie pas
    toujours le mot 'devops' lui-même — elle doit quand même être
    détectée via son vocabulaire propre (CI/CD, SRE, monitoring...)."""
    textes = [
        "Nous cherchons un profil pour maintenir nos pipelines CI/CD et notre infra AWS.",
        "Poste : SRE confirmé, astreintes, monitoring Prometheus/Grafana.",
        "Administration de nos clusters Kubernetes et automatisation Terraform/Ansible.",
    ]
    for texte in textes:
        r = classify(texte)
        assert r.is_relevant, f"aurait dû être détecté comme tech : {texte}"
        # « tech » ou « devops » selon le texte : l'important est qu'il soit détecté.
        assert r.categorie in ("tech", "devops")


def test_classify_detecte_cybersecurite():
    r = classify("Poste de pentester junior, tests d'intrusion réseau.")
    assert r.is_relevant
    assert r.categorie == "cybersecurite"


def test_classify_ecarte_le_hors_sujet():
    r = classify("Vends voiture d'occasion, bon état, prix à négocier.")
    assert not r.is_relevant
    assert r.categorie is None


def test_classify_texte_vide():
    r = classify("")
    assert not r.is_relevant


def test_classify_ecarte_un_message_long_avec_un_seul_mot_cle_isole():
    texte = (
        "Votre CV est votre carte de visite auprès des recruteurs. " * 15
        + "Assurez-vous qu'il reflète fidèlement votre expérience dans le "
        "domaine informatique et votre personnalité. "
        + "Évitez les fautes d'orthographe et de grammaire. " * 10
    )
    r = classify(texte)
    assert not r.is_relevant


def test_classify_accepte_un_message_court_dense_meme_sans_signal_emploi():
    r = classify("Administration de nos clusters Kubernetes et automatisation Terraform/Ansible.")
    assert r.is_relevant
    assert r.categorie == "devops"


def test_extract_fields_recupere_le_lieu_avec_label_explicite():
    from backend.processing.filtering import extract_fields_by_rules

    texte = "Poste de développeur. 📍 Lieu : Nanterre, Île-de-France"
    champs = extract_fields_by_rules(texte)
    assert champs.lieu == "Nanterre, Île-de-France"


def test_extract_fields_telephone_ignore_les_identifiants_dans_une_url():
    from backend.processing.filtering import extract_fields_by_rules

    texte = (
        "Profil LinkedIn : https://www.linkedin.com/in/mariane-amoussou-45101962/"
    )
    champs = extract_fields_by_rules(texte)
    assert champs.contact_phone is None


def test_extract_fields_telephone_reel_avec_separateurs_est_detecte():
    from backend.processing.filtering import extract_fields_by_rules

    champs = extract_fields_by_rules("Contact : +261.32.61.133.45")
    assert champs.contact_phone == "+261.32.61.133.45"


def test_extract_fields_entreprise_exclut_les_pronoms_generiques():
    from backend.processing.filtering import extract_fields_by_rules

    champs = extract_fields_by_rules("Nous recrutons un(e) développeur full stack.")
    assert champs.entreprise is None


def test_extract_fields_entreprise_detecte_le_motif_nom_recrute():
    from backend.processing.filtering import extract_fields_by_rules

    champs = extract_fields_by_rules("KERENE ATLANTIC recrute un(e) stagiaire commercial(e).")
    assert champs.entreprise == "KERENE ATLANTIC"


def test_classify_ecarte_une_offre_non_tech_qui_demande_l_outil_informatique():
    texte = (
        "Poste : STAGIAIRE COMPTABLE. Profil : BAC+2 en finance. "
        "Maîtrise de l'outil informatique (Excel, Word). Candidature par mail."
    )
    assert not classify(texte).is_relevant


def test_classify_accepte_le_reseau_informatique_comme_mot_cle_fort():
    texte = "Assistant réseau informatique et télécommunication. Stage à Abidjan."
    r = classify(texte)
    assert r.is_relevant and r.categorie == "tech"


def test_classify_ecarte_un_message_long_sans_signal_d_offre():
    texte = "Conseils pour votre CV : python, java et sql ne suffisent pas. " * 10
    assert not classify(texte).is_relevant


def test_extract_fields_entreprise_ignore_cote_d_ivoire():
    from backend.processing.filtering import extract_fields_by_rules

    champs = extract_fields_by_rules(
        "Action contre la Faim Côte d'Ivoire recrute des stagiaires."
    )
    assert champs.entreprise != "Ivoire"


def test_extract_fields_experience_ne_confond_pas_diplome_et_experience():
    from backend.processing.filtering import extract_fields_by_rules

    assert extract_fields_by_rules("Poste : COMPTABLE. Niveau Bac+2.").experience_level is None
    champs = extract_fields_by_rules("Recherche développeur avec 3 ans d'expérience.")
    assert champs.experience_level == "3 ans d'expérience"


def test_classify_ecarte_logiciel_et_informatique_dans_une_offre_de_comptable():
    texte = (
        "Poste : ASSISTANT COMPTABLE. Stage. Utiliser le logiciel SAGE, "
        "maîtrise de l'outil informatique Word et Excel. Profil recherché : BAC+2."
    )
    assert not classify(texte).is_relevant


def test_classify_ecarte_reseaux_sociaux_et_developpement_commercial():
    texte = (
        "Poste : ASSISTANTE DE DIRECTION. Gestion des réseaux sociaux, "
        "développement du portefeuille, maîtrise de l'outil informatique. "
        "Profil recherché."
    )
    assert not classify(texte).is_relevant


def test_classify_reconnait_cyber_securite_en_deux_mots():
    r = classify("Poste : STAGIAIRE EN CYBER SECURITE. Profil recherché : BAC+3.")
    assert r.is_relevant and r.categorie == "cybersecurite"


def test_extract_fields_lieu_retire_le_prefixe_lieux():
    from backend.processing.filtering import extract_fields_by_rules

    champs = extract_fields_by_rules("📍 Lieux : région ANDROY et région ANOSY")
    assert champs.lieu == "région ANDROY et région ANOSY"


def test_classify_ecarte_le_flyer_animatrices_avec_smartphone_android():
    texte = (
        "LCS recrute des animatrices. Profil recherché : Possède un smartphone "
        "Android version 6 ou plus. Envoyer CV et lettre de motivation."
    )
    assert not classify(texte).is_relevant


def test_classify_garde_un_developpeur_android():
    assert classify("Recrute développeur Android confirmé").is_relevant


def test_extract_fields_email_sans_point_final():
    from backend.processing.filtering import extract_fields_by_rules

    champs = extract_fields_by_rules("Envoyez votre CV à rh.assistante@lcs.mg.")
    assert champs.contact_email == "rh.assistante@lcs.mg"


def test_telephone_ignore_une_reference_d_annonce():
    from backend.processing.filtering import extract_fields_by_rules

    assert extract_fields_by_rules("Réf. 25-287-09, poste à Lyon").contact_phone is None
    assert extract_fields_by_rules("Date limite 2026-11-30").contact_phone is None


def test_telephone_garde_le_premier_numero_plausible():
    from backend.processing.filtering import extract_fields_by_rules

    champs = extract_fields_by_rules("Réf. 25-287-09. Appelez le 034 12 345 67")
    assert champs.contact_phone == "034 12 345 67"
    champs = extract_fields_by_rules("Tel : +261 34 12 345 67")
    assert champs.contact_phone == "+261 34 12 345 67"


# --- DevOps, DevSecOps, cybersécurité -------------------------------------

def test_devsecops_est_reconnu_et_range_en_cybersecurite():
    r = classify("Nous recrutons un ingénieur DevSecOps à Paris, CDI.")
    assert r.is_relevant and r.categorie == "cybersecurite"


def test_devops_dans_le_titre_donne_la_categorie_devops():
    r = classify("Ingénieur DevOps (H/F)\nRecrute pour mission Kubernetes, Terraform, CI/CD. CDI.")
    assert r.is_relevant and r.categorie == "devops"


def test_outils_devops_seuls_ne_font_pas_un_poste_devops():
    # Un seul mot DevOps, loin du titre : c'est une offre de données.
    texte = (
        "Data Engineer (H/F)\n"
        "Nous recrutons un data engineer pour concevoir des pipelines de données "
        "fiables, assurer la qualité des données et collaborer avec les équipes "
        "métiers au quotidien dans un environnement agile et exigeant. "
        "Vous appliquez les bonnes pratiques DevOps."
    )
    r = classify(texte)
    assert r.is_relevant and r.categorie == "tech"


def test_plusieurs_outils_devops_suffisent_pour_la_categorie():
    texte = (
        "Recrutons un ingénieur pour l'industrialisation : maîtrise de "
        "Kubernetes, Terraform et Ansible demandée. " * 3
    )
    assert classify(texte).categorie == "devops"


def test_analyste_soc_est_cybersecurite():
    r = classify("Recrute analyste SOC junior, CDD de 6 mois.")
    assert r.is_relevant and r.categorie == "cybersecurite"


def test_deux_mots_cyber_faibles_suffisent():
    r = classify("Recrute un analyste pour la supervision SIEM et la gestion du firewall.")
    assert r.is_relevant and r.categorie == "cybersecurite"


def test_un_mot_cyber_faible_dans_une_offre_de_developpement_reste_tech():
    r = classify("Recrute développeur Python : corriger les vulnérabilité remontées par l'audit.")
    assert r.is_relevant and r.categorie == "tech"


def test_un_mot_cyber_faible_hors_informatique_n_est_pas_une_offre_tech():
    assert not classify("Recrute un comptable, contrôle des intrusion de caisse. CDI.").is_relevant


import pytest as _pytest  # noqa: E402


@_pytest.mark.parametrize(
    "texte, attendu",
    [
        ("Plus de trois (03) ans d'expérience dans le domaine commercial", "3 ans d'expérience"),
        ("Minimum 3 ans d'expérience", "3 ans d'expérience"),
        ("Cinq ans d'expérience exigés", "5 ans d'expérience"),
        ("Un an d'expérience souhaité", "1 ans d'expérience"),
        ("Expérience : 2 à 3 ans", "2 à 3 ans d'expérience"),
        ("Débutant accepté", "débutant"),
        ("Aucune précision", None),
    ],
)
def test_experience_formes_ecrites(texte, attendu):
    from backend.processing.filtering import extract_fields_by_rules

    assert extract_fields_by_rules(texte).experience_level == attendu
