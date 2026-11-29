# Imagem do MCRA web (F7-08): Render free + Supabase. Build do React servido pela API.
FROM node:20-bookworm-slim AS frontend-builder
WORKDIR /app/web
COPY web/package.json web/package-lock.json ./
RUN npm ci
COPY web/ ./
RUN npm run build

FROM python:3.12-slim AS runtime
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 PIP_NO_CACHE_DIR=1
WORKDIR /app
COPY pyproject.toml README.md ./
COPY app ./app
COPY src ./src
COPY ref ./ref
COPY config/settings.yaml.example ./config/settings.yaml.example
COPY scripts/db_migrate.py scripts/create_user.py ./scripts/
COPY --from=frontend-builder /app/web/dist ./web/dist
COPY docker/entrypoint.sh ./docker/entrypoint.sh
RUN chmod +x docker/entrypoint.sh && pip install .
EXPOSE 8000
ENTRYPOINT ["/app/docker/entrypoint.sh"]
