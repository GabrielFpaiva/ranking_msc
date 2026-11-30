"""Testes das regras F7-18 de CO na despesa executada (R102–R106)."""

from __future__ import annotations

import pandas as pd

from ranking_msc.config.settings import Settings
from ranking_msc.engine.executor import EngineContext
from ranking_msc.rules.r102 import R102
from ranking_msc.rules.r103 import R103
from ranking_msc.rules.r104 import R104
from ranking_msc.rules.r105 import R105
from ranking_msc.rules.r106 import R106

_CTX = EngineContext(competencia="2025-12", siconfi="2507507EX", settings=Settings(),
                     usuario="teste")


def _df(*linhas: tuple[str, str, str, float]) -> pd.DataFrame:
    """Matriz mínima: (conta, co, nd, movimento devedor)."""
    return pd.DataFrame(
        [{"conta_contabil": c, "co": co, "nd": nd, "movimento_debito": v}
         for c, co, nd, v in linhas]
    )


_COMPLETA = _df(
    ("622130100", "1002", "33903000", 10.0),
    ("622130100", "1001", "31901100", 10.0),
    ("622130100", "1070", "31901100", 10.0),
)


def test_despesa_com_os_tres_co_nao_gera_pendencia() -> None:
    """Saúde, educação e Fundeb presentes → R102/R103/R104 vazias."""
    for regra in (R102(), R103(), R104()):
        assert regra.execute(_COMPLETA, _CTX).empty


def test_falta_co_de_saude_gera_erro_global() -> None:
    """Sem CO 1002 com valor (só zerado ou fora da 6.2.2) → uma pendência sem conta."""
    df = _df(("622130100", "1001", "33903000", 10.0), ("622130100", "1002", "33903000", 0.0),
             ("522110101", "1002", "33903000", 99.0))
    result = R102().execute(df, _CTX)
    assert len(result) == 1
    assert (result.iloc[0]["severidade"], result.iloc[0]["conta_contabil"]) == ("ERRO", "")
    assert R103().execute(df, _CTX).empty


def test_matriz_sem_coluna_co_acusa_falta() -> None:
    """Sem CO nenhum na matriz → falta de detalhamento."""
    df = pd.DataFrame({"conta_contabil": ["622130100"], "movimento_debito": [1.0]})
    assert len(R104().execute(df, _CTX)) == 1


def test_aposentadoria_no_co_de_saude_gera_erro_por_conta() -> None:
    """ND 31900101 e 31910300 com CO 1002 → uma pendência na conta, listando as ND."""
    df = _df(("622130100", "1002", "31900101", 5.0), ("622130100", "1002", "31910300", 5.0),
             ("622130300", "1002", "31901100", 5.0))
    result = R105().execute(df, _CTX)
    assert len(result) == 1
    assert result.iloc[0]["conta_contabil"] == "622130100"
    assert result.iloc[0]["valor_encontrado"] == "31900101, 31910300"
    assert R106().execute(df, _CTX).empty


def test_inativos_fora_dos_co_ou_outro_grupo_nao_acusam() -> None:
    """Aposentadoria sem CO, e elemento 01 fora do grupo pessoal (33900100) → nada."""
    df = _df(("622130100", "", "31900101", 5.0), ("622130100", "1001", "33900100", 5.0))
    assert R105().execute(df, _CTX).empty and R106().execute(df, _CTX).empty
