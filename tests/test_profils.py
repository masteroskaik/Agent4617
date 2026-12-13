import re
from pathlib import Path

import pytest

from backend.documents.cv_builder import build_cv_html
from backend.documents.generator import OffreDocuments, generate_documents
from backend.documents.lettre_builder import build_lettre_html
from backend.documents.profils import (
    PROFIL_PAR_DEFAUT,
    PROFILS,
    PROJETS,
    choisir_profil,
    projets_du_profil,
)

CLES_PROFIL = {
    "nom", "titre", "presentation", "competences", "certifications", "points_forts",
    "stats", "projets", "accroche", "atout", "mots_cles",
}
CLES_PROJET = {"nom", "periode", "tags", "pitch", "desc", "valide"}


# ------------------------------------------------- intégrité des données
def test_les_quatre_profils_existent_et_sont_complets():
    assert list(PROFILS) == ["ia", "data", "mobile_web", "devops_cyber"]
    for pid, profil in PROFILS.items():
        assert CLES_PROFIL <= set(profil), pid
        assert all(profil[c] for c in CLES_PROFIL), f"champ vide dans {pid}"


def test_chaque_projet_reference_existe_et_est_complet():
    for pid, profil in PROFILS.items():
        for projet_id in profil["projets"]:
            assert projet_id in PROJETS, f"{pid} cite un projet inconnu : {projet_id}"
    for projet_id, projet in PROJETS.items():
        assert CLES_PROJET <= set(projet), projet_id


def test_aucun_profil_n_est_sans_projet_valide():
    for pid in PROFILS:
        assert projets_du_profil(pid, "", maximum=5), f"{pid} n'a aucun projet validé"


def test_pas_de_texte_a_completer_dans_les_donnees():
    interdits = re.compile(r"à confirmer|à compléter|a completer|TODO|xxx", re.IGNORECASE)
    for pid, profil in PROFILS.items():
        for cle in ("titre", "presentation", "accroche", "atout"):
            assert not interdits.search(profil[cle]), f"{pid}.{cle}"
    for projet_id, projet in PROJETS.items():
        for cle in ("nom", "pitch", "desc"):
            assert not interdits.search(projet[cle]), f"{projet_id}.{cle}"


def test_flutter_est_retire_du_profil_ia():
    """Décision de l'utilisatrice : pas de Flutter dans le profil IA/RAG/LLM."""
    p = PROFILS["ia"]
    texte = " ".join(
        [p["titre"], p["presentation"], p["accroche"], p["atout"], *p["points_forts"]]
        + [mot for liste in p["competences"].values() for mot in liste]
    )
    assert "flutter" not in texte.lower()


# ---------------------------------------------------------- choix du profil
@pytest.mark.parametrize(
    "titre, texte, attendu",
    [
        ("DevOps Junior", "Docker, Kubernetes, CI/CD, Linux", "devops_cyber"),
        ("Analyste SOC", "SIEM, sécurité", "devops_cyber"),
        ("Développeur Flutter", "Dart, Firebase, mobile", "mobile_web"),
        ("Développeur web full stack", "React, Node.js", "mobile_web"),
        ("Data Engineer", "SQL, Spark, Airflow, ETL", "data"),
        ("Data Analyst", "Power BI, SQL", "data"),
        ("Ingénieur IA", "RAG, LLM, embeddings", "ia"),
        ("Développeur", "Python", PROFIL_PAR_DEFAUT),
        ("Commercial", "ventes, clients", PROFIL_PAR_DEFAUT),
    ],
)
def test_choix_du_profil_selon_l_offre(titre, texte, attendu):
    assert choisir_profil(titre, texte).id == attendu


def test_un_mot_du_titre_l_emporte_sur_des_mots_du_texte():
    # Le texte parle surtout de données, mais le titre dit « DevOps ».
    texte = "pipelines de données, SQL, ETL, data, pandas, statistiques"
    assert choisir_profil("Ingénieur DevOps", texte).id == "devops_cyber"


def test_forcer_un_profil_et_profil_inconnu():
    assert choisir_profil("Développeur Flutter", "", forcer="data").id == "data"
    with pytest.raises(ValueError, match="Profil inconnu"):
        choisir_profil("x", "y", forcer="inexistant")


def test_un_mot_ne_se_confond_pas_avec_un_autre():
    # « ia » dans « social », « bi » dans « biologie », « soc » dans « société »
    assert choisir_profil("Chargé social", "biologie, société, médiation").id == PROFIL_PAR_DEFAUT
    assert max(choisir_profil("Chargé social", "biologie, société").scores.values()) == 0


# ------------------------------------------------------- projets du profil
def test_jamais_de_projet_non_valide():
    for pid in PROFILS:
        for projet in projets_du_profil(pid, "flutter kinga aquaflow prix data", maximum=10):
            assert projet["valide"] is True


def test_le_projet_phare_du_profil_reste_en_tete_quel_que_soit_le_texte_de_l_offre():
    attendu = {"ia": "CyberThreat", "data": "Agent 4617", "mobile_web": "Algora",
               "devops_cyber": "CyberThreat"}
    textes = ["", "python pipeline data postgresql docker ci", "application mobile flutter firebase qr"]
    for pid, debut in attendu.items():
        for texte in textes:
            assert projets_du_profil(pid, texte)[0]["nom"].startswith(debut), (pid, texte)


def test_l_offre_choisit_les_projets_suivants_par_pertinence(monkeypatch):
    for cle in ("prix_alimentaires", "segmentation"):
        monkeypatch.setitem(PROJETS[cle], "valide", True)
    monkeypatch.setitem(PROFILS["data"], "projets", ["agent4617", "cyberthreat", "prix_alimentaires", "segmentation"])
    # Texte sur le tableau de bord et la prédiction : « Prix alimentaires » passe avant CyberThreat.
    noms = [p["nom"] for p in projets_du_profil("data", "dashboard ia data pipeline", maximum=3)]
    assert noms[0].startswith("Agent 4617") and noms[1].startswith("Prix alimentaires")


def test_un_projet_valide_s_active_en_changeant_un_seul_drapeau(monkeypatch):
    assert not any(p["nom"].startswith("AquaFlow") for p in projets_du_profil("mobile_web", "", maximum=5))
    monkeypatch.setitem(PROJETS["aquaflow"], "valide", True)
    assert any(p["nom"].startswith("AquaFlow") for p in projets_du_profil("mobile_web", "", maximum=5))


# ------------------------------------------------------------ CV et lettre
def _html_cv(pid, texte=""):
    return build_cv_html(projets_du_profil(pid, texte), PROFILS[pid])


def test_le_cv_prend_le_titre_la_presentation_et_les_competences_du_profil():
    for pid, profil in PROFILS.items():
        html = _html_cv(pid)
        assert profil["titre"] in html
        assert profil["presentation"] in html
        assert "reconversion" not in html and "en formation" not in html
        assert profil["certifications"][0] in html
    assert "RAG from scratch" in _html_cv("ia")
    assert "Flutter (avancé)" in _html_cv("mobile_web")


def test_le_cv_du_profil_ia_ne_parle_pas_de_flutter():
    assert "flutter" not in _html_cv("ia").lower().replace("portfolioflutter.vercel.app", "")


def test_la_lettre_reprend_l_accroche_et_l_atout_du_profil():
    projet = projets_du_profil("devops_cyber", "")[0]
    html = build_lettre_html("Acme", "DevOps Junior", projet, categorie="devops",
                             profil_data=PROFILS["devops_cyber"])
    assert PROFILS["devops_cyber"]["accroche"] in html
    assert "poste de DevOps Junior au sein de Acme" in html
    assert "culture du déploiement" in html
    assert "reconversion" not in html and "mobile, backend" not in html


def test_la_lettre_sans_profil_garde_l_ancien_comportement():
    projet = projets_du_profil("ia", "")[0]
    html = build_lettre_html("Acme", "Poste", projet)
    assert "reconversion vers les métiers de la data" in html


# --------------------------------------------------- génération complète
def test_generate_documents_choisit_le_profil_et_l_annonce(tmp_path):
    offre = OffreDocuments(titre="Développeur Flutter", entreprise="Société Générale / SA",
                           texte_complet="Dart, Firebase, application mobile")
    res = generate_documents(offre, str(tmp_path))
    assert res["profil"] == "mobile_web"
    assert res["projets_utilises"][0].startswith("Algora")
    assert Path(res["cv"]).read_bytes().startswith(b"%PDF")
    assert Path(res["cv"]).name == "CV-societe-generale-sa.pdf"


def test_generate_documents_accepte_un_profil_force(tmp_path):
    offre = OffreDocuments(titre="Développeur Flutter", entreprise="Acme", texte_complet="Dart mobile")
    res = generate_documents(offre, str(tmp_path), profil_id="data")
    assert res["profil"] == "data" and res["projets_utilises"][0].startswith("Agent 4617")


def test_la_lettre_n_invente_pas_l_adresse_de_l_entreprise():
    projet = projets_du_profil("ia", "")[0]

    def bloc_destinataire(html):
        return html.split("À l'attention du service recrutement")[1].split("</div>")[0]

    # Sans lieu dans l'offre : pas d'adresse (la ville du candidat n'est pas celle de l'entreprise).
    assert "Fianarantsoa" not in bloc_destinataire(build_lettre_html("Acme", "Poste", projet))
    assert "Lyon" in bloc_destinataire(build_lettre_html("Acme", "Poste", projet, lieu_offre="Lyon"))


# ------------------------------------------- expérience et attestations
def test_chaque_cv_affiche_le_stage_avec_ses_dates():
    for pid in PROFILS:
        html = _html_cv(pid)
        assert "Expérience" in html
        assert "Développeur web &amp; DevOps" in html or "Développeur web & DevOps" in html
        assert "Anosy TV Radiocommunications" in html
        assert "21 août – 21 sept. 2026" in html


def test_le_cv_general_sans_profil_n_a_pas_de_bloc_experience():
    assert "Expérience" not in build_cv_html(projets_du_profil("ia", ""))


def test_l_attestation_orange_est_dans_le_profil_devops_cyber():
    assert "Orange Digital Center" in _html_cv("devops_cyber")
    assert "stage en développement web et DevOps" in PROFILS["devops_cyber"]["presentation"]


def test_le_cv_final_tient_toujours_sur_une_page_meme_avec_tous_les_projets_actifs(monkeypatch):
    """Ce que reçoit le recruteur doit tenir sur une page, quelle que soit la police
    de la machine : sinon le gabarit (hauteur fixe) coupe le bas du CV en silence."""
    from backend.documents.cv_builder import choisir_cv

    for cle in PROJETS:
        monkeypatch.setitem(PROJETS[cle], "valide", True)
    for pid in PROFILS:
        html, niveau, tient = choisir_cv(projets_du_profil(pid, ""), PROFILS[pid])
        assert tient, f"le CV du profil {pid} dépasse une page même condensé"
        assert niveau == 0, f"{pid} : CV condensé (niveau {niveau}) alors que les polices sont intégrées"


def test_le_cv_se_condense_quand_il_est_trop_long_au_lieu_d_etre_coupe():
    from backend.documents.cv_builder import choisir_cv

    texte_long = "Description volontairement détaillée d'un projet. " * 14
    projets = [
        {"nom": f"Projet {n}", "periode": "2026", "tags": [], "pitch": "p", "desc": texte_long, "valide": True}
        for n in (1, 2)
    ]
    html, niveau, tient = choisir_cv(projets, PROFILS["ia"])
    assert tient and niveau >= 1
    if niveau >= 1:
        assert "Points forts" not in html


def test_un_cv_impossible_a_faire_tenir_est_signale_et_non_cache():
    from backend.documents.cv_builder import NIVEAU_MAX, choisir_cv

    enorme = [{"nom": "X", "periode": "2026", "tags": [], "pitch": "p", "desc": "mot " * 700, "valide": True}]
    _, niveau, tient = choisir_cv(enorme, PROFILS["ia"])
    assert tient is False and niveau == NIVEAU_MAX


def test_generate_documents_remonte_le_niveau_de_condensation(tmp_path):
    offre = OffreDocuments(titre="DevOps Junior", entreprise="Acme", texte_complet="docker ci/cd")
    assert generate_documents(offre, str(tmp_path))["cv_condense"] == 0


def test_les_polices_du_cv_sont_integrees_au_projet():
    from weasyprint import HTML
    from weasyprint.text.fonts import FontConfiguration

    from backend.documents.cv_builder import CSS_POLICES, DOSSIER_POLICES

    for fichier in ("Carlito-Regular.ttf", "Carlito-Bold.ttf", "Carlito-Italic.ttf",
                    "Carlito-BoldItalic.ttf", "DejaVuSerif-Bold.ttf",
                    "LICENSE-Carlito.txt", "LICENSE-DejaVu.txt"):
        assert (DOSSIER_POLICES / fichier).is_file(), fichier
    # Avec UNIQUEMENT l'alias, le PDF embarque la police du projet, pas celle du système.
    import tempfile

    html = f"<style>{CSS_POLICES} body {{ font-family: 'CarlitoEmbarque', monospace; }}</style><p>Texte</p>"
    pdf = tempfile.mkdtemp() + "/t.pdf"
    # PDF non compressé : les noms de polices y sont lisibles sans outil externe.
    HTML(string=html).write_pdf(pdf, font_config=FontConfiguration(), uncompressed_pdf=True)
    assert b"CarlitoEmbarque" in open(pdf, "rb").read()


def test_le_css_du_cv_est_valide_sans_regle_ignoree(caplog):
    """Régression : un « # noqa » dans la feuille de style faisait ignorer .proj-item."""
    import logging

    from weasyprint import HTML

    html = _html_cv("ia")
    assert "noqa" not in html
    with caplog.at_level(logging.WARNING, logger="weasyprint"):
        HTML(string=html).render()
    assert not [r for r in caplog.records if "selector" in r.getMessage().lower()]


# ------------------------------------------------ formation (parcours OCC)
def test_le_parcours_occ_n_apparait_que_dans_le_profil_devops_cyber():
    for pid in PROFILS:
        html = _html_cv(pid)
        assert "Mention Intelligence Artificielle" in html
        avec = "Objets connectés et cybersécurité (OCC)" in html
        assert avec == (pid == "devops_cyber"), pid


def test_aucun_texte_des_autres_profils_ne_cite_le_parcours():
    for pid, profil in PROFILS.items():
        if pid == "devops_cyber":
            continue
        texte = " ".join(str(profil[c]) for c in ("presentation", "accroche", "atout", "titre", "formation"))
        assert "OCC" not in texte and "Objets connectés" not in texte, pid
        assert "parcours" not in texte.lower(), pid


def test_le_message_cite_le_parcours_seulement_pour_le_profil_devops_cyber():
    from backend.documents.message import generer_message
    from backend.documents.profils import texte_formation

    for pid in PROFILS:
        m = generer_message("Poste", "Acme", "Agent 4617", texte_formation(pid))
        assert "Master 1 Intelligence Artificielle" in m["corps"]
        assert ("parcours Objets connectés et cybersécurité" in m["corps"]) == (pid == "devops_cyber")


def test_les_donnees_personnelles_des_attestations_ne_sont_pas_dans_les_cv():
    """Date et lieu de naissance, numéro de certificat : jamais sur un CV."""
    for pid in PROFILS:
        html = _html_cv(pid)
        for interdit in ("Ambalavao", "2001", "2607100146", "NIF", "RAZANAJATOVO"):
            assert interdit not in html, (pid, interdit)


# ------------------------------------------ mise en page : barre sombre, sections
def test_aucune_fonction_dupliquee_dans_le_gabarit_du_cv():
    """Régression : une fonction définie deux fois laissait l'ancienne version l'emporter."""
    import ast

    from backend.documents import cv_builder

    noms = [n.name for n in ast.parse(Path(cv_builder.__file__).read_text(encoding="utf-8")).body
            if isinstance(n, ast.FunctionDef)]
    assert len(noms) == len(set(noms))


def test_la_barre_sombre_contient_langues_chiffres_interets_et_portfolio():
    for pid in PROFILS:
        html = _html_cv(pid)
        for attendu in ("Malagasy", "Langue maternelle", "DELF B2", "Intermédiaire", "Chiffres clés",
                        "Centres d'intérêt", "Football", "Musique", "portfolioflutter.vercel.app"):
            assert attendu in html, (pid, attendu)


def test_la_mission_freelance_est_separee_des_projets():
    for pid in PROFILS:
        html = _html_cv(pid)
        freelance = html.split("Freelance</h2>")[1].split("Projets</h2>")[0]
        projets = html.split("Projets</h2>")[1].split("Compétences</h2>")[0]
        assert "AGRO PASS" in freelance and "AGRO PASS" not in projets, pid


def test_algora_est_actif_et_ouvre_les_projets_du_profil_mobile_web():
    projet = projets_du_profil("mobile_web", "")[0]
    assert PROJETS["algora"]["valide"] is True
    assert projet["nom"].startswith("Algora")
    assert "Flutter" in projet["desc"] and "Cloudflare Worker" in projet["desc"] and "JavaScript" in projet["desc"]


def test_le_stage_cite_ses_technologies_dans_tous_les_cv():
    for pid in PROFILS:
        html = _html_cv(pid)
        assert all(mot in html for mot in ("Laravel", "React", "Docker", "CI/CD")), pid


def test_savoir_etre_remplace_points_forts_avec_une_preuve_par_qualite():
    for pid, profil in PROFILS.items():
        html = _html_cv(pid)
        assert "Savoir-être" in html and "Points forts" not in html
        assert all(" — " in ligne for ligne in profil["points_forts"]), pid
