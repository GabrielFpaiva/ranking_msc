#!/usr/bin/env python3
"""CLI que aplica as migrações SQL pendentes no Postgres (Supabase).

Uso:
    DATABASE_URL=postgresql://... python scripts/db_migrate.py
    python scripts/db_migrate.py --config config/settings.yaml
"""

from __future__ import annotations

import argparse
import logging
import os
import sys
from pathlib import Path

import yaml

_SRC_DIR = Path(__file__).resolve().parents[1] / "src"
if str(_SRC_DIR) not in sys.path:
    sys.path.insert(0, str(_SRC_DIR))

from ranking_msc.config.settings import database_url_from  # noqa: E402
from ranking_msc.exceptions import RankingMSCError  # noqa: E402
from ranking_msc.io.db import apply_migrations, connect  # noqa: E402
from ranking_msc.services.users import import_yaml_users  # noqa: E402

_DEFAULT_CONFIG = Path(__file__).resolve().parents[1] / "config" / "settings.yaml"

logger = logging.getLogger("ranking_msc")


def main(argv: list[str] | None = None) -> int:
    """Conecta no banco da configuração e aplica as migrações que faltam."""
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--config", help="caminho do settings.yaml")
    parser.add_argument(
        "--importar-usuarios",
        action="store_true",
        help="copia para o banco os usuários do security.users do YAML que faltarem",
    )
    args = parser.parse_args(argv)
    logging.basicConfig(level=logging.INFO, format="%(message)s")
    try:
        config_path = Path(args.config or os.environ.get("RANKING_MSC_CONFIG", _DEFAULT_CONFIG))
        # YAML cru, sem load_settings(): com banco e ainda sem usuários a validação
        # recusaria a config, e é justamente este script que importa os usuários.
        texto = config_path.read_text(encoding="utf-8") if config_path.exists() else ""
        raw = yaml.safe_load(texto) or {}
        url = database_url_from(raw)
        with connect(url) as conn:
            novas = apply_migrations(conn)
        if args.importar_usuarios:
            logger.info("Usuários importados do YAML: %d", import_yaml_users(config_path, url))
    except RankingMSCError as exc:
        logger.error("%s", exc)
        return 1
    logger.info("Migrações aplicadas: %s", ", ".join(novas) if novas else "nenhuma (já em dia)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
