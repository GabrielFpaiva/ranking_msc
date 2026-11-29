"""
app.api.deps
~~~~~~~~~~~~

Dependências compartilhadas entre rotas: settings carregado, logger configurado,
paths absolutos do projeto e autenticação JWT.

Carrega ``ranking_msc.rules`` por side-effect na importação para popular
RULE_REGISTRY antes que qualquer rota tente listar regras.
"""

from __future__ import annotations

import logging
import os
import sys
from functools import lru_cache
from pathlib import Path

from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer

# Adicionar src/ ao path antes de importar ranking_msc.
from app.api.paths import resolve_root  # noqa: E402

_PROJECT_ROOT = resolve_root()
sys.path.insert(0, str(_PROJECT_ROOT / "src"))

import ranking_msc.rules  # noqa: E402, F401  -- popular RULE_REGISTRY
from ranking_msc.config.settings import Settings, load_settings  # noqa: E402
from ranking_msc.io.store import SnapshotStore, make_store  # noqa: E402
from ranking_msc.outputs.logs import setup_logging  # noqa: E402

PROJECT_ROOT: Path = _PROJECT_ROOT

_oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/api/auth/token")


def get_config_path() -> Path:
    """Resolve o caminho do ``settings.yaml``.

    Honra a variável de ambiente ``RANKING_MSC_CONFIG`` (mesma semântica do
    loader e dos CLIs); sem ela, usa ``<raiz do projeto>/config/settings.yaml``.
    """
    env_path = os.environ.get("RANKING_MSC_CONFIG")
    return Path(env_path) if env_path else PROJECT_ROOT / "config" / "settings.yaml"


def get_invites_config_path() -> Path:
    """Resolve o caminho do ``config/invites.yaml`` (chave pública e link do instalador).

    Sai da raiz dos recursos embutidos (``resolve_root``), não da pasta de config
    local: o arquivo é versionado e viaja dentro do instalador. É dependência do
    FastAPI para os testes apontarem para um arquivo descartável.
    """
    return PROJECT_ROOT / "config" / "invites.yaml"


@lru_cache(maxsize=8)
def _load_settings_cached(path: str, mtime_ns: int) -> Settings:
    """Cache de settings keyed por (caminho, mtime do arquivo)."""
    return load_settings(Path(path))


def get_settings() -> Settings:
    """Carrega o ``settings.yaml`` (ver ``get_config_path()``).

    O cache é keyed por (caminho, mtime): quando o arquivo muda no disco —
    ex. usuário criado por ``scripts/create_user.py`` ou pelo setup de
    primeiro acesso com a API no ar — a requisição seguinte recarrega as
    configurações automaticamente, sem reiniciar o processo.
    """
    config_path = get_config_path()
    try:
        mtime_ns = config_path.stat().st_mtime_ns
    except OSError:
        mtime_ns = -1
    return _load_settings_cached(str(config_path), mtime_ns)


def reload_settings() -> None:
    """Descarta o cache de settings depois de gravar usuário.

    Com banco o ``settings.yaml`` não muda, então o cache por mtime não perceberia
    o usuário novo ou a senha trocada.
    """
    _load_settings_cached.cache_clear()


@lru_cache(maxsize=1)
def get_logger() -> logging.Logger:
    """Configura e retorna o logger padrão do ranking_msc."""
    settings = get_settings()
    return setup_logging(log_dir=PROJECT_ROOT / settings.paths.logs_dir)


def absolute_snapshots_dir() -> Path:
    """Retorna o diretório de snapshots resolvido absolutamente."""
    settings = get_settings()
    return (PROJECT_ROOT / settings.paths.snapshots_dir).resolve()


def get_store() -> SnapshotStore:
    """Armazenamento de snapshots da API: Postgres com DATABASE_URL, senão Parquet em disco."""
    return make_store(get_settings(), absolute_snapshots_dir())


def absolute_reports_dir() -> Path:
    """Retorna o diretório de relatórios Excel resolvido absolutamente."""
    settings = get_settings()
    return (PROJECT_ROOT / settings.paths.reports_dir).resolve()


def absolute_uso_dir() -> Path:
    """Retorna o diretório de tempo de uso resolvido absolutamente."""
    settings = get_settings()
    return (PROJECT_ROOT / settings.paths.uso_dir).resolve()


def get_current_user(token: str = Depends(_oauth2_scheme)) -> str:  # noqa: B008
    """Decodifica o JWT e retorna o username autenticado.

    Valida o subject do token contra a lista de usuários configurados em
    settings.security.users — tokens assinados com a chave correta mas cujo
    sub não corresponde a nenhum usuário ativo são rejeitados com 401.

    Raises:
        HTTPException 401: se o token for inválido, expirado ou o subject
            não existir na lista de usuários configurados.
    """
    from app.api.auth import decode_token, find_user

    settings = get_settings()
    try:
        username = decode_token(token, settings.security)
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=str(exc),
            headers={"WWW-Authenticate": "Bearer"},
        ) from exc

    if find_user(settings.security, username) is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Usuário do token não encontrado na configuração.",
            headers={"WWW-Authenticate": "Bearer"},
        )

    return username
