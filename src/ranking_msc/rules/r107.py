"""
Regra R107 — Folha do RPPS sem contribuição patronal (Ranking Siconfi D2_00094).

Dimensão: Completude
Severidade padrão: ERRO

Lógica:
    Vencimentos do RPPS (3.1.1.1.1.01.01) com débito no mês exigem débito na contribuição
    patronal ao RPPS (3.1.2.1.2.01.00). Toda matriz mensal (não a 13).

Referência:
    Ranking Siconfi — verificação D2_00094 (ref/ranking_descricao_verificacoes.csv); F7-18.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

import pandas as pd

from ranking_msc.rules.base import Rule, register_rule
from ranking_msc.rules.contrapartida import Medida, exige_contrapartida

if TYPE_CHECKING:
    from ranking_msc.engine.executor import EngineContext

_QUANDO = Medida(
    ("311110101",), "mov_d",
    "vencimentos de servidores do RPPS (3.1.1.1.1.01.01)",
)
_EXIGE = Medida(
    ("312120100",), "mov_d",
    "contribuição patronal ao RPPS (3.1.2.1.2.01.00)",
)


@register_rule
class R107(Rule):
    """Folha do RPPS sem contribuição patronal."""

    rule_id = "R107"
    rule_name = "Folha do RPPS sem contribuição patronal"
    dimensao = "Completude"

    def execute(self, df: pd.DataFrame, context: EngineContext) -> pd.DataFrame:
        """Acusa o gatilho com valor e a contrapartida zerada."""
        return self.build_issues(
            exige_contrapartida(df, context, quando=_QUANDO, exige=_EXIGE, matriz="mensal")
        )
