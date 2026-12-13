import os

import pytest
from fastapi.testclient import TestClient

from backend.api.main import app
from backend.db.session import get_db, init_db
from backend.db.models import JobOffer
from backend.documents.generator import OffreDocuments, generate_documents, selectionner_projets

client = TestClient(app)


def setup_module(module):
    init_db()


# --- Sélection automatique de projets ---------------------------------

def test_selection_offre_cybersecurite():
    offre = OffreDocuments(
        titre="Analyste SOC",
        entreprise="SecureCorp",
        categorie="cybersecurite",
        texte_complet="threat intelligence, MITRE ATT&CK, veille CTI",
    )
    projets = selectionner_projets(offre)
    assert any("CyberThreat RAG" in p["nom"] for p in projets)


def test_selection_offre_sans_signal_retombe_sur_le_profil_par_defaut():
    # Aucun mot-clé : profil IA par défaut, dont le premier projet est CyberThreat RAG.
    offre = OffreDocuments(titre="Développeur", entreprise="TechMada", categorie="", texte_complet="")
    projets = selectionner_projets(offre)
    assert projets[0]["nom"].startswith("CyberThreat RAG")


def test_selection_respecte_le_maximum():
    offre = OffreDocuments(
        titre="Data / IA / Cyber",
        entreprise="Polyvalent",
        categorie="",
        texte_complet="data ia cybersecurite rag llm automatisation backend python",
    )
    projets = selectionner_projets(offre, max_projets=1)
    assert len(projets) == 1


# --- Génération de fichiers ---------------------------------------------

def test_generate_documents_cree_deux_pdf(tmp_path):
    offre = OffreDocuments(
        titre="Data Engineer", entreprise="DataFlow", categorie="tech",
        texte_complet="pipeline ETL Python automatisation", lieu="Lyon",
    )
    resultat = generate_documents(offre, str(tmp_path))

    assert os.path.exists(resultat["cv"])
    assert os.path.exists(resultat["lettre"])
    assert resultat["projets_utilises"]


def test_generate_documents_refuse_modele_non_branche(tmp_path):
    offre = OffreDocuments(titre="Data Engineer", entreprise="DataFlow")
    with pytest.raises(NotImplementedError):
        generate_documents(offre, str(tmp_path), template="1")


# --- Endpoint API ---------------------------------------------------------

def _creer_offre_pertinente(db_session) -> int:
    offre = JobOffer(
        titre="Data Analyst",
        entreprise="Acme",
        categorie="tech",
        lieu="Antananarivo",
        is_relevant=True,
    )
    db_session.add(offre)
    db_session.commit()
    db_session.refresh(offre)
    return offre.id


def test_endpoint_documents_sans_mot_de_passe_refuse():
    db_gen = get_db()
    db = next(db_gen)
    offer_id = _creer_offre_pertinente(db)

    response = client.post(f"/offers/{offer_id}/documents")
    assert response.status_code == 401


def test_endpoint_documents_avec_bon_mot_de_passe(monkeypatch):
    monkeypatch.setenv("DOCS_PASSWORD", "secret-test")

    db_gen = get_db()
    db = next(db_gen)
    offer_id = _creer_offre_pertinente(db)

    response = client.post(
        f"/offers/{offer_id}/documents",
        headers={"X-Docs-Password": "secret-test"},
    )
    assert response.status_code == 200
    assert response.headers["content-type"] == "application/zip"


def test_endpoint_documents_offre_introuvable(monkeypatch):
    monkeypatch.setenv("DOCS_PASSWORD", "secret-test")

    response = client.post(
        "/offers/999999/documents",
        headers={"X-Docs-Password": "secret-test"},
    )
    assert response.status_code == 404


def test_zip_documents_contient_message_et_eml(monkeypatch):
    monkeypatch.setenv("DOCS_PASSWORD", "secret-test")
    db = next(get_db())
    offer_id = _creer_offre_pertinente(db)

    response = client.post(
        f"/offers/{offer_id}/documents", headers={"X-Docs-Password": "secret-test"}
    )
    import io
    import zipfile

    with zipfile.ZipFile(io.BytesIO(response.content)) as z:
        assert sorted(z.namelist()) == [
            "CV.pdf", "Lettre_de_motivation.pdf", "Message.txt", "candidature.eml",
        ]
        assert "Candidature au poste de Data Analyst" in z.read("Message.txt").decode("utf-8")
