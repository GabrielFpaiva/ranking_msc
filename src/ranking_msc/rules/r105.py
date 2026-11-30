"""
Regra R105 — Inativos no CO de saúde (ASPS) (Ranking Siconfi D3_00048).

Dimensão: CO
Severidade padrão: ERRO

Lógica:
    Acusa aposentadoria/pensão (ND grupo 1, elementos 01 e 03) com CO 1002.

Referência:
    Ranking Siconfi — verificação D3_00048 (ref/ranking_descricao_verificacoes.csv); F7-18.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

import pandas as pd

from ranking_msc.rules.base import Rule, register_rule
from ranking_msc.rules.co_despesa import inativos_no_co

if TYPE_CHECKING:
    from ranking_msc.engine.executor import EngineContext


@register_rule
class R105(Rule):
    """Inativos no CO de saúde (ASPS)."""

    rule_id = "R105"
    rule_name = "Inativos no CO de saúde (ASPS)"
    dimensao = "CO"

    def execute(self, df: pd.DataFrame, context: EngineContext) -> pd.DataFrame:
        """Acusa aposentadoria/pensão (ND grupo 1, elementos 01 e 03) com CO 1002."""
        return self.build_issues(inativos_no_co(df, context, co="1002", area="saúde (ASPS)"))
