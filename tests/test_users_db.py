"""Usuários na tabela ``usuarios`` quando há banco configurado (F7-07)."""

from __future__ import annotations

from pathlib import Path

import bcrypt
import pytest
import yaml

from ranking_msc.config.settings import load_settings
from ranking_msc.exceptions import ConfigError
from ranking_msc.services.users import (
    config_has_users,
    find_username,
    import_yaml_users,
    provision_user,
)

_EXAMPLE = Path(__file__).resolve().parents[1] / "config" / "settings.yaml.example"
_SECRET = "a" * 64


def _config(
    tmp_path: Path, *, secret: str = _SECRET, users: list[dict[str, str]] | None = None
) -> Path:
    """settings.yaml mínimo com o secret e, opcionalmente, usuários no YAML."""
    path = tmp_path / "settings.yaml"
    security: dict[str, object] = {"secret_key": secret}
    if users is not None:
        security["users"] = users
    path.write_text(yaml.safe_dump({"security": security}), encoding="utf-8")
    return path


def test_secret_key_do_ambiente_vence_o_yaml(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """MCRA_SECRET_KEY sobrepõe security.secret_key."""
    monkeypatch.delenv("DATABASE_URL", raising=False)
    monkeypatch.setenv("MCRA_SECRET_KEY", "b" * 64)
    hashed = bcrypt.hashpw(b"senha-123", bcrypt.gensalt()).decode()
    path = _config(tmp_path, users=[{"username": "ana@x.gov.br", "hashed_password": hashed}])
    assert load_settings(path).security.secret_key == "b" * 64


def test_banco_vazio_sem_usuarios_e_provisiona_na_tabela(
    pg_url: str, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Com banco: começa sem usuário, provisiona na tabela, YAML fica intacto e login enxerga."""
    monkeypatch.setenv("DATABASE_URL", pg_url)
    path = _config(tmp_path)
    antes = path.read_text(encoding="utf-8")
    assert config_has_users(path) is False

    provision_user(path, "Ana@X.gov.br", "senha-123", example_path=_EXAMPLE)

    assert config_has_users(path) is True
    assert find_username(path, " ana@x.gov.br ") == "Ana@X.gov.br"
    assert path.read_text(encoding="utf-8") == antes
    users = load_settings(path).security.users
    assert [u.username for u in users] == ["Ana@X.gov.br"]
    assert bcrypt.checkpw(b"senha-123", users[0].hashed_password.encode())


def test_provisionar_de_novo_troca_a_senha_sem_duplicar(
    pg_url: str, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Mesmo username → atualiza o hash (troca de senha)."""
    monkeypatch.setenv("DATABASE_URL", pg_url)
    path = _config(tmp_path)
    provision_user(path, "ana@x.gov.br", "senha-antiga", example_path=_EXAMPLE)
    provision_user(path, "ana@x.gov.br", "senha-nova-1", example_path=_EXAMPLE)
    users = load_settings(path).security.users
    assert len(users) == 1
    assert bcrypt.checkpw(b"senha-nova-1", users[0].hashed_password.encode())


def test_banco_com_secret_inseguro_recusa_provisionar(
    pg_url: str, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Sem secret válido não dá para gerar um que persista: ConfigError, nada gravado."""
    monkeypatch.setenv("DATABASE_URL", pg_url)
    monkeypatch.delenv("MCRA_SECRET_KEY", raising=False)
    path = _config(tmp_path, secret="change-me-in-production")
    with pytest.raises(ConfigError, match="MCRA_SECRET_KEY"):
        provision_user(path, "ana@x.gov.br", "senha-123", example_path=_EXAMPLE)
    assert config_has_users(path) is False


def test_importar_usuarios_do_yaml_e_idempotente(
    pg_url: str, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Copia os hashes do YAML uma vez; rodar de novo não insere nada."""
    hashed = bcrypt.hashpw(b"senha-123", bcrypt.gensalt()).decode()
    path = _config(tmp_path, users=[{"username": "ana@x.gov.br", "hashed_password": hashed}])
    assert import_yaml_users(path, pg_url) == 1
    assert import_yaml_users(path, pg_url) == 0
    monkeypatch.setenv("DATABASE_URL", pg_url)
    assert [u.hashed_password for u in load_settings(path).security.users] == [hashed]


def test_banco_fora_do_ar_vira_configerror(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Falha de conexão nas leituras de usuário → ConfigError (os chamadores já tratam)."""
    monkeypatch.setenv("DATABASE_URL", "postgresql://x:y@127.0.0.1:1/z")
    with pytest.raises(ConfigError, match="banco"):
        config_has_users(_config(tmp_path))
