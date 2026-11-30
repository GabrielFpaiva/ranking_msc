"""
Verificações comuns às regras de CO na execução da despesa (F7-18: R102–R106).

CO (código de acompanhamento orçamentário) na despesa executada (6.2.2):
``1001`` MDE (educação), ``1002`` ASPS (saúde), ``1070`` remuneração dos profissionais da
educação básica com Fundeb. O Ranking cobra que a despesa venha detalhada nesses CO e que
aposentadorias e pensões não entrem nos mínimos de saúde e educação.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

import pandas as pd

from ranking_msc.rules.base import linhas_com_valor

if TYPE_CHECKING:
    from ranking_msc.engine.executor import EngineContext

_DESPESA_EXECUTADA = "622"
#: ND de pessoal (grupo 1) nos elementos 01 (aposentadorias/reformas) e 03 (pensões).
_ELEMENTOS_INATIVOS: frozenset[str] = frozenset({"01", "03"})


def _despesa(df: pd.DataFrame) -> pd.DataFrame:
    """Linhas com valor da despesa executada, com ``co`` e ``nd`` como texto."""
    if df.empty or "co" not in df.columns:
        return pd.DataFrame(columns=["conta_contabil", "co", "nd"])
    contas = df["conta_contabil"].astype(str)
    sub = df[contas.str.startswith(_DESPESA_EXECUTADA) & linhas_com_valor(df)]
    return sub.assign(
        conta_contabil=sub["conta_contabil"].astype(str),
        co=sub["co"].fillna("").astype(str).str.strip(),
        nd=sub["nd"].fillna("").astype(str).str.strip() if "nd" in sub.columns else "",
    )


def falta_despesa_no_co(
    df: pd.DataFrame, context: EngineContext, *, co: str, area: str
) -> list[dict[str, object]]:
    """Uma pendência (global) quando nenhuma despesa executada traz o CO ``co``."""
    if (_despesa(df)["co"] == co).any() or df.empty:
        return []
    return [{
        "severidade": "ERRO",
        "conta_contabil": "",
        "descricao": (
            f"Nenhuma despesa executada (6.2.2) detalhada no CO {co} ({area}). "
            "O Ranking cobra a execução identificada nesse código de acompanhamento."
        ),
        "valor_esperado": f"despesa com CO {co}",
        "valor_encontrado": "nenhuma",
        "competencia": context.competencia,
    }]


def inativos_no_co(
    df: pd.DataFrame, context: EngineContext, *, co: str, area: str
) -> list[dict[str, object]]:
    """Uma pendência por conta com aposentadoria/pensão (ND 31xx01xx/31xx03xx) no CO ``co``."""
    d = _despesa(df)
    if d.empty:
        return []
    alvo = d[(d["co"] == co) & d["nd"].str.startswith("31") & d["nd"].str[4:6].isin(
        _ELEMENTOS_INATIVOS
    )]
    issues: list[dict[str, object]] = []
    for conta, grupo in alvo.groupby("conta_contabil", sort=True):
        nds = ", ".join(sorted(grupo["nd"].unique()))
        issues.append({
            "severidade": "ERRO",
            "conta_contabil": str(conta),
            "descricao": (
                f"Despesa com inativos/pensionistas (ND {nds}) no CO {co} ({area}) na conta "
                f"{conta}: não conta para o mínimo constitucional."
            ),
            "valor_esperado": f"inativos fora do CO {co}",
            "valor_encontrado": nds,
            "competencia": context.competencia,
        })
    return issues
