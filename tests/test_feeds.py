"""
Tests du collecteur de feeds — sans connexion réelle à France Travail
(impossible sans identifiants). Ce qu'on peut vérifier sans compte :
- l'absence d'identifiants ne fait pas planter la collecte ;
- la construction du texte à partir d'une offre structurée ;
- la déduplication par identifiant externe.
"""

from backend.db.session import init_db
from backend.ingestion.collector_feeds import (
    _already_seen,
    _mark_seen,
    _offre_to_texte,
    collect_france_travail,
)


def setup_module(module):
    init_db()


def test_collect_sans_identifiants():
    resultat = collect_france_travail()
    assert resultat == {"traites": 0, "pertinents": 0, "erreurs": 0, "deja_vus": 0}


def test_offre_to_texte():
    offre = {
        "intitule": "Data Analyst",
        "entreprise": {"nom": "Exemple SARL"},
        "lieuTravail": {"libelle": "Saint-Denis (974)"},
        "typeContratLibelle": "CDI",
        "experienceLibelle": "2 ans",
        "description": "Poste en télétravail partiel.",
        "contact": {"courriel": "rh@exemple.re"},
    }
    texte = _offre_to_texte(offre)
    assert "Data Analyst" in texte
    assert "Saint-Denis (974)" in texte
    assert "rh@exemple.re" in texte


def test_deduplication_par_identifiant():
    from sqlalchemy import create_engine
    from sqlalchemy.orm import sessionmaker
    from sqlalchemy.pool import StaticPool

    from backend.db.session import Base

    # Base isolée : la base en mémoire partagée n'a qu'une connexion, que
    # d'autres tests (API, threads) peuvent perturber.
    moteur = create_engine(
        "sqlite:///:memory:", connect_args={"check_same_thread": False}, poolclass=StaticPool
    )
    Base.metadata.create_all(bind=moteur)
    identifiant = "OFFRE_TEST_001"
    db = sessionmaker(bind=moteur)()
    try:
        assert _already_seen(db, identifiant) is False
        _mark_seen(db, identifiant)
        assert _already_seen(db, identifiant) is True
    finally:
        db.close()


def test_offre_to_texte_etiquette_contrat_et_experience():
    texte = _offre_to_texte(
        {"intitule": "Dev Flutter", "typeContratLibelle": "CDD", "experienceLibelle": "Débutant accepté"}
    )
    assert "Contrat : CDD" in texte
    assert "Expérience : Débutant accepté" in texte


def test_search_204_sans_resultat(monkeypatch):
    from backend.ingestion import collector_feeds

    class Rep:
        status_code = 204

        def json(self):
            raise ValueError("pas de corps")

    monkeypatch.setattr(collector_feeds.requests, "get", lambda *a, **k: Rep())
    assert collector_feeds._search({}, "flutter", 10) == []
