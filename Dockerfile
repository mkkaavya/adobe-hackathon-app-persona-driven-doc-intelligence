# ---------- Base ----------
FROM python:3.11-slim AS base

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1

# System deps that help with SSL, fonts, and some libs used by PyMuPDF/spaCy
RUN apt-get update && apt-get install -y --no-install-recommends \
    curl ca-certificates libglib2.0-0 libgl1 tini \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app

# ---------- Deps layer ----------
FROM base AS deps

# Copy and install Python dependencies first (better layer caching)
COPY backend/requirements.txt /app/backend/requirements.txt
RUN pip install --upgrade pip && pip install -r /app/backend/requirements.txt

# spaCy model + NLTK wordnet (install at build time for faster startup)
RUN python -m spacy download en_core_web_sm && \
    python - <<'PY'\nimport nltk; nltk.download('wordnet')\nPY

# ---------- App layer ----------
FROM deps AS app

# Copy backend + frontend
COPY backend /app/backend
COPY frontend /app/frontend

# Expose port
EXPOSE 8000

# Environment vars (provide real values at runtime)
# You can override these with `-e` flags or docker-compose.
ENV ADOBE_EMBED_CLIENT_ID="" \
    GEMINI_API_KEY="" \
    GOOGLE_APPLICATION_CREDENTIALS="/secrets/gcp_tts_sa.json"

# Create a secrets dir for your GCP JSON (mount at runtime)
RUN mkdir -p /secrets

# Make data dirs
RUN mkdir -p /app/backend/data/library /app/backend/data/current /app/backend/data/output /app/backend/data/audio

WORKDIR /app/backend

# tini for clean signal handling; run Uvicorn
ENTRYPOINT ["/usr/bin/tini", "--"]
CMD ["uvicorn", "app:app", "--host", "0.0.0.0", "--port", "8000"]
