"""
tests/conftest.py
~~~~~~~~~~~~~~~~~

Fixtures compartilhadas entre todos os módulos de teste.
"""

from __future__ import annotations

import io
import os
import uuid
from collections.abc import Callable, Generator
from pathlib import Path
from urllib.parse import quote

import pytest

from ranking_msc.config.settings import Settings
from ranking_msc.engine.executor import EngineContext

_PROJECT_ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture(scope="session", autouse=True)
def _hermetic_settings(tmp_path_factory: pytest.TempPathFactory) -> Generator[None, None, None]:
    """Config hermética: os testes nunca dependem do config/settings.yaml local.

    O settings.yaml real é gitignored — um clone limpo não o possui. Esta
    fixture gera uma cópia do settings.yaml.example (versionado) em diretório
    temporário e aponta RANKING_MSC_CONFIG para ela, de modo que load_settings()
    e app.api.deps.get_settings() usem sempre a mesma config em qualquer máquina.

    ``paths.data_dir``, ``snapshots_dir``, ``reports_dir``, ``logs_dir`` e
    ``uso_dir`` também são redirecionados para um tmp de sessão: são campos
    *independentes* em ``PathsSettings`` (não derivados de ``data_dir``), e
    qualquer rota/CLI que escreva sob eles gravaria no `data/` real do
    repositório, com testes dependendo de ordem de execução. ``ref_dir`` fica
    de fora de propósito — aponta para tabelas de referência versionadas
    (PCASP, domínios) que os testes só leem, nunca escrevem.
    """
    example = _PROJECT_ROOT / "config" / "settings.yaml.example"
    config_path = tmp_path_factory.mktemp("config") / "settings.yaml"
    data_dir = tmp_path_factory.mktemp("data")
    conteudo = example.read_text(encoding="utf-8")
    for antigo, novo in (
        ('data_dir: "./data"', f'data_dir: "{data_dir.as_posix()}"'),
        (
            'snapshots_dir: "./data/snapshots"',
            f'snapshots_dir: "{(data_dir / "snapshots").as_posix()}"',
        ),
        (
            'reports_dir: "./data/reports"',
            f'reports_dir: "{(data_dir / "reports").as_posix()}"',
        ),
        ('logs_dir: "./data/logs"', f'logs_dir: "{(data_dir / "logs").as_posix()}"'),
        ('uso_dir: "./data/uso"', f'uso_dir: "{(data_dir / "uso").as_posix()}"'),
    ):
        assert antigo in conteudo, f"settings.yaml.example mudou — não encontrei {antigo!r}"
        conteudo = conteudo.replace(antigo, novo)
    config_path.write_text(conteudo, encoding="utf-8")

    original = os.environ.get("RANKING_MSC_CONFIG")
    os.environ["RANKING_MSC_CONFIG"] = str(config_path)
    yield
    if original is None:
        os.environ.pop("RANKING_MSC_CONFIG", None)
    else:
        os.environ["RANKING_MSC_CONFIG"] = original


@pytest.fixture(scope="session", autouse=True)
def _bypass_auth_for_api_tests() -> Generator[None, None, None]:
    """Substitui get_current_user nas rotas FastAPI por retorno fixo "test-user".

    Permite que os testes de API existentes continuem funcionando sem token JWT.
    Testes específicos de autenticação (test_api_auth.py) removem esta
    substituição temporariamente via monkeypatch ou dependency_overrides local.
    """
    try:
        from app.api.deps import get_current_user
        from app.api.main import app as _api_app

        _api_app.dependency_overrides[get_current_user] = lambda: "test-user"
        yield
        _api_app.dependency_overrides.pop(get_current_user, None)
    except ImportError:
        yield  # fastapi não instalado — testes de API serão ignorados por falha de import


@pytest.fixture
def settings() -> Settings:
    """Settings padrão para testes."""
    return Settings()


@pytest.fixture
def engine_context(settings: Settings) -> EngineContext:
    """EngineContext padrão para testes de regra."""
    return EngineContext(
        competencia="2024-01",
        siconfi="250400",
        settings=settings,
        usuario="teste",
    )


def _build_msc_csv_bytes(
    siconfi: str = "2507507EX",
    competencia: str = "2025-11",
    rows: list[list[str]] | None = None,
    header: str = "CONTA;IC1;TIPO1;IC2;TIPO2;IC3;TIPO3;IC4;TIPO4;IC5;TIPO5;IC6;TIPO6"
                  ";Valor;Tipo_valor;Natureza_valor",
    line_terminator: str = "\r",
) -> bytes:
    """Gera bytes de um CSV MSC sintético para testes.

    Args:
        siconfi: código SICONFI na linha de metadata.
        competencia: competência na linha de metadata.
        rows: linhas de dados (cada uma é uma lista de strings com 16 campos).
        header: header CSV.
        line_terminator: terminador de linha (padrão \\r como no CSV real).

    Returns:
        Bytes do CSV com line terminator adequado.
    """
    if rows is None:
        # Dados mínimos: 1 conta com 4 linhas (beginning D, period D, period C, ending D)
        # IC sequence: PO, FP, DC → IC_MAP[3] (válido para R082)
        rows = [
            ["111110200", "10131", "PO", "1", "FP", "1500", "DC", "", "", "", "", "", "",
             "1000.00", "beginning_balance", "D"],
            ["111110200", "10131", "PO", "1", "FP", "1500", "DC", "", "", "", "", "", "",
             "500.00", "beginning_balance", "C"],
            ["111110200", "10131", "PO", "1", "FP", "1500", "DC", "", "", "", "", "", "",
             "200.50", "period_change", "D"],
            ["111110200", "10131", "PO", "1", "FP", "1500", "DC", "", "", "", "", "", "",
             "100.25", "period_change", "C"],
            ["111110200", "10131", "PO", "1", "FP", "1500", "DC", "", "", "", "", "", "",
             "1100.25", "ending_balance", "D"],
            ["111110200", "10131", "PO", "1", "FP", "1500", "DC", "", "", "", "", "", "",
             "600.25", "ending_balance", "C"],
        ]

    metadata = f"{siconfi};{competencia}"
    data_lines = [";".join(row) for row in rows]
    all_lines = [metadata, header] + data_lines
    text = line_terminator.join(all_lines)
    return text.encode("ascii")


@pytest.fixture
def msc_csv_bytes() -> bytes:
    """Bytes de um CSV MSC sintético válido."""
    return _build_msc_csv_bytes()


@pytest.fixture
def msc_csv_path(tmp_path: Path, msc_csv_bytes: bytes) -> Path:
    """Caminho para um arquivo CSV MSC sintético válido."""
    path = tmp_path / "MSC_2507507EX_2025-11.csv"
    path.write_bytes(msc_csv_bytes)
    return path


@pytest.fixture
def msc_csv_bytesio(msc_csv_bytes: bytes) -> io.BytesIO:
    """BytesIO com CSV MSC sintético válido."""
    return io.BytesIO(msc_csv_bytes)


@pytest.fixture
def build_msc_csv() -> Callable[..., bytes]:
    """Retorna a função _build_msc_csv_bytes para uso em testes."""
    return _build_msc_csv_bytes


@pytest.fixture
def pg_url() -> Generator[str, None, None]:
    """URL do Postgres de teste num schema novo, já migrado e apagado ao fim.

    Pula o teste sem ``MCRA_TEST_DATABASE_URL`` (no CI ela aponta para o serviço Postgres).
    """
    import psycopg

    from ranking_msc.io.db import apply_migrations

    base = os.environ.get("MCRA_TEST_DATABASE_URL", "")
    if not base:
        pytest.skip("MCRA_TEST_DATABASE_URL não definida")
    schema = f"teste_{uuid.uuid4().hex[:12]}"
    with psycopg.connect(base, autocommit=True) as admin:
        admin.execute(f"create schema {schema}")
    sep = "&" if "?" in base else "?"
    url = f"{base}{sep}options={quote(f'-c search_path={schema}')}"
    try:
        with psycopg.connect(url) as conn:
            apply_migrations(conn)
        yield url
    finally:
        with psycopg.connect(base, autocommit=True) as admin:
            admin.execute(f"drop schema {schema} cascade")
