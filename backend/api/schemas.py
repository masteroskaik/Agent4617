from datetime import datetime

from pydantic import BaseModel, ConfigDict


class JobOfferOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    titre: str | None = None
    entreprise: str | None = None
    lieu: str | None = None
    contact_email: str | None = None
    contact_phone: str | None = None
    experience_level: str | None = None
    categorie: str | None = None
    is_relevant: bool
    salary: str | None = None
    education_level: str | None = None
    work_mode: str | None = None
    soft_skills: str | None = None
    benefits: str | None = None
    summary: str | None = None
    match_score: float | None = None
    stack_technique: str | None = None
    missions: str | None = None
    application_url: str | None = None
    source_url: str | None = None
    whatsapp: str | None = None
    contract_type: str | None = None
    duration: str | None = None
    application_deadline: str | None = None
    published_at: datetime | None = None
    created_at: datetime
    # Calculé à la volée : ia, data, mobile_web ou devops_cyber.
    profil_conseille: str | None = None


class ImportEcarteOut(BaseModel):
    statut: str
    message_brut_id: int


class ImportPertinentOut(BaseModel):
    statut: str
    message_brut_id: int
    offre: JobOfferOut
