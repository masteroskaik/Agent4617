import os
import socket
import sys
from urllib.parse import urlparse

from dotenv import load_dotenv

os.environ.setdefault("LC_MESSAGES", "C")
os.environ.setdefault("PGCLIENTENCODING", "utf8")

load_dotenv()


def main():
    url = os.getenv("DATABASE_URL")
    if not url:
        print("1) DATABASE_URL est VIDE : le fichier .env n'est pas lu ou la ligne manque.")
        print("   Vérifie que .env est bien dans le dossier du projet (à côté de main.py).")
        return

    u = urlparse(url)
    print(f"1) DATABASE_URL trouvée : hôte={u.hostname} port={u.port or 5432} "
          f"base={u.path.lstrip('/')} utilisateur={u.username} "
          f"mot_de_passe={'oui' if u.password else 'NON'} "
          f"sslmode={'oui' if 'sslmode' in (u.query or '') else 'NON'}")

    try:
        ips = {a[4][0] for a in socket.getaddrinfo(u.hostname, u.port or 5432)}
        print(f"2) DNS OK : {', '.join(sorted(ips))}")
    except OSError as e:
        print(f"2) DNS ÉCHEC : {e}")
        print("   -> Problème réseau/DNS de ton PC (voir flushdns / DNS 8.8.8.8).")
        return

    try:
        socket.create_connection((u.hostname, u.port or 5432), timeout=10).close()
        print("3) Connexion TCP OK (le serveur répond).")
    except OSError as e:
        print(f"3) TCP ÉCHEC : {e}")
        print("   -> Réseau/pare-feu/VPN/proxy bloque l'accès, ou la base Neon est arrêtée.")
        return

    try:
        import psycopg2

        conn = psycopg2.connect(url, connect_timeout=15)
        cur = conn.cursor()
        cur.execute("SELECT count(*) FROM job_offers")
        print(f"4) Connexion base OK : {cur.fetchone()[0]} offre(s) dans job_offers.")
        conn.close()
    except Exception as e:
        print(f"4) Connexion base ÉCHEC : {type(e).__name__}: {e!r}")
        print("   -> Mot de passe/URL incorrects, ou projet Neon suspendu/quota atteint.")
        sys.exit(1)

    # 5) Même chemin que le serveur (SQLAlchemy + options du projet).
    try:
        from sqlalchemy import text

        from backend.db.session import engine

        with engine.connect() as c:
            n = c.execute(text("SELECT count(*) FROM job_offers")).scalar()
        print(f"5) Connexion comme le serveur OK : {n} offre(s).")
    except Exception as e:
        print(f"5) Connexion comme le serveur ÉCHEC : {type(e).__name__}: {e!r}")
        print("   -> La base répond, mais pas avec les options du serveur.")
        sys.exit(1)


if __name__ == "__main__":
    main()
