"""La purge supprime ce qui a plus de 2 mois, et seulement cela."""

from datetime import datetime, timedelta, timezone

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from backend.db.models import Base, FeedItemSeen, JobOffer, MessageBrut
from backend.db.purge import JOURS_MINIMUM, duree_retention, purger_anciennes_offres

MAINTENANT = datetime(2026, 12, 12, 12, 0, tzinfo=timezone.utc)


def jours(n):
    return MAINTENANT - timedelta(days=n)


@pytest.fixture()
def db():
    # Base mémoire PROPRE à chaque test : on n'efface rien des autres tests.
    moteur = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(moteur)
    session = sessionmaker(bind=moteur)()
    yield session
    session.close()


def _message(db, age, statut="traite", source="telegram"):
    m = MessageBrut(source=source, texte="annonce", statut=statut, created_at=jours(age))
    db.add(m)
    db.flush()
    return m


def _offre(db, message, age_creation, age_publication=None, titre="Poste"):
    o = JobOffer(
        message_brut_id=message.id, titre=titre, is_relevant=True,
        created_at=jours(age_creation),
        published_at=jours(age_publication) if age_publication is not None else None,
    )
    db.add(o)
    db.flush()
    return o


def test_supprime_les_offres_de_plus_de_2_mois_et_garde_les_recentes(db):
    vieille = _offre(db, _message(db, 70), 70, titre="vieille")
    recente = _offre(db, _message(db, 10), 10, titre="récente")
    db.commit()
    id_vieille, id_recente = vieille.id, recente.id

    bilan = purger_anciennes_offres(db, jours=60, maintenant=MAINTENANT)

    assert bilan["offres"] == 1
    restantes = {o.titre for o in db.query(JobOffer).all()}
    assert restantes == {"récente"}
    assert db.get(JobOffer, id_vieille) is None and db.get(JobOffer, id_recente)


def test_la_date_de_publication_prime_sur_la_date_de_collecte(db):
    # Collectée hier, mais publiée il y a 90 jours : elle est périmée.
    _offre(db, _message(db, 1), 1, age_publication=90, titre="périmée")
    # Collectée il y a 80 jours, mais publiée il y a 20 jours : elle est valable.
    _offre(db, _message(db, 80), 80, age_publication=20, titre="valable")
    db.commit()

    purger_anciennes_offres(db, jours=60, maintenant=MAINTENANT)

    assert {o.titre for o in db.query(JobOffer).all()} == {"valable"}


def test_supprime_les_vieux_messages_sans_offre_mais_pas_les_recents(db):
    _message(db, 100, statut="ecarte")
    _message(db, 5, statut="ecarte")
    db.commit()

    bilan = purger_anciennes_offres(db, jours=60, maintenant=MAINTENANT)

    assert bilan["messages"] == 1
    assert db.query(MessageBrut).count() == 1


def test_ne_supprime_pas_un_message_dont_l_offre_est_conservee(db):
    # Message ancien, mais son offre est publiée récemment : on garde les deux.
    message = _message(db, 100)
    _offre(db, message, 100, age_publication=5, titre="garde")
    db.commit()

    purger_anciennes_offres(db, jours=60, maintenant=MAINTENANT)

    assert db.query(JobOffer).count() == 1
    assert db.query(MessageBrut).count() == 1


def test_offre_et_message_anciens_partent_ensemble(db):
    _offre(db, _message(db, 90), 90)
    db.commit()

    bilan = purger_anciennes_offres(db, jours=60, maintenant=MAINTENANT)

    assert (bilan["offres"], bilan["messages"]) == (1, 1)
    assert db.query(JobOffer).count() == 0 and db.query(MessageBrut).count() == 0


def test_garde_la_memoire_des_annonces_deja_vues(db):
    # Sans elle, une annonce supprimée serait collectée une seconde fois.
    db.add(FeedItemSeen(source="feed_francetravail", external_id="X1", created_at=jours(300)))
    _offre(db, _message(db, 90), 90)
    db.commit()

    purger_anciennes_offres(db, jours=60, maintenant=MAINTENANT)

    assert db.query(FeedItemSeen).count() == 1


def test_simulation_ne_supprime_rien(db):
    _offre(db, _message(db, 90), 90)
    db.commit()

    bilan = purger_anciennes_offres(db, jours=60, simuler=True, maintenant=MAINTENANT)

    assert bilan["simule"] is True and bilan["offres"] == 1
    assert db.query(JobOffer).count() == 1 and db.query(MessageBrut).count() == 1


def test_garde_fou_contre_une_duree_absurde(db):
    # Même avec 0 jour demandé, on ne supprime rien de plus récent que 7 jours.
    _offre(db, _message(db, 3), 3, titre="récente")
    _offre(db, _message(db, 30), 30, titre="ancienne")
    db.commit()

    bilan = purger_anciennes_offres(db, jours=0, maintenant=MAINTENANT)

    assert bilan["jours"] == JOURS_MINIMUM
    assert {o.titre for o in db.query(JobOffer).all()} == {"récente"}


def test_duree_par_defaut_et_variable_d_environnement(monkeypatch):
    monkeypatch.delenv("RETENTION_JOURS", raising=False)
    assert duree_retention() == 60
    monkeypatch.setenv("RETENTION_JOURS", "90")
    assert duree_retention() == 90
    monkeypatch.setenv("RETENTION_JOURS", "0")
    assert duree_retention() == JOURS_MINIMUM
    monkeypatch.setenv("RETENTION_JOURS", "abc")
    assert duree_retention() == 60
