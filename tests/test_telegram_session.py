"""La collecte Telegram ne doit JAMAIS demander de saisie au clavier (PC ou GitHub)."""
import asyncio

from telethon.crypto import AuthKey
from telethon.sessions import StringSession

from backend.ingestion import collector_telegram as ct


class FauxClient:
    """Remplace TelegramClient : aucune connexion réseau."""

    instances = []

    def __init__(self, session, api_id, api_hash):
        self.session = session
        self.autorise = True
        self.connecte = False
        self.deconnecte = False
        FauxClient.instances.append(self)

    async def connect(self):
        self.connecte = True

    async def is_user_authorized(self):
        return self.autorise

    async def disconnect(self):
        self.deconnecte = True


def _preparer(monkeypatch, session_texte="", autorise=True):
    FauxClient.instances.clear()
    monkeypatch.setattr(ct, "TelegramClient", FauxClient)
    monkeypatch.setattr(ct, "TELEGRAM_API_ID", "123")
    monkeypatch.setattr(ct, "TELEGRAM_API_HASH", "hash")
    monkeypatch.setattr(ct, "TELEGRAM_CHANNELS", ["@canal_a", "@canal_b"])
    monkeypatch.setattr(ct, "TELEGRAM_SESSION_STRING", session_texte)
    monkeypatch.setattr(ct, "DELAI_ENTRE_CANAUX_SECONDES", 0)

    async def faux_canal(client, db, channel):
        return {"channel": channel, "traites": 1, "pertinents": 1, "erreurs": 0}

    monkeypatch.setattr(ct, "_collect_channel", faux_canal)
    if not autorise:
        original = FauxClient.__init__

        def init(self, *a, **k):
            original(self, *a, **k)
            self.autorise = False

        monkeypatch.setattr(FauxClient, "__init__", init)


def test_session_texte_remplace_le_fichier(monkeypatch):
    _preparer(monkeypatch, session_texte="")
    assert isinstance(ct._creer_client().session, str)  # fichier : le nom de la session

    _preparer(monkeypatch, session_texte="")
    modele = StringSession()
    modele.set_dc(2, "149.154.167.51", 443)
    modele.auth_key = AuthKey(b"0" * 256)  # clé factice : aucune connexion n'est faite
    monkeypatch.setattr(ct, "TELEGRAM_SESSION_STRING", modele.save())
    assert isinstance(ct._creer_client().session, StringSession)


def test_collecte_les_canaux_puis_se_deconnecte(monkeypatch):
    _preparer(monkeypatch)
    resultats = asyncio.run(ct.collect_all_channels())
    assert [r["channel"] for r in resultats] == ["@canal_a", "@canal_b"]
    client = FauxClient.instances[0]
    assert client.connecte and client.deconnecte


def test_session_perimee_ne_demande_rien_et_ne_collecte_rien(monkeypatch, caplog):
    _preparer(monkeypatch, autorise=False)
    with caplog.at_level("ERROR"):
        resultats = asyncio.run(ct.collect_all_channels())
    assert resultats == []
    assert FauxClient.instances[0].deconnecte
    assert "--session-string" in caplog.text
