import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from backend.db.models import JobOffer, MessageBrut
from backend.db.recalculer_scores import recalculer
from backend.db.session import Base
from backend.processing.scoring import calculer_match_score as score


def _s(titre, texte, exp=None, lieu=None):
    return score(titre, texte, exp, lieu)


# ------------------------------------------------------------------ règles
def test_offre_junior_a_madagascar_avec_ses_competences_est_tres_haute():
    r = _s("Développeur Python Junior", "FastAPI, PostgreSQL, Docker, Git, CI/CD", "junior", "Antananarivo")
    assert r.score >= 0.9
    assert any("Madagascar" in x for x in r.raisons)


def test_une_offre_senior_est_nettement_plus_basse_que_la_meme_en_junior():
    texte = "Python, SQL, Spark, Docker"
    junior = _s("Data Engineer Junior", texte, "junior").score
    senior = _s("Senior Data Engineer", texte, "5 ans d'expérience").score
    assert junior - senior >= 0.4


@pytest.mark.parametrize(
    "experience, attendu_plus_bas_que",
    [("5 ans d'expérience", "3 ans d'expérience"), ("3 ans d'expérience", "2 ans d'expérience"),
     ("2 ans d'expérience", None)],
)
def test_plus_il_faut_d_annees_plus_le_score_baisse(experience, attendu_plus_bas_que):
    texte = "Python, FastAPI, Docker"
    actuel = _s("Développeur Python", texte, experience).score
    if attendu_plus_bas_que:
        assert actuel < _s("Développeur Python", texte, attendu_plus_bas_que).score
    assert actuel < _s("Développeur Python", texte, None).score


def test_une_offre_sans_competence_commune_reste_basse_et_le_dit():
    r = _s("Contrôleur réceptionniste", "colis, accueil, caisse")
    assert r.score <= 0.3
    assert r.raisons == ["aucune compétence de ton profil repérée"]


def test_les_outils_que_tu_n_as_pas_ne_penalisent_pas():
    sans = _s("DevOps Junior", "Docker, Git, CI/CD", "junior").score
    avec = _s("DevOps Junior", "Docker, Git, CI/CD, Kubernetes, Terraform, Ansible, AWS", "junior").score
    assert avec == sans


def test_un_mot_dans_le_titre_pese_plus_que_dans_le_texte():
    dans_le_titre = _s("Développeur Flutter", "bureau agréable").score
    dans_le_texte = _s("Développeur", "Flutter, bureau agréable").score
    assert dans_le_titre > dans_le_texte


def test_teletravail_complet_et_madagascar_comptent_pas_le_teletravail_partiel():
    base = _s("Développeur Python", "Python").score
    assert _s("Développeur Python", "Python, full remote").score > base
    assert _s("Développeur Python", "Python", lieu="Fianarantsoa").score > base
    assert _s("Développeur Python", "Python, télétravail 2 jours par semaine").score == base


def test_pas_de_faux_mots_ia_data_sql_dans_d_autres_mots():
    # « ia » dans « social » ou « data » dans « database » ne sont pas des compétences
    r = _s("Chargé social", "médiation sociale, mairie")
    assert r.raisons == ["aucune compétence de ton profil repérée"]


def test_le_score_reste_entre_0_et_1():
    haut = _s("Développeur Python Flutter", " ".join(
        ["python flutter dart fastapi docker git llm rag devsecops sql postgresql"] * 5), "junior", "Tana")
    bas = _s("Senior Architecte", "rien", "10 ans d'expérience")
    assert 0 <= bas.score <= haut.score <= 1


# ------------------------------------------------- recalcul des anciennes offres
@pytest.fixture
def db():
    moteur = create_engine(
        "sqlite:///:memory:", connect_args={"check_same_thread": False}, poolclass=StaticPool
    )
    Base.metadata.create_all(bind=moteur)
    session = sessionmaker(bind=moteur)()
    yield session
    session.close()


def test_recalcul_remplace_l_ancien_score_invente_par_le_llm(db):
    message = MessageBrut(source="telegram", texte="Développeur Python junior à Antananarivo, Docker, Git", statut="pertinent")
    db.add(message)
    db.flush()
    db.add_all([
        JobOffer(titre="Développeur Python Junior", message_brut_id=message.id, is_relevant=True, match_score=0.4,
                 experience_level="junior", lieu="Antananarivo"),
        JobOffer(titre="Offre sans message", is_relevant=True, match_score=0.9,
                 summary="Poste de contrôleur réceptionniste"),
    ])
    db.commit()

    resultat = recalculer(db)
    scores = {o.titre: o.match_score for o in db.query(JobOffer).all()}

    assert resultat == {"offres": 2, "modifiees": 2}
    assert scores["Développeur Python Junior"] >= 0.7
    assert scores["Offre sans message"] <= 0.3
    assert recalculer(db)["modifiees"] == 0  # idempotent
