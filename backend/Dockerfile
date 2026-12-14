FROM python:3.13-slim AS base
WORKDIR /app
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 PIP_NO_CACHE_DIR=1
# requirements.lock fige les versions (voir docs/INSTALLATION.md)
COPY pyproject.toml requirements.lock* ./
COPY app ./app
RUN pip install . $(test -f requirements.lock && echo "-c requirements.lock")
COPY alembic.ini ./
COPY migrations ./migrations

FROM base AS dev
RUN pip install ".[dev]" $(test -f requirements.lock && echo "-c requirements.lock")

# Dernière étape : image de production, sans outils de test, utilisateur non root
FROM base AS runtime
RUN useradd --system --no-create-home app
USER app
EXPOSE 8000
CMD ["sh", "-c", "alembic upgrade head && uvicorn app.main:create_app --factory --host 0.0.0.0 --port 8000"]
