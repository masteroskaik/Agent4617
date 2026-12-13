"""Protection de l'accès par mot de passe contre les essais en rafale.

Après MAX_ECHECS_MDP mauvais mots de passe (4 par défaut) venant de la même
adresse IP pendant FENETRE_MDP_MINUTES minutes (60 par défaut), les essais
suivants sont refusés (429), même si le mot de passe est bon. Seuls les
échecs comptent : se connecter avec le bon mot de passe ne bloque jamais.

Le compteur est en mémoire : il repart à zéro au redémarrage du serveur.

Derrière un hébergeur (Render, Railway...), mets TRUST_PROXY=1 pour lire la
vraie IP dans l'en-tête X-Forwarded-For ; sinon tous les visiteurs auraient
l'adresse du proxy.
"""

import hmac
import os
import time
from collections import defaultdict, deque

from fastapi import HTTPException, Request

_echecs: dict[str, deque] = defaultdict(deque)


def ip_client(request: Request) -> str:
    """Adresse IP du visiteur.

    Chez un hébergeur (TRUST_PROXY=1), l'IP vient de X-Forwarded-For. On lit
    cet en-tête PAR LA FIN : les premières valeurs sont écrites par le visiteur
    et peuvent être falsifiées (c'est ainsi qu'on contournerait le blocage).
    TRUST_PROXY_HOPS = nombre d'intermédiaires de confiance devant le serveur
    (1 par défaut). Vérifie dans le journal que l'IP affichée est bien la tienne.
    """
    directe = request.client.host if request.client else "inconnue"
    if os.getenv("TRUST_PROXY") != "1":
        return directe
    try:
        sauts = max(int(os.getenv("TRUST_PROXY_HOPS", "1")), 1)
    except ValueError:
        sauts = 1
    transmises = [
        p.strip() for p in request.headers.get("x-forwarded-for", "").split(",") if p.strip()
    ]
    return transmises[-sauts] if len(transmises) >= sauts else directe


def verifier_acces(request: Request, mot_de_passe_recu: str) -> None:
    attendu = os.getenv("DOCS_PASSWORD", "")
    ip = ip_client(request)
    maintenant = time.monotonic()
    maximum = int(os.getenv("MAX_ECHECS_MDP", "4"))
    fenetre = int(os.getenv("FENETRE_MDP_MINUTES", "60")) * 60

    if len(_echecs) > 10_000:  # évite une croissance sans limite
        _echecs.clear()
    file = _echecs[ip]
    while file and maintenant - file[0] > fenetre:
        file.popleft()

    if len(file) >= maximum:
        attente = int(fenetre - (maintenant - file[0])) + 1
        _noter(request, "auth_bloquee", attente_s=attente)
        raise HTTPException(
            status_code=429,
            detail="Trop de tentatives. Réessaie dans quelques minutes.",
            headers={"Retry-After": str(attente)},
        )

    valide = bool(attendu) and hmac.compare_digest(
        mot_de_passe_recu.encode("utf-8"), attendu.encode("utf-8")
    )
    if not valide:
        file.append(maintenant)
        _noter(request, "auth_refusee", essais_restants=max(maximum - len(file), 0))
        raise HTTPException(status_code=401, detail="Mot de passe invalide ou absent.")
    if not file:
        _echecs.pop(ip, None)


def _noter(request: Request, evenement: str, **details) -> None:
    from backend.api import audit  # import tardif : audit.py dépend de ce module

    audit.journaliser(request, evenement, route=request.url.path, **details)


def reinitialiser() -> None:
    """Vide les compteurs (utilisé par les tests)."""
    _echecs.clear()
