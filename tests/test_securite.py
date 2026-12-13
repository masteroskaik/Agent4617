from fastapi.testclient import TestClient

from backend.api.main import app
from backend.api import securite
from backend.db.session import init_db


def setup_module(module):
    init_db()


def _avec_mdp(monkeypatch, valeur="bon-mdp"):
    monkeypatch.setenv("DOCS_PASSWORD", valeur)
    securite.reinitialiser()


def test_blocage_apres_trop_d_essais(monkeypatch):
    _avec_mdp(monkeypatch)
    monkeypatch.setenv("MAX_ECHECS_MDP", "3")
    client = TestClient(app)
    for _ in range(3):
        r = client.post("/assistant", json={"message": "x"}, headers={"X-Docs-Password": "faux"})
        assert r.status_code == 401
    # Même avec le bon mot de passe, l'adresse est bloquée un moment.
    r = client.post("/assistant", json={"message": "x"}, headers={"X-Docs-Password": "bon-mdp"})
    assert r.status_code == 429 and "Retry-After" in r.headers


def test_bon_mot_de_passe_ne_bloque_pas(monkeypatch):
    _avec_mdp(monkeypatch)
    monkeypatch.setenv("MAX_ECHECS_MDP", "3")
    client = TestClient(app)
    for _ in range(6):
        r = client.get("/candidatures/abc/documents", headers={"X-Docs-Password": "bon-mdp"})
        assert r.status_code != 401 and r.status_code != 429


def test_limit_plafonne():
    client = TestClient(app)
    assert client.get("/offers", params={"limit": 100000}).status_code == 422
    assert client.get("/offers", params={"skip": -1}).status_code == 422
    assert client.get("/offers", params={"limit": 100}).status_code == 200


def test_import_refuse_image_trop_lourde(monkeypatch):
    _avec_mdp(monkeypatch)
    client = TestClient(app, headers={"X-Docs-Password": "bon-mdp"})
    gros = b"0" * (10 * 1024 * 1024 + 10)
    r = client.post("/offers/import", files={"image": ("a.png", gros, "image/png")})
    assert r.status_code == 413


def test_import_refuse_texte_trop_long(monkeypatch):
    _avec_mdp(monkeypatch)
    client = TestClient(app, headers={"X-Docs-Password": "bon-mdp"})
    r = client.post("/offers/import", data={"texte": "a" * 20_001})
    assert r.status_code == 413


def test_fenetre_reglable_par_l_environnement(monkeypatch):
    _avec_mdp(monkeypatch)
    monkeypatch.setenv("MAX_ECHECS_MDP", "2")
    monkeypatch.setenv("FENETRE_MDP_MINUTES", "60")
    client = TestClient(app)
    for _ in range(2):
        client.post("/assistant", json={"message": "x"}, headers={"X-Docs-Password": "faux"})
    r = client.post("/assistant", json={"message": "x"}, headers={"X-Docs-Password": "faux"})
    assert r.status_code == 429
    assert 3500 < int(r.headers["Retry-After"]) <= 3600  # environ une heure
