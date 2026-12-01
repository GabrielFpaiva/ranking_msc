"""Testes das verificações definidas em 01/12 (F7-18): R120 a R124."""

from __future__ import annotations

from pathlib import Path

import pandas as pd

from ranking_msc.config.settings import Settings
from ranking_msc.engine.executor import EngineContext
from ranking_msc.io.store import MatrizRef, ParquetStore
from ranking_msc.rules.r120 import R120
from ranking_msc.rules.r121 import R121
from ranking_msc.rules.r122 import R122
from ranking_msc.rules.r123 import R123
from ranking_msc.rules.r124 import R124


def _ctx(competencia: str = "2025-11", tmp_path: Path | None = None) -> EngineContext:
    """Contexto; com ``tmp_path`` usa um ParquetStore ali (para ler janeiro)."""
    return EngineContext(competencia=competencia, siconfi="2507507EX", settings=Settings(),
                         usuario="teste", snapshots_dir=tmp_path)


def test_r120_acusa_po_obrigatorio_ausente() -> None:
    """Sem a Câmara (20231) → 1 ERRO; com Executivo e Câmara → nada (RPPS não é cobrado)."""
    df = pd.DataFrame({"conta_contabil": ["111110100"] * 2, "po": ["10131", "10132"]})
    result = R120().execute(df, _ctx())
    assert len(result) == 1 and "20231" in result.iloc[0]["descricao"]
    df.loc[1, "po"] = "20231"
    assert R120().execute(df, _ctx()).empty


def _antecipado(sf: float) -> pd.DataFrame:
    """Uma linha de 1.1.9.8 com saldo final devedor ``sf``."""
    return pd.DataFrame({"conta_contabil": ["119810100"], "saldo_final_debito": [sf],
                         "saldo_final_credito": [0.0]})


def test_r121_dezembro_igual_janeiro_acusa(tmp_path: Path) -> None:
    """119 igual em jan e dez → ERRO; diferente, zerado ou fora de dezembro → nada."""
    ParquetStore(tmp_path).save_msc(MatrizRef("2507507EX", "2025-01"), _antecipado(120.0),
                                    usuario="t")
    dez = _ctx("2025-12", tmp_path)
    assert len(R121().execute(_antecipado(120.0), dez)) == 1
    assert R121().execute(_antecipado(10.0), dez).empty
    assert R121().execute(_antecipado(120.0), _ctx("2025-11", tmp_path)).empty
    ParquetStore(tmp_path).save_msc(MatrizRef("2507507EX", "2025-01"), _antecipado(0.0),
                                    usuario="t")
    assert R121().execute(_antecipado(0.0), dez).empty


def test_r121_sem_janeiro_salta(tmp_path: Path) -> None:
    """Sem a MSC de janeiro guardada → nada."""
    assert R121().execute(_antecipado(120.0), _ctx("2025-12", tmp_path)).empty


def test_r122_passivo_financeiro_menor_que_rp_acusa() -> None:
    """Passivo F 50 < RP liquidados 80 (Executivo) → ERRO; Legislativo e FP=2 não contam."""
    df = pd.DataFrame({
        "conta_contabil": ["213110100", "213110100", "213110100", "631300000"],
        "po": ["10131", "20231", "10131", "10131"],
        "fp": ["1", "1", "2", ""],
        "saldo_final_debito": [0.0, 0.0, 0.0, 0.0],
        "saldo_final_credito": [50.0, 500.0, 500.0, 80.0],
    })
    result = R122().execute(df, _ctx("2025-12"))
    assert len(result) == 1 and result.iloc[0]["valor_encontrado"] == "50.00"
    assert R122().execute(df, _ctx("2025-11")).empty
    df.loc[0, "saldo_final_credito"] = 80.0
    assert R122().execute(df, _ctx("2025-12")).empty


def test_r123_r124_co_fora_da_funcao_ou_da_fonte() -> None:
    """CO 1002 na função 04 ou na FR 1600 → ERRO por conta; função 10/28 com FR 500/761 → ok."""
    df = pd.DataFrame({
        "conta_contabil": ["622130400", "622130400", "622130500", "622130700", "622130700"],
        "co": ["1002", "1002", "1002", "1001", "1001"],
        "fs": ["10301", "28846", "04122", "12361", "12361"],
        "fr": ["1500", "1761", "1500", "1500", "1600"],
        "saldo_final_debito": [1.0] * 5,
    })
    assert list(R123().execute(df, _ctx())["conta_contabil"]) == ["622130500"]
    result = R124().execute(df, _ctx())
    assert list(result["conta_contabil"]) == ["622130700"]
    assert "FR 1600" in result.iloc[0]["valor_encontrado"]
