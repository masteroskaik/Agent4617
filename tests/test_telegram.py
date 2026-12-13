"""
Tests du collecteur Telegram — sans connexion réelle (impossible sans
de vrais identifiants et une vraie authentification par téléphone).

Ce qu'on peut vérifier sans compte Telegram :
- le pipeline commun (process_message) traite un message "comme si"
  il venait de Telegram, exactement comme un message manuel ;
- le suivi de progression par canal (TelegramChannelState) fonctionne ;
- l'absence d'identifiants ne fait pas planter le module.
"""

from backend.db.session import SessionLocal, init_db
from backend.ingestion.collector_telegram import _get_or_create_state, collect_all_channels
from backend.ingestion.pipeline import process_message
import asyncio


def setup_module(module):
    init_db()


def test_process_message_source_telegram():
    db = SessionLocal()
    try:
        result = process_message(
            db,
            source="telegram",
            texte="Recherche ingénieur DevOps, Antananarivo. Contact: jobs@societe.mg",
        )
        assert result["statut"] == "pertinent"
        assert result["offre"].contact_email == "jobs@societe.mg"
    finally:
        db.close()


def test_channel_state_created_once():
    db = SessionLocal()
    try:
        state1 = _get_or_create_state(db, "@canal_test")
        state2 = _get_or_create_state(db, "@canal_test")
        assert state1.id == state2.id
        assert state1.last_message_id == 0
    finally:
        db.close()


def test_collect_all_channels_sans_identifiants():
    # Sans TELEGRAM_API_ID/HASH configurés dans l'environnement de test,
    # la collecte doit retourner une liste vide sans lever d'exception.
    resultats = asyncio.run(collect_all_channels())
    assert resultats == []
