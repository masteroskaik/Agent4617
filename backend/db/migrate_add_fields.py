import logging

from sqlalchemy import text

from backend.db.session import engine

logger = logging.getLogger(__name__)

COLONNES_A_AJOUTER = {
    "stack_technique": "TEXT",
    "missions": "TEXT",
    "application_url": "TEXT",
    "source_url": "TEXT",
    "whatsapp": "VARCHAR(50)",
    "contract_type": "VARCHAR(100)",
    "duration": "VARCHAR(100)",
    "published_at": "TIMESTAMPTZ",
}


def migrer(moteur=None, verbose=True):
    with (moteur or engine).begin() as connexion:
        dialecte = connexion.dialect.name

        for colonne, type_sql in COLONNES_A_AJOUTER.items():
            if dialecte == "sqlite" and type_sql == "TIMESTAMPTZ":
                type_sql = "DATETIME"
            if dialecte == "sqlite":
                existantes = {
                    row[1]
                    for row in connexion.execute(
                        text("PRAGMA table_info(job_offers)")
                    )
                }
                if colonne in existantes:
                    if verbose:
                        print(f"Colonne '{colonne}' déjà présente, ignorée.")
                    continue
                connexion.execute(
                    text(f"ALTER TABLE job_offers ADD COLUMN {colonne} {type_sql}")
                )
            else:
                connexion.execute(
                    text(
                        f"ALTER TABLE job_offers "
                        f"ADD COLUMN IF NOT EXISTS {colonne} {type_sql}"
                    )
                )
            if verbose:
                print(f"Colonne '{colonne}' ajoutée (ou déjà présente).")


if __name__ == "__main__":
    migrer()
    print("Migration terminée.")
