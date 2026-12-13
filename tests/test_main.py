from backend.db.session import init_db


def setup_module(module):
    init_db()


def test_main_sans_identifiants_ne_leve_aucune_exception():
    """Sans TELEGRAM_*/FRANCE_TRAVAIL_* dans l'environnement, main() doit
    simplement ignorer chaque étape et se terminer proprement — c'est ce
    qui permet de planifier la tâche avant même d'avoir toutes les clés."""
    import main as ingestion_main

    ingestion_main.main()  # ne doit lever aucune exception
