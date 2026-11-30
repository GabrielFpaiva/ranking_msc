"""
Regra R109 — Folha sem apropriação de 13º e férias (Ranking Siconfi D2_00081).

Dimensão: Completude
Severidade padrão: ERRO

Lógica:
    Mês com folha (débito em 3.1.1.1.1.01.01 ou 3.1.1.2.1.01.01) exige crédito em 13º ou
    férias a pagar (2.1.1.1.1.01.02/03): apropriação por competência. Toda matriz mensal.

Referência:
    Ranking Siconfi — verificação D2_00081 (ref/ranking_descricao_verificacoes.csv); F7-18.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

import pandas as pd

from ranking_msc.rules.base import Rule, register_rule
from ranking_msc.rules.contrapartida import Medida, exige_contrapartida

if TYPE_CHECKING:
    from ranking_msc.engine.executor import EngineContext

_QUANDO = Medida(
    ("311110101", "311210101"), "mov_d",
    "folha de vencimentos (3.1.1.x.1.01.01)",
)
_EXIGE = Medida(
    ("211110102", "211110103"), "mov_c",
    "crédito em 13º salário/férias a pagar (2.1.1.1.1.01.02/03)",
)


@register_rule
class R109(Rule):
    """Folha sem apropriação de 13º e férias."""

    rule_id = "R109"
    rule_name = "Folha sem apropriação de 13º e férias"
    dimensao = "Completude"

    def execute(self, df: pd.DataFrame, context: EngineContext) -> pd.DataFrame:
        """Acusa o gatilho com valor e a contrapartida zerada."""
        return self.build_issues(
            exige_contrapartida(df, context, quando=_QUANDO, exige=_EXIGE, matriz="mensal")
        )
