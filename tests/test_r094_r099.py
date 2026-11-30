"""Testes das regras F7-18 "redutora maior que o ativo" no encerramento (R094–R099)."""

from __future__ import annotations

import pandas as pd
import pytest

from ranking_msc.config.settings import Settings
from ranking_msc.engine.executor import EngineContext
from ranking_msc.rules.r094 import R094
from ranking_msc.rules.r095 import R095
from ranking_msc.rules.r096 import R096
from ranking_msc.rules.r097 import R097
from ranking_msc.rules.r098 import R098
from ranking_msc.rules.r099 import R099


def _ctx(competencia: str = "2025-13") -> EngineContext:
    """Contexto na competência dada (13 = encerramento)."""
    return EngineContext(competencia=competencia, siconfi="2507507EX", settings=Settings(),
                         usuario="teste")


def _df(*linhas: tuple[str, float, float]) -> pd.DataFrame:
    """Matriz mínima: (conta, saldo final devedor, saldo final credor)."""
    return pd.DataFrame(
        linhas, columns=["conta_contabil", "saldo_final_debito", "saldo_final_credito"]
    )


def test_depreciacao_maior_que_bens_moveis_gera_erro_na_conta_do_grupo() -> None:
    """Bens móveis 100, depreciação de móveis 150 → ERRO em 123100000."""
    df = _df(("123110101", 100.0, 0.0), ("123810101", 0.0, 150.0))
    result = R098().execute(df, _ctx())
    assert len(result) == 1
    linha = result.iloc[0]
    assert (linha["regra_id"], linha["severidade"], linha["conta_contabil"]) == (
        "R098", "ERRO", "123100000",
    )
    assert linha["valor_encontrado"] == "150.00"


def test_fora_do_encerramento_nao_verifica() -> None:
    """Mesmo dado em dezembro (mês 12) → nada."""
    df = _df(("123110101", 100.0, 0.0), ("123810101", 0.0, 150.0))
    assert R098().execute(df, _ctx("2025-12")).empty


def test_depreciacao_de_imoveis_nao_conta_para_moveis() -> None:
    """Depreciação de imóveis (1.2.3.8.1.02) grande só pesa na R099."""
    df = _df(("123110101", 100.0, 0.0), ("123210100", 50.0, 0.0), ("123810200", 0.0, 80.0))
    assert R098().execute(df, _ctx()).empty
    assert len(R099().execute(df, _ctx())) == 1


def test_ajuste_de_outro_grupo_nao_entra_na_conta() -> None:
    """Perdas estimadas de créditos (1.1.2.9) não reduzem os demais créditos (1.1.3)."""
    df = _df(("113110100", 10.0, 0.0), ("112910101", 0.0, 500.0), ("112110101", 1000.0, 0.0))
    assert R097().execute(df, _ctx()).empty
    assert R096().execute(df, _ctx()).empty


@pytest.mark.parametrize(
    ("regra", "linhas"),
    [
        (R094(), (("115610100", 10.0, 0.0), ("115910000", 0.0, 11.0))),
        (R095(), (("124110100", 10.0, 0.0), ("124810100", 0.0, 11.0))),
        (R096(), (("121110100", 10.0, 0.0), ("121119901", 0.0, 11.0))),
        (R097(), (("113110100", 10.0, 0.0), ("113910000", 0.0, 11.0))),
    ],
)
def test_redutora_por_titulo_maior_que_o_ativo_gera_erro(
    regra: R094, linhas: tuple[tuple[str, float, float], ...]
) -> None:
    """Ajuste/amortização 11 contra ativo 10 → uma pendência ERRO."""
    result = regra.execute(_df(*linhas), _ctx())
    assert len(result) == 1 and result.iloc[0]["severidade"] == "ERRO"


def test_redutora_igual_ao_ativo_nao_e_pendencia() -> None:
    """Ativo totalmente amortizado (líquido zero) é válido."""
    df = _df(("124110100", 10.0, 0.0), ("124810100", 0.0, 10.0))
    assert R095().execute(df, _ctx()).empty
