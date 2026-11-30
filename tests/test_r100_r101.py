"""Testes das regras F7-18 de fonte condicionada na execução (R100 despesa, R101 receita)."""

from __future__ import annotations

import pandas as pd

from ranking_msc.config.settings import Settings
from ranking_msc.engine.executor import EngineContext
from ranking_msc.rules.r100 import R100
from ranking_msc.rules.r101 import R101

_CTX = EngineContext(competencia="2025-12", siconfi="2507507EX", settings=Settings(),
                     usuario="teste")


def _df(*linhas: tuple[str, str | None, float]) -> pd.DataFrame:
    """Matriz mínima: (conta, fr, movimento devedor)."""
    return pd.DataFrame(
        [{"conta_contabil": c, "fr": fr, "movimento_debito": v, "saldo_final_debito": v}
         for c, fr, v in linhas]
    )


def test_despesa_executada_com_fonte_9_gera_erro_por_conta() -> None:
    """Duas linhas 9xxx na mesma conta 622 → uma pendência ERRO listando as fontes."""
    df = _df(("622130100", "9500", 10.0), ("622130100", "9540", 5.0), ("622130100", "1500", 1.0))
    result = R100().execute(df, _CTX)
    assert len(result) == 1
    linha = result.iloc[0]
    assert (linha["regra_id"], linha["severidade"], linha["conta_contabil"]) == (
        "R100", "ERRO", "622130100",
    )
    assert linha["valor_encontrado"] == "9500, 9540"


def test_fonte_definitiva_lancamento_zerado_e_loa_nao_geram_pendencia() -> None:
    """FR 1/2, linha 9 zerada e dotação da LOA (classe 5) com 9 → nada."""
    df = _df(("622130100", "1500", 10.0), ("622130100", "2500", 3.0),
             ("622130100", "9500", 0.0), ("522110101", "9500", 50.0), ("622130100", None, 2.0))
    assert R100().execute(df, _CTX).empty


def test_receita_realizada_com_fonte_9_so_conta_na_r101() -> None:
    """9xxx em 6.2.1 é da R101; a R100 (despesa) ignora."""
    df = _df(("621200000", "9700", 100.0))
    assert len(R101().execute(df, _CTX)) == 1
    assert R100().execute(df, _CTX).empty


def test_matriz_sem_coluna_fr_nao_quebra() -> None:
    """Sem a coluna fr → sem pendência."""
    df = pd.DataFrame({"conta_contabil": ["622130100"], "movimento_debito": [1.0]})
    assert R100().execute(df, _CTX).empty and R101().execute(df, _CTX).empty
