
import os

from dotenv import load_dotenv
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, declarative_base
from sqlalchemy.pool import StaticPool

load_dotenv()

Base = declarative_base()

DATABASE_URL = os.getenv("DATABASE_URL")

if DATABASE_URL and DATABASE_URL.startswith("postgres"):
    _connect_args = {"connect_timeout": 20}
    if os.name != "nt":
        # Sous Windows, ces options de keepalive font échouer la connexion
        # avec une erreur vide : on ne les envoie qu'ailleurs (Linux, Render...).
        _connect_args.update(
            keepalives=1, keepalives_idle=30, keepalives_interval=10, keepalives_count=5
        )
    engine = create_engine(
        DATABASE_URL,
        pool_pre_ping=True,
        pool_recycle=240,
        connect_args=_connect_args,
    )
elif DATABASE_URL:
    engine = create_engine(DATABASE_URL, pool_pre_ping=True)
else:
    engine = create_engine(
        "sqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )

SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def init_db():
    from backend.db import models  # noqa: F401  (enregistre les tables)

    Base.metadata.create_all(bind=engine)

    # create_all ne modifie pas une table existante : on ajoute les colonnes
    # manquantes (idempotent), pour qu'un oubli de migration ne casse rien.
    from backend.db.migrate_add_fields import migrer

    migrer(verbose=False)
