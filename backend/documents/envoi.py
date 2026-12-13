"""Construction et envoi du mail de candidature.

Deux façons de l'utiliser :
- un fichier .eml (double-clic : s'ouvre dans ton application mail avec les
  pièces jointes, prêt à envoyer) ;
- un envoi direct par SMTP si SMTP_HOST / SMTP_USER / SMTP_PASSWORD sont dans
  le .env (pour Gmail : un « mot de passe d'application », pas ton mot de
  passe habituel)."""

import copy
import os
import smtplib
from email.message import EmailMessage
from pathlib import Path


def construire_email(
    expediteur: str,
    destinataire: str | None,
    objet: str,
    corps: str,
    pieces_jointes: list[str],
) -> EmailMessage:
    msg = EmailMessage()
    msg["From"] = expediteur
    msg["To"] = destinataire or ""
    msg["Subject"] = objet
    # Outlook ouvre alors le .eml comme un brouillon modifiable, pas comme un
    # message reçu.
    msg["X-Unsent"] = "1"
    msg.set_content(corps)

    for chemin in pieces_jointes:
        fichier = Path(chemin)
        msg.add_attachment(
            fichier.read_bytes(),
            maintype="application",
            subtype="pdf",
            filename=fichier.name,
        )
    return msg


def ecrire_eml(msg: EmailMessage, chemin: str) -> str:
    Path(chemin).write_bytes(bytes(msg))
    return chemin


def smtp_configure() -> bool:
    return bool(
        os.getenv("SMTP_HOST") and os.getenv("SMTP_USER") and os.getenv("SMTP_PASSWORD")
    )


def expediteur_par_defaut(email_profil: str) -> str:
    return os.getenv("SMTP_FROM") or os.getenv("SMTP_USER") or email_profil


def envoyer_smtp(msg: EmailMessage) -> None:
    if not smtp_configure():
        raise RuntimeError(
            "Envoi impossible : SMTP_HOST, SMTP_USER et SMTP_PASSWORD "
            "manquent dans le .env."
        )
    if not msg["To"]:
        raise RuntimeError("Envoi impossible : aucun destinataire.")

    a_envoyer = copy.deepcopy(msg)
    del a_envoyer["X-Unsent"]

    hote = os.getenv("SMTP_HOST")
    port = int(os.getenv("SMTP_PORT") or "587")  # vide = 587
    utilisateur = os.getenv("SMTP_USER")
    mot_de_passe = os.getenv("SMTP_PASSWORD")

    if port == 465:
        with smtplib.SMTP_SSL(hote, port, timeout=30) as serveur:
            serveur.login(utilisateur, mot_de_passe)
            serveur.send_message(a_envoyer)
    else:
        with smtplib.SMTP(hote, port, timeout=30) as serveur:
            serveur.starttls()
            serveur.login(utilisateur, mot_de_passe)
            serveur.send_message(a_envoyer)
