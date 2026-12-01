"""
Regra R116 — Fonte de recurso da União em ente subnacional (Ranking Siconfi D1_00037).

Dimensão: FR
Severidade padrão: ERRO

Lógica:
    FR com base (3 dígitos após o indicador de exercício) de 000 a 499 é fonte da União.
    Estados e municípios usam a partir de 500. Uma pendência por conta com valor.

Referência:
    Ranking Siconfi — verificação D1_00037 (ref/ranking_descricao_verificacoes.csv); F7-18.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

import pandas as pd

from ranking_msc.rules.base import Rule, register_rule
from ranking_msc.rules.fonte_condicionada import fonte_da_uniao

if TYPE_CHECKING:
    from ranking_msc.engine.executor import EngineContext


@register_rule
class R116(Rule):
    """Fonte de recurso da União em ente subnacional."""

    rule_id = "R116"
    rule_name = "Fonte de recurso da União"
    dimensao = "FR"

    def execute(self, df: pd.DataFrame, context: EngineContext) -> pd.DataFrame:
        """Acusa cada conta com valor em FR de base 000–499."""
        return self.build_issues(fonte_da_uniao(df, context))
