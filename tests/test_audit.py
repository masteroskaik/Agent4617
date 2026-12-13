"""Le journal dit qui a fait quoi, sans jamais écrire de secret."""

import json
import logging

from fastapi.testclient import TestClient

from backend.api import securite
from backend.api.main import app
from backend.db.session import init_db


def setup_module(module):
    init_db()


def _lignes(caplog):
    """Les événements du journal « audit », décodés."""
    return [json.loads(r.getMessage()) for r in caplog.records if r.name == "audit"]


def test_chaque_requete_est_numerotee_et_journalisee(caplog):
    caplog.set_level(logging.INFO, logger="audit")
    r = TestClient(app).get("/offers")
    assert r.status_code == 200 and len(r.headers["X-Request-ID"]) == 12

    ligne = [e for e in _lignes(caplog) if e["evenement"] == "requete"][-1]
    assert ligne["methode"] == "GET" and ligne["route"] == "/offers"
    assert ligne["statut"] == 200 and ligne["id"] == r.headers["X-Request-ID"]
    assert ligne["ip"] and "duree_ms" in ligne


def test_health_n_encombre_pas_le_journal(caplog):
    caplog.set_level(logging.INFO, logger="audit")
    TestClient(app).get("/health")
    assert not [e for e in _lignes(caplog) if e.get("route") == "/health"]


def test_mauvais_mot_de_passe_journalise_sans_le_mot_de_passe(monkeypatch, caplog):
    caplog.set_level(logging.INFO, logger="audit")
    monkeypatch.setenv("DOCS_PASSWORD", "le-vrai-secret")
    securite.reinitialiser()
    TestClient(app).post(
        "/assistant", json={"message": "x"}, headers={"X-Docs-Password": "tentative-secrete-42"}
    )
    evenements = [e["evenement"] for e in _lignes(caplog)]
    assert "auth_refusee" in evenements
    tout = " ".join(r.getMessage() for r in caplog.records)
    assert "tentative-secrete-42" not in tout and "le-vrai-secret" not in tout


def test_blocage_journalise(monkeypatch, caplog):
    caplog.set_level(logging.INFO, logger="audit")
    monkeypatch.setenv("DOCS_PASSWORD", "bon")
    monkeypatch.setenv("MAX_ECHECS_MDP", "1")
    securite.reinitialiser()
    client = TestClient(app)
    for _ in range(2):
        client.post("/assistant", json={"message": "x"}, headers={"X-Docs-Password": "faux"})
    assert "auth_bloquee" in [e["evenement"] for e in _lignes(caplog)]


def test_import_journalise_sans_le_contenu_de_l_annonce(monkeypatch, caplog):
    caplog.set_level(logging.INFO, logger="audit")
    monkeypatch.setenv("DOCS_PASSWORD", "bon")
    securite.reinitialiser()
    client = TestClient(app, headers={"X-Docs-Password": "bon"})
    client.post("/offers/import", data={"texte": "Offre confidentielle de pentester à Tana"})
    e = [x for x in _lignes(caplog) if x["evenement"] == "import_offre"][-1]
    assert e["longueur_texte"] == 40 and e["avec_image"] is False
    assert "confidentielle" not in " ".join(r.getMessage() for r in caplog.records)


def test_la_route_des_documents_est_aussi_protegee_contre_la_force_brute(monkeypatch):
    # Cette route avait sa propre vérification, sans blocage des essais.
    monkeypatch.setenv("DOCS_PASSWORD", "bon")
    monkeypatch.setenv("MAX_ECHECS_MDP", "2")
    securite.reinitialiser()
    client = TestClient(app)
    for _ in range(2):
        r = client.post("/offers/1/documents", headers={"X-Docs-Password": "faux"})
        assert r.status_code == 401
    r = client.post("/offers/1/documents", headers={"X-Docs-Password": "bon"})
    assert r.status_code == 429


def test_ip_derriere_un_proxy_ne_peut_pas_etre_falsifiee(monkeypatch):
    # Le visiteur écrit lui-même le début de X-Forwarded-For ; seule la fin,
    # ajoutée par l'hébergeur, est fiable.
    monkeypatch.setenv("DOCS_PASSWORD", "bon")
    monkeypatch.setenv("MAX_ECHECS_MDP", "3")
    monkeypatch.setenv("TRUST_PROXY", "1")
    securite.reinitialiser()
    client = TestClient(app)
    statuts = []
    for i in range(5):
        r = client.post(
            "/assistant", json={"message": "x"},
            headers={"X-Docs-Password": "faux", "X-Forwarded-For": f"10.0.0.{i}, 203.0.113.7"},
        )
        statuts.append(r.status_code)
    assert statuts == [401, 401, 401, 429, 429]


def test_deux_visiteurs_derriere_le_proxy_ne_se_bloquent_pas(monkeypatch):
    monkeypatch.setenv("DOCS_PASSWORD", "bon")
    monkeypatch.setenv("MAX_ECHECS_MDP", "1")
    monkeypatch.setenv("TRUST_PROXY", "1")
    securite.reinitialiser()
    client = TestClient(app)
    entetes = {"X-Docs-Password": "faux"}
    client.post("/assistant", json={"message": "x"}, headers={**entetes, "X-Forwarded-For": "198.51.100.1"})
    r = client.post("/assistant", json={"message": "x"}, headers={**entetes, "X-Forwarded-For": "198.51.100.2"})
    assert r.status_code == 401  # un autre visiteur n'est pas bloqué
