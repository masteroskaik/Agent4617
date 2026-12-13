from datetime import datetime, timezone

import pytest
from fastapi.testclient import TestClient

from backend.api.main import app
from backend.db.models import JobOffer, MessageBrut
from backend.db.session import SessionLocal, init_db


@pytest.fixture(scope="module")
def client():
    init_db()
    db = SessionLocal()
    now = datetime.now(timezone.utc)
    m1 = MessageBrut(source="telegram", texte="DevOps Docker Kubernetes")
    m2 = MessageBrut(source="feed_francetravail", texte="Data Engineer Spark")
    db.add_all([m1, m2])
    db.flush()
    db.add_all(
        [
            JobOffer(message_brut_id=m1.id, titre="DevOps Junior", entreprise="GLOBAL ITEC",
                     lieu="Antananarivo", categorie="devops", is_relevant=True, match_score=0.84,
                     contract_type="CDI", work_mode="hybride", stack_technique="Docker, Kubernetes",
                     created_at=now),
            JobOffer(message_brut_id=m2.id, titre="Data Engineer", entreprise="DataPro",
                     lieu="Paris", categorie="tech", is_relevant=True, match_score=0.40,
                     contract_type="CDD - 6 Mois", work_mode="télétravail",
                     stack_technique="Python, Spark", created_at=now),
        ]
    )
    db.commit()
    db.close()
    return TestClient(app)


def test_recherche_par_mot(client):
    r = client.get("/offers", params={"q": "kubernetes"})
    assert [o["titre"] for o in r.json()] == ["DevOps Junior"]


def test_total_dans_entete(client):
    r = client.get("/offers", params={"limit": 1})
    assert r.headers["X-Total-Count"] == "2" and len(r.json()) == 1


def test_filtres_contrat_mode_lieu_source(client):
    assert len(client.get("/offers", params={"contrat": "cdd"}).json()) == 1
    assert len(client.get("/offers", params={"work_mode": "teletravail"}).json()) == 1
    assert len(client.get("/offers", params={"lieu": "paris"}).json()) == 1
    assert len(client.get("/offers", params={"source": "telegram"}).json()) == 1
    assert len(client.get("/offers", params={"source": "france_travail"}).json()) == 1


def test_valeur_inconnue_refusee(client):
    assert client.get("/offers", params={"contrat": "xyz"}).status_code == 422


def test_stats_et_profil_conseille(client):
    s = client.get("/offers/stats").json()
    assert s["offres_valables"] == 2 and s["nouvelles_7_jours"] == 2
    assert s["meilleure_adequation"] == 0.84
    offres = {o["titre"]: o for o in client.get("/offers").json()}
    assert offres["DevOps Junior"]["profil_conseille"] == "devops_cyber"
    assert offres["Data Engineer"]["profil_conseille"] == "data"


# ------------------------------------------------------------ assistant
def _activer_assistant(monkeypatch, reponses):
    import backend.api.assistant as a

    monkeypatch.setattr(a, "GROQ_API_KEY", "test")
    monkeypatch.setenv("DOCS_PASSWORD", "pw")
    envoyes = []

    def faux(messages, json_mode=False, max_tokens=800):
        envoyes.append(messages)
        return reponses["json"] if json_mode else reponses["texte"]

    monkeypatch.setattr(a, "appeler_llm", faux)
    return envoyes


def test_assistant_exige_le_mot_de_passe(client, monkeypatch):
    _activer_assistant(monkeypatch, {"json": "{}", "texte": "ok"})
    assert client.post("/assistant", json={"message": "salut"}).status_code == 401


def test_assistant_recherche_puis_repond(client, monkeypatch):
    envoyes = _activer_assistant(
        monkeypatch, {"json": '{"categorie": "devops", "contrat": "n_importe_quoi"}', "texte": "Voici."}
    )
    r = client.post(
        "/assistant", json={"message": "stages devops"}, headers={"X-Docs-Password": "pw"}
    )
    assert r.status_code == 200 and r.json()["reponse"] == "Voici."
    contexte = [m["content"] for m in envoyes[-1] if m["role"] == "system"][-1]
    assert "<resultats>" in contexte and "DevOps Junior" in contexte
    assert "Data Engineer" not in contexte


def test_assistant_sur_une_offre_et_offre_inconnue(client, monkeypatch):
    _activer_assistant(monkeypatch, {"json": "{}", "texte": "Explication."})
    h = {"X-Docs-Password": "pw"}
    ok = client.post("/assistant", json={"message": "pourquoi ?", "offre_id": 1}, headers=h)
    assert ok.status_code == 200
    assert client.post("/assistant", json={"message": "?", "offre_id": 9999}, headers=h).status_code == 404
