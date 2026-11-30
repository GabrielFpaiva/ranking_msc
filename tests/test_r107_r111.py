"""Testes das regras F7-18 de contrapartida obrigatória (R107–R111)."""

from __future__ import annotations

import pandas as pd

from ranking_msc.config.settings import Settings
from ranking_msc.engine.executor import EngineContext
from ranking_msc.rules.r107 import R107
from ranking_msc.rules.r108 import R108
from ranking_msc.rules.r109 import R109
from ranking_msc.rules.r110 import R110
from ranking_msc.rules.r111 import R111


def _ctx(competencia: str = "2025-12") -> EngineContext:
    """Contexto na competência dada (13 = encerramento)."""
    return EngineContext(competencia=competencia, siconfi="2507507EX", settings=Settings(),
                         usuario="teste")


def _df(*linhas: dict[str, object]) -> pd.DataFrame:
    """Matriz mínima com as colunas de valor zeradas por padrão."""
    base = {"saldo_inicial_debito": 0.0, "saldo_inicial_credito": 0.0, "movimento_debito": 0.0,
            "movimento_credito": 0.0, "saldo_final_debito": 0.0, "saldo_final_credito": 0.0}
    return pd.DataFrame([base | linha for linha in linhas])


def test_folha_rpps_sem_patronal_gera_erro_na_conta_da_contrapartida() -> None:
    """Vencimento RPPS com débito e patronal zerada → ERRO em 312120100."""
    df = _df({"conta_contabil": "311110101", "movimento_debito": 100.0})
    result = R107().execute(df, _ctx())
    assert len(result) == 1
    assert (result.iloc[0]["severidade"], result.iloc[0]["conta_contabil"]) == (
        "ERRO", "312120100",
    )


def test_folha_rpps_com_patronal_ou_sem_folha_nao_acusa() -> None:
    """Com patronal → nada; sem folha (gatilho zerado) → nada."""
    com = _df({"conta_contabil": "311110101", "movimento_debito": 100.0},
              {"conta_contabil": "312120100", "movimento_debito": 20.0})
    assert R107().execute(com, _ctx()).empty
    assert R107().execute(_df({"conta_contabil": "312120100"}), _ctx()).empty


def test_regras_mensais_nao_rodam_no_encerramento() -> None:
    """Na 13 o movimento é de encerramento: R107/R108/R109 não verificam."""
    df = _df({"conta_contabil": "311110101", "movimento_debito": 100.0},
             {"conta_contabil": "311210101", "movimento_debito": 100.0})
    for regra in (R107(), R108(), R109()):
        assert regra.execute(df, _ctx("2025-13")).empty


def test_rgps_aceita_qualquer_das_duas_contas_patronais() -> None:
    """Patronal só em 3.1.2.2.3.01.00 basta para o RGPS."""
    df = _df({"conta_contabil": "311210101", "movimento_debito": 50.0},
             {"conta_contabil": "312230100", "movimento_debito": 5.0})
    assert R108().execute(df, _ctx()).empty
    assert len(R108().execute(df.iloc[:1], _ctx())) == 1


def test_folha_sem_credito_em_ferias_ou_13o_acusa() -> None:
    """Débito em 13º (baixa) não conta: precisa de crédito (apropriação)."""
    df = _df({"conta_contabil": "311110101", "movimento_debito": 100.0},
             {"conta_contabil": "211110102", "movimento_debito": 30.0})
    assert len(R109().execute(df, _ctx())) == 1
    df.loc[1, "movimento_credito"] = 8.0
    assert R109().execute(df, _ctx()).empty


def test_juros_de_parcelamento_exigem_credito_no_encerramento() -> None:
    """SI em 4.4.2.5.2.02 sem crédito parcelado → ERRO só na 13."""
    df = _df({"conta_contabil": "442520201", "saldo_inicial_credito": 10.0})
    assert len(R110().execute(df, _ctx("2025-13"))) == 1
    assert R110().execute(df, _ctx("2025-12")).empty
    com = pd.concat([df, _df({"conta_contabil": "113620201", "saldo_final_debito": 3.0})])
    assert R110().execute(com, _ctx("2025-13")).empty


def test_equivalencia_sem_participacao_permanente_acusa() -> None:
    """VPD de equivalência (3.9.2.1) sem saldo em 1.2.2.1 → ERRO no encerramento."""
    df = _df({"conta_contabil": "392110000", "saldo_inicial_debito": 7.0})
    assert len(R111().execute(df, _ctx("2025-13"))) == 1
    com = pd.concat([df, _df({"conta_contabil": "122110100", "saldo_final_debito": 70.0})])
    assert R111().execute(com, _ctx("2025-13")).empty
