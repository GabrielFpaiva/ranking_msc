"""
Regra R111 — Equivalência patrimonial sem participação permanente (Ranking Siconfi D2_00054).

Dimensão: Completude
Severidade padrão: ERRO

Lógica:
    Na MSC de encerramento, VPD/VPA de equivalência patrimonial (saldo inicial em 3.9.2.1 ou
    4.9.2.1) exige saldo final em participações permanentes (1.2.2.1).

Referência:
    Ranking Siconfi — verificação D2_00054 (ref/ranking_descricao_verificacoes.csv); F7-18.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

import pandas as pd

from ranking_msc.rules.base import Rule, register_rule
from ranking_msc.rules.contrapartida import Medida, exige_contrapartida

if TYPE_CHECKING:
    from ranking_msc.engine.executor import EngineContext

_QUANDO = Medida(
    ("3921", "4921"), "si",
    "resultado de equivalência patrimonial (3.9.2.1 / 4.9.2.1)",
)
_EXIGE = Medida(
    ("1221",), "sf",
    "participação permanente (1.2.2.1)",
)


@register_rule
class R111(Rule):
    """Equivalência patrimonial sem participação permanente."""

    rule_id = "R111"
    rule_name = "Equivalência patrimonial sem participação permanente"
    dimensao = "Completude"

    def execute(self, df: pd.DataFrame, context: EngineContext) -> pd.DataFrame:
        """Acusa o gatilho com valor e a contrapartida zerada."""
        return self.build_issues(
            exige_contrapartida(df, context, quando=_QUANDO, exige=_EXIGE, matriz="encerramento")
        )
