"""Testes das verificações parciais completadas na F7-18 (R117, R118, R119 e R068 ampliada)."""

from __future__ import annotations

from pathlib import Path

import pandas as pd

from ranking_msc.config.settings import Settings
from ranking_msc.engine.executor import EngineContext
from ranking_msc.io.store import MatrizRef, ParquetStore
from ranking_msc.rules.r068 import R068
from ranking_msc.rules.r083 import R083
from ranking_msc.rules.r117 import R117
from ranking_msc.rules.r118 import R118
from ranking_msc.rules.r119 import R119


def _ctx(tmp_path: Path | None = None, competencia: str = "2025-11") -> EngineContext:
    """Contexto; com ``tmp_path`` usa um ParquetStore ali (para ler o mês anterior)."""
    return EngineContext(competencia=competencia, siconfi="2507507EX", settings=Settings(),
                         usuario="teste", snapshots_dir=tmp_path)


def _matriz(po: str, sf: float) -> pd.DataFrame:
    """Duas contas do PO dado com saldo final devedor ``sf``."""
    return pd.DataFrame({
        "conta_contabil": ["111110100", "211110100"], "po": [po, po],
        "saldo_final_debito": [sf, sf], "saldo_final_credito": [0.0, 0.0],
    })


def test_legislativo_identico_ao_mes_anterior_acusa_so_na_r117(tmp_path: Path) -> None:
    """Câmara (20231) copiada de outubro → ALERTA na R117; a R083 (Executivo) não vê."""
    ParquetStore(tmp_path).save_msc(
        MatrizRef("2507507EX", "2025-10"), _matriz("20231", 5.0), usuario="t"
    )
    atual = _matriz("20231", 5.0)
    result = R117().execute(atual, _ctx(tmp_path))
    assert len(result) == 1 and result.iloc[0]["severidade"] == "ALERTA"
    assert "Legislativo" in result.iloc[0]["descricao"]
    assert R083().execute(atual, _ctx(tmp_path)).empty
    assert R117().execute(_matriz("20231", 6.0), _ctx(tmp_path)).empty


def test_ddr_721_igual_821_ok_diferente_acusa() -> None:
    """7.2.1 devedor 100 e 8.2.1 credor 100 → nada; credor 90 → ERRO."""
    df = pd.DataFrame({
        "conta_contabil": ["721110100", "821110100"],
        "saldo_final_debito": [100.0, 0.0], "saldo_final_credito": [0.0, 100.0],
    })
    assert R118().execute(df, _ctx()).empty
    df.loc[1, "saldo_final_credito"] = 90.0
    result = R118().execute(df, _ctx())
    assert len(result) == 1 and result.iloc[0]["valor_encontrado"] == "90.00"


def test_restos_a_pagar_sem_ai_acusa_por_conta() -> None:
    """Linha de RP com valor e sem AI → ERRO; com AI, zerada ou fora da lista → nada."""
    df = pd.DataFrame({
        "conta_contabil": ["631100000", "631100000", "531100000", "622110000"],
        "ai": ["", "2024", "", ""],
        "saldo_final_credito": [10.0, 10.0, 0.0, 10.0],
    })
    result = R119().execute(df, _ctx())
    assert list(result["conta_contabil"]) == ["631100000"]


def test_r068_classe_so_com_linhas_zeradas_conta_como_ausente() -> None:
    """Classe 8 presente mas toda zerada → ALERTA da Classe 8."""
    df = pd.DataFrame({
        "conta_contabil": [f"{c}11110100" for c in "12345678"],
        "saldo_final_debito": [1.0] * 7 + [0.0], "saldo_final_credito": [0.0] * 8,
    })
    result = R068().execute(df, _ctx())
    assert list(result["conta_contabil"]) == ["Classe 8"]
