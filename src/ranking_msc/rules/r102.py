"""
Regra R102 — Despesa sem CO de saúde (ASPS) (Ranking Siconfi D1_00041).

Dimensão: CO
Severidade padrão: ERRO

Lógica:
    Acusa quando nenhuma despesa executada (6.2.2) com valor traz o CO 1002 (ASPS).

Referência:
    Ranking Siconfi — verificação D1_00041 (ref/ranking_descricao_verificacoes.csv); F7-18.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

import pandas as pd

from ranking_msc.rules.base import Rule, register_rule
from ranking_msc.rules.co_despesa import falta_despesa_no_co

if TYPE_CHECKING:
    from ranking_msc.engine.executor import EngineContext


@register_rule
class R102(Rule):
    """Despesa sem CO de saúde (ASPS)."""

    rule_id = "R102"
    rule_name = "Despesa sem CO de saúde (ASPS)"
    dimensao = "CO"

    def execute(self, df: pd.DataFrame, context: EngineContext) -> pd.DataFrame:
        """Acusa quando nenhuma despesa executada (6.2.2) com valor traz o CO 1002 (ASPS)."""
        return self.build_issues(falta_despesa_no_co(df, context, co="1002", area="saúde (ASPS)"))
