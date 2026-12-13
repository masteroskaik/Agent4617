
from datetime import datetime, timezone

from sqlalchemy import (
    Column,
    Integer,
    String,
    Text,
    Boolean,
    Float,
    DateTime,
    ForeignKey,
    UniqueConstraint,
)
from sqlalchemy.orm import relationship

from backend.db.session import Base


def _utcnow():
    return datetime.now(timezone.utc)


class MessageBrut(Base):

    __tablename__ = "messages_bruts"

    id = Column(Integer, primary_key=True, index=True)

    source = Column(String(50), nullable=False, index=True)

    texte = Column(Text, nullable=True)

    texte_ocr = Column(Text, nullable=True)

    statut = Column(String(20), nullable=False, default="non_traite", index=True)

    tentatives = Column(Integer, nullable=False, default=0)

    created_at = Column(DateTime(timezone=True), default=_utcnow)

    offre = relationship("JobOffer", back_populates="message_brut", uselist=False)


class TelegramChannelState(Base):

    __tablename__ = "telegram_channel_state"

    id = Column(Integer, primary_key=True, index=True)
    channel = Column(String(255), nullable=False, unique=True, index=True)
    last_message_id = Column(Integer, nullable=False, default=0)
    updated_at = Column(DateTime(timezone=True), default=_utcnow, onupdate=_utcnow)


class FeedItemSeen(Base):

    __tablename__ = "feed_items_seen"

    id = Column(Integer, primary_key=True, index=True)
    source = Column(String(50), nullable=False, index=True)
    external_id = Column(String(255), nullable=False)
    created_at = Column(DateTime(timezone=True), default=_utcnow)

    __table_args__ = (
        UniqueConstraint("source", "external_id", name="uq_feed_source_external_id"),
    )


class JobOffer(Base):

    __tablename__ = "job_offers"

    id = Column(Integer, primary_key=True, index=True)

    message_brut_id = Column(Integer, ForeignKey("messages_bruts.id"), nullable=True)
    message_brut = relationship("MessageBrut", back_populates="offre")

    titre = Column(String(255), nullable=True)
    entreprise = Column(String(255), nullable=True)
    lieu = Column(String(255), nullable=True)
    langue = Column(String(10), nullable=True)
    contact_email = Column(String(255), nullable=True)
    contact_phone = Column(String(50), nullable=True)
    application_deadline = Column(String(50), nullable=True)
    experience_level = Column(String(100), nullable=True)
    categorie = Column(String(50), nullable=True)
    is_relevant = Column(Boolean, nullable=False, default=False, index=True)

    salary = Column(String(100), nullable=True)
    education_level = Column(String(100), nullable=True)
    work_mode = Column(String(50), nullable=True)
    soft_skills = Column(Text, nullable=True)
    benefits = Column(Text, nullable=True)
    summary = Column(Text, nullable=True)
    match_score = Column(Float, nullable=True)
    stack_technique = Column(Text, nullable=True)
    missions = Column(Text, nullable=True)

    # Postuler sans rouvrir le message d'origine
    application_url = Column(Text, nullable=True)
    source_url = Column(Text, nullable=True)
    whatsapp = Column(String(50), nullable=True)
    contract_type = Column(String(100), nullable=True)
    duration = Column(String(100), nullable=True)
    published_at = Column(DateTime(timezone=True), nullable=True)

    created_at = Column(DateTime(timezone=True), default=_utcnow)
