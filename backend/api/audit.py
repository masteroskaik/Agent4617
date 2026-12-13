"""Journal « qui a fait quoi » : une ligne JSON par événement, sur la sortie standard.

Sur Render, la sortie standard devient l'onglet « Logs » : tu peux y chercher
un mot (ex. auth_bloquee, import_offre, une adresse IP) et voir qui a fait quoi.

Chaque ligne contient : l'heure (t, UTC), l'événement, l'adresse IP, un numéro
de requête (id, aussi renvoyé dans l'en-tête X-Request-ID) et des détails.

Ce qui n'est JAMAIS écrit : mots de passe, contenu des annonces, des messages
de l'assistant et des e-mails, adresses e-mail complètes (seul le domaine).
"""

import json
import logging
import sys
import time
import uuid
from datetime import datetime, timezone

from fastapi import Request

from backend.api.securite import ip_client

journal = logging.getLogger("audit")
_MOTS_INTERDITS = ("password", "mdp", "secret", "token", "authorization", "cookie")


def configurer() -> None:
    """Branche le journal sur la sortie standard (une seule fois)."""
    if journal.handlers:
        return
    sortie = logging.StreamHandler(sys.stdout)
    sortie.setFormatter(logging.Formatter("%(message)s"))
    journal.addHandler(sortie)
    journal.setLevel(logging.INFO)


def domaine(adresse: str | None) -> str | None:
    """« prenom@societe.com » -> « societe.com » (on ne garde pas l'adresse)."""
    if not adresse or "@" not in adresse:
        return None
    return adresse.rsplit("@", 1)[1].strip().lower()[:80]


def journaliser(request: Request, evenement: str, **details) -> None:
    ligne = {
        "t": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "evenement": evenement,
        "ip": ip_client(request),
        "id": getattr(request.state, "request_id", None),
    }
    for cle, valeur in details.items():
        if any(mot in cle.lower() for mot in _MOTS_INTERDITS):
            continue
        ligne[cle] = valeur
    journal.info(json.dumps(ligne, ensure_ascii=False, default=str))


async def middleware(request: Request, call_next):
    """Numérote chaque requête et journalise : méthode, route, statut, durée."""
    request.state.request_id = uuid.uuid4().hex[:12]
    debut = time.perf_counter()

    def route() -> str:
        modele = getattr(request.scope.get("route"), "path", None)
        return modele or request.url.path

    try:
        reponse = await call_next(request)
    except Exception:
        journaliser(
            request, "erreur_serveur", methode=request.method, route=route(),
            duree_ms=round((time.perf_counter() - debut) * 1000),
        )
        raise

    reponse.headers["X-Request-ID"] = request.state.request_id
    # /health est appelé toutes les 5 minutes par la surveillance : on ne le
    # note que s'il échoue. Les pré-requêtes CORS (OPTIONS) sont du bruit.
    if request.method != "OPTIONS" and (request.url.path != "/health" or reponse.status_code != 200):
        journaliser(
            request, "requete", methode=request.method, route=route(),
            statut=reponse.status_code,
            duree_ms=round((time.perf_counter() - debut) * 1000),
            agent=(request.headers.get("user-agent") or "")[:80],
        )
    return reponse
