"""
Regra R106 — Inativos no CO de educação (MDE) (Ranking Siconfi D3_00049).

Dimensão: CO
Severidade padrão: ERRO

Lógica:
    Acusa aposentadoria/pensão (ND grupo 1, elementos 01 e 03) com CO 1001.

Referência:
    Ranking Siconfi — verificação D3_00049 (ref/ranking_descricao_verificacoes.csv); F7-18.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

import pandas as pd

from ranking_msc.rules.base import Rule, register_rule
from ranking_msc.rules.co_despesa import inativos_no_co

if TYPE_CHECKING:
    from ranking_msc.engine.executor import EngineContext


@register_rule
class R106(Rule):
    """Inativos no CO de educação (MDE)."""

    rule_id = "R106"
    rule_name = "Inativos no CO de educação (MDE)"
    dimensao = "CO"

    def execute(self, df: pd.DataFrame, context: EngineContext) -> pd.DataFrame:
        """Acusa aposentadoria/pensão (ND grupo 1, elementos 01 e 03) com CO 1001."""
        return self.build_issues(inativos_no_co(df, context, co="1001", area="educação (MDE)"))
