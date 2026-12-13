# Image de l'API Agent 4617 (utilisée par Render).
#
# Pourquoi Docker : le serveur a besoin de programmes système que l'environnement
# Python « simple » de Render n'installe pas :
#   - Tesseract  : lire le texte des captures d'annonces (OCR, français + anglais)
#   - Pango      : fabriquer les PDF (CV et lettre) avec WeasyPrint
FROM python:3.12-slim-bookworm

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1

RUN apt-get update \
 && apt-get install -y --no-install-recommends \
      tesseract-ocr tesseract-ocr-fra tesseract-ocr-eng \
      libpango-1.0-0 libpangoft2-1.0-0 libharfbuzz-subset0 \
      fonts-liberation \
 && rm -rf /var/lib/apt/lists/*

WORKDIR /app

# Les dépendances d'abord : cette couche est réutilisée tant que requirements.txt
# ne change pas, ce qui accélère les déploiements suivants.
COPY requirements.txt .
RUN pip install -r requirements.txt

COPY backend ./backend

# Le serveur ne tourne pas en administrateur.
RUN useradd --create-home --uid 10001 appuser && chown -R appuser /app
USER appuser

EXPOSE 8000

# Render fournit le port dans la variable PORT.
HEALTHCHECK --interval=30s --timeout=5s --start-period=40s --retries=3 \
  CMD python -c "import os,urllib.request; urllib.request.urlopen('http://127.0.0.1:'+os.environ.get('PORT','8000')+'/health', timeout=4)"

CMD ["sh", "-c", "exec uvicorn backend.api.main:app --host 0.0.0.0 --port ${PORT:-8000}"]
