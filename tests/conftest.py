"""Isole les tests de ton vrai environnement.

Sans ça, un .env rempli (DATABASE_URL, clés Telegram, France Travail, Groq)
fait que les tests écrivent dans la vraie base Neon et lancent de vraies
collectes (14 minutes, appels Groq). Les variables sont mises à vide AVANT
l'import du code : python-dotenv ne remplace pas une variable déjà définie,
même vide, donc le .env n'est pas relu."""

import os

import pytest

# Pas de purge au démarrage de l'API pendant les tests (la base mémoire est partagée).
os.environ["PURGE_AU_DEMARRAGE"] = "0"

for _variable in (
    "DATABASE_URL",
    "TELEGRAM_API_ID",
    "TELEGRAM_API_HASH",
    "TELEGRAM_CHANNELS",
    "GROQ_API_KEY",
    "FRANCE_TRAVAIL_CLIENT_ID",
    "FRANCE_TRAVAIL_CLIENT_SECRET",
    "DOCS_PASSWORD",
    "SMTP_HOST",
    "SMTP_PORT",
    "SMTP_USER",
    "SMTP_PASSWORD",
    "SMTP_FROM",
):
    os.environ[_variable] = ""


@pytest.fixture(autouse=True)
def _reinitialiser_compteur_mdp():
    """Les mauvais mots de passe des tests ne doivent pas bloquer les suivants."""
    from backend.api import securite

    securite.reinitialiser()
    yield
