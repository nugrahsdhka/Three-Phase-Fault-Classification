FROM python:3.13-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1 \
    ML_ROOT=/srv \
    ARTIFACTS_DIR=/var/lib/phaseguard/artifacts \
    MPLCONFIGDIR=/tmp/matplotlib

# Build context: root repository (lihat docker-compose.yml).
WORKDIR /srv

# Dependency dipasang dulu agar layer-nya bisa di-cache; hash diverifikasi.
COPY backend/requirements.lock .
RUN pip install --require-hashes -r requirements.lock

COPY backend/alembic.ini .
COPY backend/alembic ./alembic
COPY backend/app ./app
# Kode ML dan dataset asli, disalin apa adanya (hanya dibaca).
COPY model ./model
COPY Data ./Data

RUN useradd --system --uid 10001 --no-create-home phaseguard \
    && mkdir -p /var/lib/phaseguard/artifacts \
    && chown -R phaseguard /var/lib/phaseguard
USER phaseguard

EXPOSE 8000
# --forwarded-allow-ips aman karena port ini tidak dipublikasikan: hanya Nginx yang terhubung.
CMD ["uvicorn", "app.main:create_app", "--factory", "--host", "0.0.0.0", "--port", "8000", "--no-access-log", \
     "--proxy-headers", "--forwarded-allow-ips", "*"]
