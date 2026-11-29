#!/bin/sh
# Sobe o MCRA no Render. O disco é efêmero: config sai do example + variáveis de
# ambiente (DATABASE_URL, MCRA_SECRET_KEY), e o dado mora no Supabase.
set -eu

[ -f config/settings.yaml ] || cp config/settings.yaml.example config/settings.yaml
mkdir -p data/snapshots data/reports data/logs data/uso

if [ -n "${DATABASE_URL:-}" ]; then
  python scripts/db_migrate.py
fi

exec python -m uvicorn app.api.main:app --host 0.0.0.0 --port "${PORT:-8000}"
