from pathlib import Path

import pytest

from backend.documents import profil_candidat as profil
from backend.documents.envoi import (
    construire_email,
    envoyer_smtp,
    expediteur_par_defaut,
    smtp_configure,
)
from backend.documents.lettre_builder import build_lettre_html
from backend.documents.message import generer_message
from backend.documents.postuler import analyser_annonce, main, preparer_candidature

PROJET = profil.PROJETS_POOL[0]

ANNONCE = (
    "Recrute DÉVELOPPEUR PYTHON (H/F) à Antananarivo, CDI.\n"
    "Missions : API FastAPI, base PostgreSQL.\n"
    "Date limite : 30/12/2026. Envoyez votre CV à ʀʜ.ᴀssɪsᴛᴀɴᴛᴇ@ʟᴄs.ᴍɢ. "
    "ou WhatsApp : 034 55 666 77. Postulez : https://forms.gle/abc123"
)


# ---------------------------------------------------------------- profil
def test_le_cv_n_affiche_plus_de_texte_a_completer():
    assert profil.GITHUB == "github.com/masteroskaik"
    assert "compléter" not in profil.GITHUB
    assert profil.PORTFOLIO == "portfolioflutter.vercel.app"


# ---------------------------------------------------------------- message
def test_message_contient_poste_entreprise_et_projet_sans_remplissage():
    m = generer_message("Développeur Flutter", "Acme", PROJET["nom"])
    assert "Développeur Flutter" in m["objet"] and profil.NOM_COMPLET in m["objet"]
    assert "Acme" in m["corps"]
    assert "CyberThreat RAG" in m["corps"]
    assert "Plateforme de Cyber Threat" not in m["corps"]  # nom court uniquement
    assert profil.EMAIL in m["corps"]
    assert "à-compléter" not in m["corps"] and "{" not in m["corps"]


# ----------------------------------------------------------------- lettre
def test_lettre_adaptee_a_la_categorie():
    base = dict(entreprise="Acme", poste="Poste X", projet_phare=PROJET)
    assert "reconversion vers les métiers de la data" in build_lettre_html(**base)
    assert "SecNumacadémie" in build_lettre_html(**base, categorie="cybersecurite")
    devops = build_lettre_html(**base, categorie="devops")
    assert "Docker" in devops and "reconversion" not in devops


# ---------------------------------------------------------------- analyse
def test_analyse_extrait_email_lien_whatsapp_et_date():
    a = analyser_annonce(ANNONCE)
    assert a.pertinente and a.categorie == "tech"
    assert a.emails[0] == "rh.assistante@lcs.mg"
    assert a.application_url == "https://forms.gle/abc123"
    assert a.whatsapp == "0345566677"
    assert a.deadline == "2026-12-30"


def test_analyse_annonce_non_tech_est_signalee_mais_utilisable():
    a = analyser_annonce("Vente de fruits frais au marché. Contact : fruits@marche.mg")
    assert not a.pertinente
    assert a.emails == ["fruits@marche.mg"]


# ------------------------------------------------------------------ envoi
def _pdf(tmp_path, nom):
    chemin = tmp_path / nom
    chemin.write_bytes(b"%PDF-1.4 test")
    return str(chemin)


def test_email_a_les_pieces_jointes_et_le_destinataire(tmp_path):
    msg = construire_email(
        "moi@exemple.mg", "rh@acme.mg", "Candidature – Poste", "Bonjour",
        [_pdf(tmp_path, "CV.pdf"), _pdf(tmp_path, "Lettre.pdf")],
    )
    assert msg["To"] == "rh@acme.mg" and msg["X-Unsent"] == "1"
    noms = [p.get_filename() for p in msg.iter_attachments()]
    assert noms == ["CV.pdf", "Lettre.pdf"]


def test_smtp_non_configure_par_defaut_et_refuse_d_envoyer(tmp_path):
    assert not smtp_configure()
    msg = construire_email("a@b.mg", "c@d.mg", "x", "y", [])
    with pytest.raises(RuntimeError, match="SMTP"):
        envoyer_smtp(msg)


def test_envoi_smtp_utilise_starttls_et_retire_le_marqueur_brouillon(monkeypatch):
    appels = {}

    class FauxSMTP:
        def __init__(self, hote, port, timeout=None):
            appels["serveur"] = (hote, port)

        def __enter__(self):
            return self

        def __exit__(self, *a):
            return False

        def starttls(self):
            appels["tls"] = True

        def login(self, u, p):
            appels["login"] = (u, p)

        def send_message(self, msg):
            appels["msg"] = msg

    monkeypatch.setenv("SMTP_HOST", "smtp.exemple.com")
    monkeypatch.setenv("SMTP_USER", "moi@exemple.com")
    monkeypatch.setenv("SMTP_PASSWORD", "mdp-app")
    monkeypatch.setattr("backend.documents.envoi.smtplib.SMTP", FauxSMTP)

    assert expediteur_par_defaut("profil@x.mg") == "moi@exemple.com"
    msg = construire_email("moi@exemple.com", "rh@acme.mg", "Objet", "Corps", [])
    envoyer_smtp(msg)

    assert appels["serveur"] == ("smtp.exemple.com", 587) and appels["tls"]
    assert appels["login"] == ("moi@exemple.com", "mdp-app")
    assert appels["msg"]["To"] == "rh@acme.mg"
    assert appels["msg"]["X-Unsent"] is None
    assert msg["X-Unsent"] == "1"  # l'original n'est pas modifié


def test_envoi_sans_destinataire_refuse(monkeypatch):
    monkeypatch.setenv("SMTP_HOST", "h")
    monkeypatch.setenv("SMTP_USER", "u")
    monkeypatch.setenv("SMTP_PASSWORD", "p")
    with pytest.raises(RuntimeError, match="destinataire"):
        envoyer_smtp(construire_email("a@b.mg", None, "x", "y", []))


# ------------------------------------------------------- bout en bout (PDF)
def test_preparer_candidature_ecrit_cv_lettre_message_et_eml(tmp_path):
    annonce = analyser_annonce(ANNONCE)
    res = preparer_candidature(annonce, str(tmp_path / "sortie"))

    dossier = Path(res["dossier"])
    assert Path(res["cv"]).read_bytes().startswith(b"%PDF")
    assert Path(res["lettre"]).read_bytes().startswith(b"%PDF")
    assert res["destinataire"] == "rh.assistante@lcs.mg"
    message = (dossier / "message.txt").read_text(encoding="utf-8")
    assert message.startswith("À : rh.assistante@lcs.mg")
    eml = (dossier / "candidature.eml").read_bytes()
    assert b"rh.assistante@lcs.mg" in eml and b"X-Unsent: 1" in eml
    assert eml.count(b"application/pdf") == 2


def test_nom_de_fichier_sans_caracteres_interdits(tmp_path):
    annonce = analyser_annonce(ANNONCE)
    res = preparer_candidature(
        annonce, str(tmp_path / "s"), entreprise='Société Générale / Orly: "SA"'
    )
    nom = Path(res["cv"]).name
    assert nom == "CV-societe-generale-orly-sa.pdf"


def test_cli_prepare_les_fichiers_sans_envoyer(tmp_path, capsys):
    fichier = tmp_path / "annonce.txt"
    fichier.write_text(ANNONCE, encoding="utf-8")
    code = main(["--texte-fichier", str(fichier), "--dossier", str(tmp_path / "c")])
    sortie = capsys.readouterr().out

    assert code == 0
    assert "rh.assistante@lcs.mg" in sortie and "Candidature prête" in sortie
    assert list((tmp_path / "c").glob("*/candidature.eml"))


def test_cli_envoyer_demande_confirmation_et_peut_annuler(tmp_path, monkeypatch, capsys):
    fichier = tmp_path / "annonce.txt"
    fichier.write_text(ANNONCE, encoding="utf-8")
    monkeypatch.setenv("SMTP_HOST", "h")
    monkeypatch.setenv("SMTP_USER", "u")
    monkeypatch.setenv("SMTP_PASSWORD", "p")
    envoye = []
    monkeypatch.setattr("backend.documents.postuler.envoyer_smtp", lambda m: envoye.append(m))
    monkeypatch.setattr("builtins.input", lambda _: "n")

    code = main(["--texte-fichier", str(fichier), "--dossier", str(tmp_path / "c"), "--envoyer"])
    assert code == 0 and envoye == []
    assert "Envoi annulé" in capsys.readouterr().out

    monkeypatch.setattr("builtins.input", lambda _: "o")
    main(["--texte-fichier", str(fichier), "--dossier", str(tmp_path / "c2"), "--envoyer"])
    assert len(envoye) == 1 and envoye[0]["To"] == "rh.assistante@lcs.mg"


def test_cli_envoyer_sans_smtp_n_envoie_rien(tmp_path, capsys):
    fichier = tmp_path / "annonce.txt"
    fichier.write_text(ANNONCE, encoding="utf-8")
    code = main(["--texte-fichier", str(fichier), "--dossier", str(tmp_path / "c"), "--envoyer"])
    assert code == 2
    assert "SMTP_HOST" in capsys.readouterr().out


# ------------------------------------------------------ nettoyage du poste
@pytest.mark.parametrize(
    "brut, entreprise_connue, attendu_poste, attendu_societe",
    [
        ("BP SECURITY recrute un ANALYSTE SOC JUNIOR (H/F)", None, "ANALYSTE SOC JUNIOR (H/F)", "BP SECURITY"),
        ("Recrute DÉVELOPPEUR PYTHON (H/F) à Antananarivo, CDI.", None, "DÉVELOPPEUR PYTHON (H/F)", None),
        ("ACME recrute une Développeuse Flutter", "Acme SA", "Développeuse Flutter", "Acme SA"),
        ("Ingénieur en informatique", None, "Ingénieur en informatique", None),
        ("Développeur Flutter", None, "Développeur Flutter", None),
        ("Offre : Développeur Flutter junior", None, "Développeur Flutter junior", None),
        ("OFFRE D'EMPLOI : DEVOPS JUNIOR", None, "DEVOPS JUNIOR", None),
        ("Poste : Chargé de projet", None, "Chargé de projet", None),
        ("Offre commerciale senior", None, "Offre commerciale senior", None),
    ],
)
def test_nettoyer_poste(brut, entreprise_connue, attendu_poste, attendu_societe):
    from backend.documents.postuler import nettoyer_poste

    assert nettoyer_poste(brut, entreprise_connue) == (attendu_poste, attendu_societe)


def test_analyse_donne_un_poste_exploitable_sans_groq():
    a = analyser_annonce(
        "BP SECURITY recrute un ANALYSTE SOC JUNIOR (H/F)\n"
        "Lieu : Antananarivo. CDD de 6 mois.\n"
        "Envoyer CV à recrutement@bpsecurity.mg"
    )
    assert a.titre == "ANALYSTE SOC JUNIOR (H/F)"
    assert a.entreprise == "BP SECURITY"
    assert a.lieu == "Antananarivo"
    assert a.categorie == "cybersecurite"


# ------------------------------------- annonce Telegram à pictogrammes
RUBRIQUES = (
    "OFFRE D'EMPLOI : CONTROLEUR RÉCEPTIONNISTE (Réf : 029-10/CTRL RECEP MJN/CESA.26)\n"
    "🏢 SOCIÉTÉ : COLIS EXPRESS S.A. MADAGASCAR\n"
    "📍 LIEU : MAHAJANGA\n"
    "📝 TYPE DE CONTRAT : CDI\n"
    "Candidature : lettre et CV à jobs@netinter.ovh"
)


def test_analyse_annonce_a_rubriques_avec_retours_a_la_ligne():
    a = analyser_annonce(RUBRIQUES)
    assert a.titre == "CONTROLEUR RÉCEPTIONNISTE"
    assert a.entreprise == "COLIS EXPRESS S.A. MADAGASCAR"
    assert a.lieu == "MAHAJANGA"
    assert a.emails == ["jobs@netinter.ovh"]
    assert not a.pertinente  # hors profil tech : à signaler, pas à cacher


def test_analyse_la_meme_annonce_collee_sur_une_seule_ligne():
    a = analyser_annonce(" ".join(RUBRIQUES.split("\n")))
    assert a.titre == "CONTROLEUR RÉCEPTIONNISTE"
    assert a.lieu == "MAHAJANGA"
    assert a.emails == ["jobs@netinter.ovh"]


# ------------------------------------------ détails structurés par le LLM
def test_analyse_expose_les_champs_structures_par_le_llm(monkeypatch):
    from backend.processing.llm_extraction import LLMExtractionResult

    monkeypatch.setattr(
        "backend.documents.postuler.extract_fields_llm",
        lambda texte, connus=None: LLMExtractionResult(
            titre="Contrôleur Réceptionniste",
            entreprise="Colis Express S.A. Madagascar",
            summary="Contrôle et expédition des colis.",
            missions="Réceptionner les envois; Établir les accusés de réception",
            salary="À négocier",
            education_level="Baccalauréat",
            match_score=0.9,
        ),
    )
    a = analyser_annonce(RUBRIQUES)
    assert a.titre == "Contrôleur Réceptionniste"
    assert a.contract_type == "CDI"
    assert a.details == {
        "summary": "Contrôle et expédition des colis.",
        "missions": "Réceptionner les envois; Établir les accusés de réception",
        "salary": "À négocier",
        "education_level": "Baccalauréat",
    }
    assert "match_score" not in a.details


def test_analyse_sans_llm_renvoie_des_details_vides_sans_planter():
    a = analyser_annonce(RUBRIQUES)
    assert a.details == {} and a.contract_type == "CDI"


# ------------------------------------------- transparence de l'analyse (CLI)
def _lancer(tmp_path, capsys, extra=()):
    fichier = tmp_path / "annonce.txt"
    fichier.write_text(RUBRIQUES, encoding="utf-8")
    main(["--texte-fichier", str(fichier), "--dossier", str(tmp_path / "c"), *extra])
    return capsys.readouterr().out


def test_cli_affiche_contrat_texte_lu_et_previent_si_groq_est_absent(tmp_path, capsys):
    sortie = _lancer(tmp_path, capsys)
    assert "Contrat      : CDI" in sortie
    assert "Texte lu     : OFFRE D'EMPLOI" in sortie
    assert "GROQ_API_KEY absente" in sortie


def test_cli_affiche_les_details_du_llm(tmp_path, capsys, monkeypatch):
    from backend.processing.llm_extraction import LLMExtractionResult

    monkeypatch.setenv("GROQ_API_KEY", "cle-test")
    monkeypatch.setattr(
        "backend.documents.postuler.extract_fields_llm",
        lambda texte, connus=None: LLMExtractionResult(
            missions="Prospecter; établir les devis", education_level="Licence en commerce"
        ),
    )
    sortie = _lancer(tmp_path, capsys)
    assert "Missions     : Prospecter; établir les devis" in sortie
    assert "Diplôme      : Licence en commerce" in sortie
    assert "GROQ_API_KEY absente" not in sortie and "Groq n'a rien renvoyé" not in sortie


def test_cli_previent_quand_groq_ne_renvoie_rien(tmp_path, capsys, monkeypatch):
    monkeypatch.setenv("GROQ_API_KEY", "cle-test")
    sortie = _lancer(tmp_path, capsys)
    assert "Groq n'a rien renvoyé" in sortie


def test_cli_afficher_texte_montre_tout_ce_qui_a_ete_lu(tmp_path, capsys):
    sortie = _lancer(tmp_path, capsys, ["--afficher-texte"])
    assert "--- Texte complet lu ---" in sortie and "jobs@netinter.ovh" in sortie


def test_analyse_donne_l_adequation_et_ses_raisons_dans_la_cli(tmp_path, capsys):
    fichier = tmp_path / "annonce.txt"
    fichier.write_text(
        "Recrute Développeur Python Junior à Antananarivo. FastAPI, Docker, Git. CV à rh@acme.mg",
        encoding="utf-8",
    )
    main(["--texte-fichier", str(fichier), "--dossier", str(tmp_path / "c")])
    sortie = capsys.readouterr().out
    assert "Adéquation   :" in sortie and "% avec ton profil" in sortie
    assert "compétences communes" in sortie and "poste à Madagascar" in sortie


def test_l_api_renvoie_le_score_d_adequation(monkeypatch, tmp_path):
    from fastapi.testclient import TestClient

    from backend.api import candidatures
    from backend.api.main import app

    monkeypatch.setenv("DOCS_PASSWORD", "mdp-test")
    monkeypatch.setattr(candidatures, "RACINE", tmp_path / "c")
    with TestClient(app) as client:
        r = client.post(
            "/candidatures/preparer",
            data={"texte": "Recrute Développeur Python Junior à Antananarivo. FastAPI, Docker. rh@acme.mg"},
            headers={"X-Docs-Password": "mdp-test"},
        )
    analyse = r.json()["analyse"]
    assert analyse["score"] >= 0.7 and analyse["raisons_score"]


def test_cli_affiche_et_applique_le_profil_et_permet_de_le_forcer(tmp_path, capsys):
    fichier = tmp_path / "annonce.txt"
    fichier.write_text("Recrute un DevOps Junior : Docker, CI/CD, Linux. CV à rh@acme.mg", encoding="utf-8")

    main(["--texte-fichier", str(fichier), "--dossier", str(tmp_path / "a")])
    sortie = capsys.readouterr().out
    assert "Profil CV    : DevOps, DevSecOps et cybersécurité" in sortie
    assert "Profil utilisé : DevOps, DevSecOps et cybersécurité" in sortie

    main(["--texte-fichier", str(fichier), "--dossier", str(tmp_path / "b"), "--profil", "data"])
    sortie = capsys.readouterr().out
    assert "Profil CV    : DevOps, DevSecOps et cybersécurité" in sortie  # détecté
    assert "Profil utilisé : Data Engineer / Data Analyst" in sortie       # forcé


def test_l_api_renvoie_le_profil_et_accepte_de_le_forcer(monkeypatch, tmp_path):
    from fastapi.testclient import TestClient

    from backend.api import candidatures
    from backend.api.main import app

    monkeypatch.setenv("DOCS_PASSWORD", "mdp-test")
    monkeypatch.setattr(candidatures, "RACINE", tmp_path / "c")
    entetes = {"X-Docs-Password": "mdp-test"}
    texte = "Recrute un Développeur Flutter junior : Dart, Firebase. CV à rh@acme.mg"
    with TestClient(app) as client:
        auto = client.post("/candidatures/preparer", data={"texte": texte}, headers=entetes).json()
        force = client.post("/candidatures/preparer", data={"texte": texte, "profil": "ia"}, headers=entetes).json()
        inconnu = client.post("/candidatures/preparer", data={"texte": texte, "profil": "xyz"}, headers=entetes)
    assert auto["profil"]["id"] == "mobile_web" and auto["analyse"]["profil"] == "mobile_web"
    assert force["profil"]["id"] == "ia" and force["analyse"]["profil"] == "mobile_web"
    assert inconnu.status_code == 422 and "ia, data, mobile_web, devops_cyber" in inconnu.json()["detail"]
