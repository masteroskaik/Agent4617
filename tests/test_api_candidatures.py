import io
import os
import time
import zipfile

import pytest
from fastapi.testclient import TestClient

from backend.api import candidatures
from backend.api.main import app

ANNONCE = (
    "Recrute DÉVELOPPEUR PYTHON (H/F) à Antananarivo, CDI.\n"
    "Missions : API FastAPI, base PostgreSQL.\n"
    "Date limite : 30/12/2026. Envoyez votre CV à rh@acme.mg ou WhatsApp : 034 55 666 77."
)
MDP = {"X-Docs-Password": "mdp-test"}


@pytest.fixture
def client(monkeypatch, tmp_path):
    monkeypatch.setenv("DOCS_PASSWORD", "mdp-test")
    monkeypatch.setattr(candidatures, "RACINE", tmp_path / "candidatures")
    with TestClient(app) as c:
        yield c


def _preparer(client, **champs):
    donnees = {"texte": ANNONCE, **champs}
    return client.post("/candidatures/preparer", data=donnees, headers=MDP)


def _smtp_faux(monkeypatch):
    envoyes = []
    monkeypatch.setenv("SMTP_HOST", "smtp.exemple.com")
    monkeypatch.setenv("SMTP_USER", "moi@exemple.com")
    monkeypatch.setenv("SMTP_PASSWORD", "mdp-app")
    monkeypatch.setattr(candidatures, "envoyer_smtp", lambda m: envoyes.append(m))
    return envoyes


# ------------------------------------------------------------- protection
def test_toutes_les_routes_exigent_le_mot_de_passe(client):
    assert client.post("/candidatures/preparer", data={"texte": ANNONCE}).status_code == 401
    mauvais = {"X-Docs-Password": "faux"}
    assert client.post("/candidatures/preparer", data={"texte": ANNONCE}, headers=mauvais).status_code == 401
    assert client.get("/candidatures/" + "a" * 32 + "/documents").status_code == 401
    assert client.post("/candidatures/" + "a" * 32 + "/envoyer", json={}).status_code == 401


def test_sans_mot_de_passe_configure_tout_est_verrouille(monkeypatch, tmp_path):
    monkeypatch.setenv("DOCS_PASSWORD", "")
    with TestClient(app) as c:
        r = c.post("/candidatures/preparer", data={"texte": ANNONCE}, headers={"X-Docs-Password": ""})
    assert r.status_code == 401


# --------------------------------------------------------------- préparer
def test_preparer_renvoie_analyse_message_et_id(client):
    r = _preparer(client)
    assert r.status_code == 200
    corps = r.json()
    assert len(corps["id"]) == 32
    assert corps["analyse"]["titre"] == "DÉVELOPPEUR PYTHON (H/F)"
    assert corps["analyse"]["emails"] == ["rh@acme.mg"]
    assert corps["analyse"]["whatsapp"] == "0345566677"
    assert corps["analyse"]["deadline"] == "2026-12-30"
    assert "texte_complet" not in corps["analyse"]
    assert corps["destinataire"] == "rh@acme.mg"
    assert "DÉVELOPPEUR PYTHON" in corps["objet"]
    assert corps["envoi_direct_disponible"] is False
    assert corps["projets"]


def test_preparer_accepte_les_corrections_de_l_utilisateur(client):
    r = _preparer(client, titre="Développeur Flutter", entreprise="Acme SA", destinataire="jobs@acme.mg")
    corps = r.json()
    assert "Développeur Flutter" in corps["objet"] and "Acme SA" in corps["corps"]
    assert corps["destinataire"] == "jobs@acme.mg"


def test_preparer_valide_les_entrees(client, monkeypatch):
    assert client.post("/candidatures/preparer", data={}, headers=MDP).status_code == 422
    assert _preparer(client, destinataire="pas-une-adresse").status_code == 422

    monkeypatch.setattr(candidatures, "MAX_IMAGE_OCTETS", 10)
    r = client.post(
        "/candidatures/preparer",
        files={"image": ("flyer.png", b"x" * 50, "image/png")},
        headers=MDP,
    )
    assert r.status_code == 413


def test_preparer_avec_flyer_illisible_previent_sans_planter(client):
    from PIL import Image

    tampon = io.BytesIO()
    Image.new("RGB", (40, 40), "white").save(tampon, format="PNG")
    r = client.post(
        "/candidatures/preparer",
        data={"texte": ANNONCE},
        files={"image": ("flyer.png", tampon.getvalue(), "image/png")},
        headers=MDP,
    )
    assert r.status_code == 200 and r.json()["analyse"]["ocr_vide"] is True


def test_preparer_efface_les_anciennes_candidatures(client):
    vieux = candidatures.RACINE / ("b" * 32)
    vieux.mkdir(parents=True)
    ancien = time.time() - candidatures.DUREE_DE_VIE_SECONDES - 60
    os.utime(vieux, (ancien, ancien))
    _preparer(client)
    assert not vieux.exists()


# -------------------------------------------------------------- documents
def test_documents_renvoie_le_zip_complet(client):
    cid = _preparer(client).json()["id"]
    r = client.get(f"/candidatures/{cid}/documents", headers=MDP)
    assert r.status_code == 200 and r.headers["content-type"] == "application/zip"
    with zipfile.ZipFile(io.BytesIO(r.content)) as z:
        assert sorted(z.namelist()) == [
            "CV.pdf", "Lettre_de_motivation.pdf", "Message.txt", "candidature.eml",
        ]
        assert z.read("CV.pdf").startswith(b"%PDF")


@pytest.mark.parametrize("cid", ["../../etc/passwd", "zzzz", "c" * 32])
def test_identifiant_inconnu_ou_malforme_est_404(client, cid):
    assert client.get(f"/candidatures/{cid}/documents", headers=MDP).status_code == 404
    assert client.post(f"/candidatures/{cid}/envoyer", json={}, headers=MDP).status_code == 404


# ---------------------------------------------------------------- envoyer
def test_envoyer_sans_smtp_explique_quoi_faire(client):
    cid = _preparer(client).json()["id"]
    r = client.post(f"/candidatures/{cid}/envoyer", json={}, headers=MDP)
    assert r.status_code == 503 and "candidature.eml" in r.json()["detail"]


def test_envoyer_envoie_les_deux_pdf_au_destinataire(client, monkeypatch):
    envoyes = _smtp_faux(monkeypatch)
    cid = _preparer(client).json()["id"]
    r = client.post(f"/candidatures/{cid}/envoyer", json={}, headers=MDP)

    assert r.status_code == 200 and r.json() == {"statut": "envoye", "destinataire": "rh@acme.mg"}
    msg = envoyes[0]
    assert msg["To"] == "rh@acme.mg" and msg["From"] == "moi@exemple.com"
    assert len(list(msg.iter_attachments())) == 2


def test_envoyer_prend_en_compte_les_modifications_de_l_interface(client, monkeypatch):
    envoyes = _smtp_faux(monkeypatch)
    cid = _preparer(client).json()["id"]
    r = client.post(
        f"/candidatures/{cid}/envoyer",
        json={"destinataire": "autre@acme.mg", "objet": "Mon objet\nBcc: x@y.mg", "corps": "Bonjour"},
        headers=MDP,
    )
    assert r.status_code == 200
    msg = envoyes[0]
    assert msg["To"] == "autre@acme.mg"
    assert msg["Subject"] == "Mon objet Bcc: x@y.mg" and msg["Bcc"] is None
    assert msg.get_body().get_content().strip() == "Bonjour"


def test_envoyer_refuse_un_second_envoi_au_meme_destinataire(client, monkeypatch):
    envoyes = _smtp_faux(monkeypatch)
    cid = _preparer(client).json()["id"]
    assert client.post(f"/candidatures/{cid}/envoyer", json={}, headers=MDP).status_code == 200
    r = client.post(f"/candidatures/{cid}/envoyer", json={}, headers=MDP)
    assert r.status_code == 409 and len(envoyes) == 1


def test_envoyer_sans_destinataire_valide_est_refuse(client, monkeypatch):
    _smtp_faux(monkeypatch)
    cid = _preparer(client, texte="Recrute développeur Python à Lyon, CDI. Postulez sur le site.").json()["id"]
    assert client.post(f"/candidatures/{cid}/envoyer", json={}, headers=MDP).status_code == 422
    r = client.post(f"/candidatures/{cid}/envoyer", json={"destinataire": "pas-une-adresse"}, headers=MDP)
    assert r.status_code == 422


def test_envoyer_signale_une_panne_smtp_sans_reveler_de_detail(client, monkeypatch):
    import smtplib

    _smtp_faux(monkeypatch)

    def panne(_):
        raise smtplib.SMTPAuthenticationError(535, b"secret-interne")

    monkeypatch.setattr(candidatures, "envoyer_smtp", panne)
    cid = _preparer(client).json()["id"]
    r = client.post(f"/candidatures/{cid}/envoyer", json={}, headers=MDP)
    assert r.status_code == 502 and "secret-interne" not in r.text


def test_preparer_renvoie_aussi_contrat_et_details(client):
    analyse = _preparer(client).json()["analyse"]
    assert analyse["contract_type"] == "CDI"
    assert set(analyse) >= {"details", "duration", "contact_phone", "experience_level"}
    assert isinstance(analyse["details"], dict)
