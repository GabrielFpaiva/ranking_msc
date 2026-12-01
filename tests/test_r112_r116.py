"""Testes das regras F7-18 de reconhecimento mensal (R112–R115) e fonte da União (R116)."""

from __future__ import annotations

import pandas as pd
import pytest

from ranking_msc.config.settings import Settings
from ranking_msc.engine.executor import EngineContext
from ranking_msc.rules.r112 import R112
from ranking_msc.rules.r113 import R113
from ranking_msc.rules.r114 import R114
from ranking_msc.rules.r115 import R115
from ranking_msc.rules.r116 import R116


def _ctx(competencia: str = "2025-11") -> EngineContext:
    """Contexto na competência dada (13 = encerramento)."""
    return EngineContext(competencia=competencia, siconfi="2507507EX", settings=Settings(),
                         usuario="teste")


def _df(*linhas: tuple[str, float, float]) -> pd.DataFrame:
    """Matriz mínima: (conta, movimento devedor, movimento credor)."""
    return pd.DataFrame(linhas, columns=["conta_contabil", "movimento_debito", "movimento_credito"])


@pytest.mark.parametrize(
    ("regra", "conta", "debito", "credito", "conta_pendencia"),
    [
        (R112(), "331110100", 10.0, 0.0, "331000000"),
        (R113(), "332110100", 10.0, 0.0, "332000000"),
        (R114(), "452110100", 0.0, 10.0, "452000000"),
        (R115(), "115610100", 0.0, 10.0, "115610000"),
    ],
)
def test_movimento_exigido_presente_ok_ausente_acusa(
    regra: R112, conta: str, debito: float, credito: float, conta_pendencia: str
) -> None:
    """Com o movimento → nada; com o lado errado ou sem a conta → ERRO na conta do grupo."""
    assert regra.execute(_df((conta, debito, credito)), _ctx()).empty
    sem = regra.execute(_df((conta, credito, debito)), _ctx())
    assert len(sem) == 1
    assert (sem.iloc[0]["severidade"], sem.iloc[0]["conta_contabil"]) == ("ERRO", conta_pendencia)


def test_reconhecimento_mensal_nao_roda_no_encerramento() -> None:
    """Na 13 não há verificação mensal."""
    df = _df(("111110100", 1.0, 0.0))
    for regra in (R112(), R113(), R114(), R115()):
        assert regra.execute(df, _ctx("2025-13")).empty


def test_fonte_da_uniao_com_valor_acusa_por_conta() -> None:
    """FR 1001 e 2499 (base < 500) com valor → uma pendência; 1500 e linha zerada não."""
    df = pd.DataFrame({
        "conta_contabil": ["821110100", "821110100", "821110100", "622130100"],
        "fr": ["1001", "2499", "1500", "1100"],
        "movimento_debito": [5.0, 1.0, 9.0, 0.0],
    })
    result = R116().execute(df, _ctx())
    assert len(result) == 1
    assert result.iloc[0]["conta_contabil"] == "821110100"
    assert result.iloc[0]["valor_encontrado"] == "1001, 2499"
