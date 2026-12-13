from datetime import date, datetime, timedelta, timezone
from types import SimpleNamespace

from telethon.tl.types import MessageEntityTextUrl

from backend.db.models import JobOffer
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from backend.db.session import Base, get_db
from backend.ingestion.collector_feeds import _offre_to_meta
from backend.ingestion.collector_telegram import _meta_depuis_message
from backend.ingestion.pipeline import SourceMeta, process_message
from backend.processing.candidature import (
    choose_application_url,
    extract_contract_type,
    extract_deadline,
    extract_duration,
    extract_urls,
    extract_whatsapp,
)


# Base SQLite propre à ce fichier : la base en mémoire partagée par les autres
# tests n'a qu'une connexion, et un test peut y annuler les écritures d'un autre.
_MOTEUR = create_engine(
    "sqlite:///:memory:", connect_args={"check_same_thread": False}, poolclass=StaticPool
)
Base.metadata.create_all(bind=_MOTEUR)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=_MOTEUR)


# ------------------------------------------------------------------ liens
def test_extract_urls_markdown_nue_et_ponctuation_finale():
    texte = (
        "Postulez : [ici](https://forms.gle/abc123). Infos sur www.societe.mg, "
        "ou https://exemple.com/jobs/42)."
    )
    assert extract_urls(texte) == [
        "https://forms.gle/abc123",
        "https://www.societe.mg",
        "https://exemple.com/jobs/42",
    ]


def test_extract_urls_pas_de_faux_positif_sur_un_email():
    assert extract_urls("Écrire à rh@www.societe.mg") == []


def test_choose_application_url_ignore_telegram_et_whatsapp():
    urls = ["https://t.me/mada_op261", "https://wa.me/261341234567"]
    assert choose_application_url(urls) is None


def test_choose_application_url_prefere_le_lien_de_candidature():
    urls = ["https://facebook.com/societe", "https://forms.gle/abc123"]
    assert choose_application_url(urls) == "https://forms.gle/abc123"
    assert choose_application_url(["https://societe.mg"]) == "https://societe.mg"


# --------------------------------------------------------------- WhatsApp
def test_whatsapp_depuis_lien_wa_me():
    urls = extract_urls("Contact https://wa.me/261341234567")
    assert extract_whatsapp(urls, "") == "+261341234567"


def test_whatsapp_depuis_le_texte():
    assert extract_whatsapp([], "Envoyez votre CV sur WhatsApp : 034 12 345 67") == "0341234567"
    assert extract_whatsapp([], "WhatsApp +261 34 12 345 67 ou mail") == "+261341234567"
    assert extract_whatsapp([], "Aucun contact ici, tel 034 12 345 67") is None


# ------------------------------------------------------------ date limite
TODAY = date(2026, 11, 25)


def test_deadline_formats():
    assert extract_deadline("Date limite : 30/11/2026", TODAY) == "2026-11-30"
    assert extract_deadline("Candidatures avant le 1er décembre 2026", TODAY) == "2026-12-01"
    assert extract_deadline("Dépôt jusqu'au 30 novembre", TODAY) == "2026-11-30"
    # Sans année : une date passée depuis peu reste dans l'année (offre expirée),
    # une date passée depuis longtemps est celle de l'an prochain.
    assert extract_deadline("Deadline: 5 Août", TODAY) == "2026-08-05"
    assert extract_deadline("Deadline: 5 janvier", TODAY) == "2027-01-05"


def test_deadline_absente_ou_invalide():
    assert extract_deadline("Poste à pourvoir rapidement", TODAY) is None
    assert extract_deadline("Date limite : 31/02/2026", TODAY) is None


# ----------------------------------------------------------- durée, contrat
def test_duration():
    assert extract_duration("Durée du stage : 3 à 6 mois") == "3-6 mois"
    assert extract_duration("CDD de 12 mois renouvelable") == "12 mois"
    assert extract_duration("Poste de 5 ans d'expérience") is None


def test_contract_type():
    assert extract_contract_type("Offre de stage en développement") == "Stage"
    assert extract_contract_type("Stage puis CDI possible") == "Stage / CDI"
    assert extract_contract_type("Recrute développeur Python") is None


# ---------------------------------------------------------------- sources
def test_meta_france_travail():
    meta = _offre_to_meta(
        {
            "typeContratLibelle": "CDI",
            "dateCreation": "2026-11-20T10:15:30.000Z",
            "contact": {"urlPostulation": "https://societe.fr/postuler"},
            "origineOffre": {"urlOrigine": "https://candidat.francetravail.fr/offres/123"},
        }
    )
    assert meta.application_url == "https://societe.fr/postuler"
    assert meta.source_url == "https://candidat.francetravail.fr/offres/123"
    assert meta.contract_type == "CDI"
    assert meta.published_at == datetime(2026, 11, 20, 10, 15, 30, tzinfo=timezone.utc)
    # Sans lien de candidature : on retombe sur la page de l'offre.
    sans = _offre_to_meta({"origineOffre": {"urlOrigine": "https://x.fr/o"}})
    assert sans.application_url == "https://x.fr/o"


def test_meta_telegram_lien_cache_bouton_et_lien_du_message():
    date_msg = datetime(2026, 11, 24, tzinfo=timezone.utc)
    entite_url = MessageEntityTextUrl(offset=0, length=7, url="https://forms.gle/xyz")
    message = SimpleNamespace(
        id=42,
        date=date_msg,
        get_entities_text=lambda: [(entite_url, "Postuler")],
        buttons=[[SimpleNamespace(url="https://societe.mg/jobs"), SimpleNamespace(url=None)]],
    )
    meta = _meta_depuis_message(message, SimpleNamespace(username="mada_op261"), "@mada_op261")
    assert meta.liens == ["https://forms.gle/xyz", "https://societe.mg/jobs"]
    assert meta.source_url == "https://t.me/mada_op261/42"
    assert meta.published_at == date_msg

    prive = _meta_depuis_message(message, SimpleNamespace(username=None), "-1001234567")
    assert prive.source_url is None


# --------------------------------------------------------------- pipeline
def test_pipeline_extrait_tout_avant_clean_text():
    db = SessionLocal()
    try:
        publie = datetime(2026, 11, 24, tzinfo=timezone.utc)
        result = process_message(
            db,
            source="telegram",
            texte=(
                "Stage développeur Python à Antananarivo, durée : 6 mois.\n"
                "Date limite : 30/12/2026. Postulez sur https://forms.gle/pipeline1 "
                "ou WhatsApp : 034 55 666 77. CV à rh@exemple.mg"
            ),
            meta=SourceMeta(source_url="https://t.me/canal/7", published_at=publie),
        )
        offre = result["offre"]
        assert offre.application_url == "https://forms.gle/pipeline1"
        assert offre.whatsapp == "0345566677"
        assert offre.application_deadline == "2026-12-30"
        assert offre.duration == "6 mois"
        assert offre.contract_type == "Stage"
        assert offre.source_url == "https://t.me/canal/7"
        assert offre.contact_email == "rh@exemple.mg"
    finally:
        db.close()


def test_pipeline_lien_cache_fourni_par_la_source():
    db = SessionLocal()
    try:
        result = process_message(
            db,
            source="telegram",
            texte="Recrute développeur Flutter, voir le bouton Postuler (pipeline2)",
            meta=SourceMeta(liens=["https://societe.mg/careers/flutter"]),
        )
        assert result["offre"].application_url == "https://societe.mg/careers/flutter"
    finally:
        db.close()


# -------------------------------------------------------------------- API
def test_offers_actives_masque_les_offres_expirees_et_anciennes():
    from fastapi.testclient import TestClient

    from backend.api.main import app

    maintenant = datetime.now(timezone.utc)
    db = SessionLocal()
    try:
        base = dict(is_relevant=True, categorie="tech")
        db.add_all(
            [
                JobOffer(titre="API-valide", published_at=maintenant, **base),
                JobOffer(
                    titre="API-expiree",
                    application_deadline=(date.today() - timedelta(days=1)).isoformat(),
                    published_at=maintenant,
                    **base,
                ),
                JobOffer(titre="API-ancienne", published_at=maintenant - timedelta(days=60), **base),
                JobOffer(titre="API-sans-date", **base),
            ]
        )
        db.commit()
    finally:
        db.close()

    def _db_isolee():
        session = SessionLocal()
        try:
            yield session
        finally:
            session.close()

    app.dependency_overrides[get_db] = _db_isolee
    try:
        with TestClient(app) as client:
            titres = {o["titre"] for o in client.get("/offers?actives=true&limit=100").json()}
            tous = {o["titre"] for o in client.get("/offers?limit=100").json()}
    finally:
        app.dependency_overrides.pop(get_db, None)

    assert {"API-valide", "API-sans-date"} <= titres
    assert not ({"API-expiree", "API-ancienne"} & titres)
    assert {"API-expiree", "API-ancienne"} <= tous


def test_meta_telegram_ignore_les_entites_url_decalees():
    """Régression : un e-mail collé à un emoji avait été pris pour un lien."""
    from telethon.tl.types import MessageEntityUrl

    ent = MessageEntityUrl(offset=0, length=10)
    message = SimpleNamespace(
        id=5,
        date=None,
        get_entities_text=lambda: [(ent, "👇🏾hr@aerialmetric.com")],
        buttons=None,
    )
    meta = _meta_depuis_message(message, SimpleNamespace(username="c"), "@c")
    assert meta.liens == []


def test_pipeline_refuse_un_faux_lien_de_la_source():
    db = SessionLocal()
    try:
        result = process_message(
            db,
            source="telegram",
            texte="Recrute développeur Python Antananarivo (faux lien test)",
            meta=SourceMeta(liens=["👇🏾hr@aerialmetric.com"]),
        )
        assert result["offre"].application_url is None
    finally:
        db.close()


def test_migration_ajoute_les_colonnes_manquantes():
    from sqlalchemy import create_engine, text

    from backend.db.migrate_add_fields import COLONNES_A_AJOUTER, migrer

    moteur = create_engine("sqlite:///:memory:")
    with moteur.begin() as c:
        c.execute(text("CREATE TABLE job_offers (id INTEGER PRIMARY KEY, titre TEXT)"))
    migrer(moteur, verbose=False)
    migrer(moteur, verbose=False)  # idempotent
    with moteur.begin() as c:
        colonnes = {r[1] for r in c.execute(text("PRAGMA table_info(job_offers)"))}
    assert set(COLONNES_A_AJOUTER) <= colonnes


def test_pipeline_reprend_un_traitement_interrompu():
    """Une coupure entre l'enregistrement du message et celui de l'offre ne doit
    pas transformer la nouvelle tentative en « doublon » (offre perdue)."""
    from backend.db.models import MessageBrut

    texte = "Recrute développeur Flutter à Fianarantsoa (reprise interrompue)"
    db = SessionLocal()
    try:
        db.add(MessageBrut(source="telegram", texte=texte, texte_ocr=None, statut="pertinent"))
        db.commit()

        reprise = process_message(db, source="telegram", texte=texte)
        assert reprise["statut"] == "pertinent"
        assert reprise["offre"].titre

        # Une fois l'offre créée, un nouvel envoi est bien un doublon.
        assert process_message(db, source="telegram", texte=texte)["statut"] == "doublon"
    finally:
        db.close()


def test_feeds_une_offre_en_echec_n_arrete_pas_les_suivantes(monkeypatch):
    from backend.ingestion import collector_feeds as cf

    appels = []

    def faux_traitement(db, offre):
        appels.append(offre["id"])
        if offre["id"] == "A":
            raise RuntimeError("panne")
        return {"statut": "pertinent"}

    monkeypatch.setattr(cf, "FRANCE_TRAVAIL_CLIENT_ID", "x")
    monkeypatch.setattr(cf, "_get_access_token", lambda: "jeton")
    monkeypatch.setattr(cf, "REQUETES_MOTS_CLES", ["flutter"])
    monkeypatch.setattr(cf, "time", SimpleNamespace(sleep=lambda s: None))
    monkeypatch.setattr(
        cf, "_search", lambda *a, **k: [{"id": "ZZ_A"}, {"id": "ZZ_B"}][:0] or [{"id": "A"}, {"id": "B"}]
    )
    monkeypatch.setattr(cf, "_already_seen", lambda db, i: False)
    monkeypatch.setattr(cf, "_mark_seen", lambda db, i: None)
    monkeypatch.setattr(cf, "_traiter_offre", faux_traitement)

    resultat = cf.collect_france_travail()
    assert appels == ["A", "B"]
    assert resultat["erreurs"] == 1 and resultat["pertinents"] == 1


def test_clip_coupe_les_textes_trop_longs_pour_leur_colonne():
    from backend.ingestion.pipeline import _clip

    long_diplome = "Diplôme d'ingénieur ou Bac+5 en électronique, informatique, " * 3
    valeurs = _clip({"education_level": long_diplome, "titre": "Court", "summary": long_diplome * 5})
    assert len(valeurs["education_level"]) == 100
    assert valeurs["education_level"].endswith("…")
    assert valeurs["titre"] == "Court"
    assert valeurs["summary"] == long_diplome * 5  # colonne TEXT : jamais coupée


def test_feeds_renouvelle_le_jeton_a_chaque_mot_cle(monkeypatch):
    from backend.ingestion import collector_feeds as cf

    jetons = []
    monkeypatch.setattr(cf, "FRANCE_TRAVAIL_CLIENT_ID", "x")
    monkeypatch.setattr(cf, "_get_access_token", lambda: jetons.append(1) or f"jeton{len(jetons)}")
    monkeypatch.setattr(cf, "REQUETES_MOTS_CLES", ["a", "b", "c"])
    monkeypatch.setattr(cf, "time", SimpleNamespace(sleep=lambda s: None))
    utilises = []
    monkeypatch.setattr(cf, "_search", lambda headers, *a, **k: utilises.append(headers["Authorization"]) or [])

    cf.collect_france_travail()
    assert utilises == ["Bearer jeton1", "Bearer jeton2", "Bearer jeton3"]


def test_pas_de_duree_pour_un_cdi():
    """Régression : « Expert AVEVA PI » en CDI affichait une durée de 6 mois."""
    db = SessionLocal()
    try:
        result = process_message(
            db,
            source="feed",
            texte="Développeur data, expert AVEVA PI. Mission de 6 mois sur site, poste en CDI.",
            meta=SourceMeta(contract_type="CDI"),
        )
        assert result["offre"].duration is None
    finally:
        db.close()


def test_les_liens_de_reseaux_sociaux_ne_sont_jamais_un_lien_de_candidature():
    urls = [
        "https://www.facebook.com/hashtag/emploici",
        "https://www.facebook.com/hashtag/recrutement",
        "https://whatsapp.com/channel/0029Vb9CkLaEAKW6hf87Ak03",
        "https://www.instagram.com/societe",
    ]
    assert choose_application_url(urls) is None
    # Un vrai lien de candidature reste choisi malgré les liens de réseaux.
    assert choose_application_url(urls + ["https://societe.com/careers/devops"]) == "https://societe.com/careers/devops"


def test_annonce_facebook_avec_hashtags_n_a_ni_faux_lien_ni_faux_whatsapp():
    from backend.documents.postuler import analyser_annonce

    texte = (
        "OFFRE D'EMPLOI : DEVOPS JUNIOR\n"
        "Envoyer votre CV à recrutement@global-itec.com\n"
        "Rejoins la chaîne : https://whatsapp.com/channel/0029Vb9CkLaEAKW6hf87Ak03\n"
        "[#EmploiCI](https://www.facebook.com/hashtag/emploici?__cft__[0]=AZje&__tn__=*NK-R) "
        "[#Recrutement](https://www.facebook.com/hashtag/recrutement?__tn__=*NK-R)"
    )
    a = analyser_annonce(texte)
    assert a.application_url is None
    assert a.whatsapp is None
    assert a.emails == ["recrutement@global-itec.com"]


def test_tri_par_score_et_score_minimum_dans_l_api():
    from fastapi.testclient import TestClient

    from backend.api.main import app

    db = SessionLocal()
    try:
        base = dict(is_relevant=True, categorie="tech", published_at=datetime.now(timezone.utc))
        db.add_all(
            [
                JobOffer(titre="SC-moyen", match_score=0.5, **base),
                JobOffer(titre="SC-haut", match_score=0.95, **base),
                JobOffer(titre="SC-nul", match_score=None, **base),
                JobOffer(titre="SC-bas", match_score=0.1, **base),
            ]
        )
        db.commit()
    finally:
        db.close()

    def _db_isolee():
        session = SessionLocal()
        try:
            yield session
        finally:
            session.close()

    app.dependency_overrides[get_db] = _db_isolee
    try:
        with TestClient(app) as client:
            tries = [o["titre"] for o in client.get("/offers?tri=score&limit=100").json()]
            filtres = {o["titre"] for o in client.get("/offers?score_min=0.5&limit=100").json()}
    finally:
        app.dependency_overrides.pop(get_db, None)

    # Les autres tests du fichier ont aussi créé des offres : on ne regarde que les nôtres.
    assert [x for x in tries if x.startswith("SC-")] == ["SC-haut", "SC-moyen", "SC-bas", "SC-nul"]
    assert {x for x in filtres if x.startswith("SC-")} == {"SC-haut", "SC-moyen"}
