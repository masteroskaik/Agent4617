import os

from fastapi.testclient import TestClient

from backend.api.main import app
from backend.db.session import init_db

client = TestClient(app, headers={"X-Docs-Password": "pw-import"})
_ancien_mdp = None


def setup_module(module):
    global _ancien_mdp
    # SQLite en mémoire (pas de DATABASE_URL en environnement de test)
    init_db()
    # L'import est protégé par le mot de passe du serveur.
    _ancien_mdp = os.environ.get("DOCS_PASSWORD")
    os.environ["DOCS_PASSWORD"] = "pw-import"


def teardown_module(module):
    if _ancien_mdp is None:
        os.environ.pop("DOCS_PASSWORD", None)
    else:
        os.environ["DOCS_PASSWORD"] = _ancien_mdp


def test_import_exige_le_mot_de_passe():
    sans = TestClient(app)
    r = sans.post("/offers/import", data={"texte": "Développeur Python"})
    assert r.status_code == 401
    faux = TestClient(app, headers={"X-Docs-Password": "mauvais"})
    assert faux.post("/offers/import", data={"texte": "Développeur Python"}).status_code == 401


def test_health():
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_import_texte_pertinent():
    response = client.post(
        "/offers/import",
        data={
            "texte": "Recherche développeur Python pour poste data engineer, "
                     "Antananarivo. Contact: rh@exemple.mg"
        },
    )
    assert response.status_code == 200
    data = response.json()
    assert data["statut"] == "pertinent"
    assert data["offre"]["categorie"] == "tech"
    assert data["offre"]["contact_email"] == "rh@exemple.mg"


def test_import_texte_non_pertinent():
    response = client.post(
        "/offers/import",
        data={"texte": "Vente de fruits et légumes frais au marché ce week-end."},
    )
    assert response.status_code == 200
    data = response.json()
    assert data["statut"] == "ecarte"


def test_import_sans_texte_ni_image():
    response = client.post("/offers/import", data={})
    assert response.status_code == 422


def test_liste_offres_ne_contient_que_les_pertinentes():
    client.post(
        "/offers/import",
        data={"texte": "Offre cybersécurité : poste de pentester junior à Fianarantsoa."},
    )
    response = client.get("/offers")
    assert response.status_code == 200
    offres = response.json()
    assert all(o["is_relevant"] for o in offres)


def test_offre_introuvable():
    response = client.get("/offers/99999")
    assert response.status_code == 404
