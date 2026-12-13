import argparse
import asyncio
import logging
import os
import time

from sqlalchemy.exc import OperationalError
from sqlalchemy.orm import Session
from telethon import TelegramClient
from telethon.tl.types import MessageEntityTextUrl

from backend.db.models import TelegramChannelState
from backend.db.session import SessionLocal, engine, init_db
from backend.ingestion.pipeline import SourceMeta, process_message

logger = logging.getLogger(__name__)

TELEGRAM_API_ID = os.getenv("TELEGRAM_API_ID")
TELEGRAM_API_HASH = os.getenv("TELEGRAM_API_HASH")
TELEGRAM_SESSION_NAME = os.getenv("TELEGRAM_SESSION_NAME", "agent4617_session")
TELEGRAM_CHANNELS = [
    c.strip() for c in os.getenv("TELEGRAM_CHANNELS", "").split(",") if c.strip()
]

DELAI_ENTRE_CANAUX_SECONDES = 5
MAX_MESSAGES_PAR_CANAL = 50
MAX_TENTATIVES_RESEAU = 4


async def _avec_reprise(operation, db: Session, description: str):
    """Rejoue une opération base de données si la connexion a été coupée."""
    for tentative in range(1, MAX_TENTATIVES_RESEAU + 1):
        try:
            return operation()
        except OperationalError:
            db.rollback()
            engine.dispose()
            if tentative == MAX_TENTATIVES_RESEAU:
                raise
            attente = 3 * tentative
            logger.warning(
                "Connexion à la base coupée (%s), nouvelle tentative %s/%s dans %ss",
                description, tentative + 1, MAX_TENTATIVES_RESEAU, attente,
            )
            await asyncio.sleep(attente)


def _get_or_create_state(db: Session, channel: str) -> TelegramChannelState:
    state = (
        db.query(TelegramChannelState)
        .filter(TelegramChannelState.channel == channel)
        .first()
    )
    if not state:
        state = TelegramChannelState(channel=channel, last_message_id=0)
        db.add(state)
        db.commit()
        db.refresh(state)
    return state


def _meta_depuis_message(message, entity, channel: str) -> SourceMeta:
    """Liens cachés derrière un texte ou un bouton (absents de message.message),
    lien public du message et date de publication. Les URLs visibles dans le
    texte sont déjà trouvées par le pipeline : les relire ici via les entités
    donnerait des fragments faux (décalage d'offset avec les emojis)."""
    liens: list[str] = []
    try:
        for ent, _ in message.get_entities_text():
            if isinstance(ent, MessageEntityTextUrl) and ent.url:
                liens.append(ent.url)
        for ligne in message.buttons or []:
            liens.extend(b.url for b in ligne if getattr(b, "url", None))
    except Exception:
        logger.debug("Liens du message %s non lisibles", getattr(message, "id", "?"))

    nom = (getattr(entity, "username", None) or channel).lstrip("@")
    source_url = None if nom.lstrip("-").isdigit() else f"https://t.me/{nom}/{message.id}"
    return SourceMeta(liens=liens, source_url=source_url, published_at=message.date)


async def _collect_channel(client: TelegramClient, db: Session, channel: str) -> dict:
    state = _get_or_create_state(db, channel)
    plus_grand_id_vu = state.last_message_id

    resultat = {"channel": channel, "traites": 0, "pertinents": 0, "erreurs": 0}
    premier_echec_id = None

    try:
        entity = await client.get_entity(channel)
    except Exception:
        logger.exception("Impossible d'accéder au canal %s", channel)
        resultat["erreurs"] += 1
        return resultat

    if state.last_message_id == 0:
        # Premier passage : les offres récentes comptent, pas l'historique.
        messages = [
            m
            async for m in client.iter_messages(
                entity, limit=MAX_MESSAGES_PAR_CANAL
            )
        ]
        messages.reverse()
    else:
        messages = [
            m
            async for m in client.iter_messages(
                entity,
                min_id=state.last_message_id,
                limit=MAX_MESSAGES_PAR_CANAL,
                reverse=True,
            )
        ]

    for message in messages:
        try:
            texte = message.message or None
            image_bytes = None

            if message.photo:
                image_bytes = await client.download_media(message, file=bytes)

            if not texte and not image_bytes:
                plus_grand_id_vu = max(plus_grand_id_vu, message.id)
                continue

            result = await _avec_reprise(
                lambda: process_message(
                    db,
                    source="telegram",
                    texte=texte,
                    image_bytes=image_bytes,
                    meta=_meta_depuis_message(message, entity, channel),
                ),
                db,
                f"message {message.id}",
            )
            resultat["traites"] += 1
            if result["statut"] == "pertinent":
                resultat["pertinents"] += 1

            plus_grand_id_vu = max(plus_grand_id_vu, message.id)

        except OperationalError:
            db.rollback()
            logger.error(
                "Message %s du canal %s abandonné : réseau instable "
                "(il sera retraité à la prochaine collecte)",
                message.id, channel,
            )
            resultat["erreurs"] += 1
            if premier_echec_id is None:
                premier_echec_id = message.id
        except Exception:
            db.rollback()
            logger.exception(
                "Échec du traitement d'un message du canal %s", channel
            )
            resultat["erreurs"] += 1

    def _sauver_etat():
        a_sauver = plus_grand_id_vu
        if premier_echec_id is not None:
            a_sauver = min(a_sauver, premier_echec_id - 1)
        state.last_message_id = max(a_sauver, 0)
        db.commit()

    await _avec_reprise(_sauver_etat, db, "sauvegarde de l'état du canal")

    return resultat


async def collect_all_channels() -> list[dict]:
    if not TELEGRAM_API_ID or not TELEGRAM_API_HASH:
        logger.warning(
            "TELEGRAM_API_ID / TELEGRAM_API_HASH absents : collecte ignorée."
        )
        return []

    if not TELEGRAM_CHANNELS:
        logger.warning("TELEGRAM_CHANNELS vide : aucun canal à collecter.")
        return []

    resultats = []
    db = SessionLocal()
    try:
        async with TelegramClient(
            TELEGRAM_SESSION_NAME, int(TELEGRAM_API_ID), TELEGRAM_API_HASH
        ) as client:
            for channel in TELEGRAM_CHANNELS:
                resultat = await _collect_channel(client, db, channel)
                resultats.append(resultat)
                await asyncio.sleep(DELAI_ENTRE_CANAUX_SECONDES)
    finally:
        db.close()

    return resultats


async def _login_seulement():
    async with TelegramClient(
        TELEGRAM_SESSION_NAME, int(TELEGRAM_API_ID), TELEGRAM_API_HASH
    ) as client:
        moi = await client.get_me()
        print(f"Connecté en tant que : {moi.first_name} ({moi.phone})")
        print(f"Session enregistrée dans {TELEGRAM_SESSION_NAME}.session")


def main():
    logging.basicConfig(level=logging.INFO)
    for tentative in range(1, MAX_TENTATIVES_RESEAU + 1):
        try:
            init_db()
            break
        except OperationalError:
            engine.dispose()
            if tentative == MAX_TENTATIVES_RESEAU:
                print(
                    "Impossible de joindre la base de données après "
                    f"{MAX_TENTATIVES_RESEAU} essais : vérifie ta connexion "
                    "internet puis relance."
                )
                return
            print(f"Base injoignable, nouvel essai {tentative + 1}/{MAX_TENTATIVES_RESEAU}...")
            time.sleep(3 * tentative)

    parser = argparse.ArgumentParser(description="Collecteur Telegram - Agent 4617")
    parser.add_argument(
        "--login",
        action="store_true",
        help="Se connecter une première fois (interactif) sans collecter.",
    )
    args = parser.parse_args()

    if not TELEGRAM_API_ID or not TELEGRAM_API_HASH:
        print(
            "TELEGRAM_API_ID et TELEGRAM_API_HASH doivent être définis dans .env "
            "avant de pouvoir se connecter à Telegram."
        )
        return

    if args.login:
        asyncio.run(_login_seulement())
        return

    resultats = asyncio.run(collect_all_channels())
    for r in resultats:
        print(
            f"{r['channel']} : {r['traites']} message(s) traité(s), "
            f"{r['pertinents']} pertinent(s), {r['erreurs']} erreur(s)"
        )


if __name__ == "__main__":
    main()
