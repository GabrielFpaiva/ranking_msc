"""
Regra R113 — VPD de serviços ausente no mês (Ranking Siconfi D2_00087).

Dimensão: Completude
Severidade padrão: ERRO

Lógica:
    Toda MSC mensal (não a 13) precisa de movimento devedor em 3.3.2 (serviços).

Referência:
    Ranking Siconfi — verificação D2_00087 (ref/ranking_descricao_verificacoes.csv); F7-18.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

import pandas as pd

from ranking_msc.rules.base import Rule, register_rule
from ranking_msc.rules.contrapartida import Medida, exige_movimento

if TYPE_CHECKING:
    from ranking_msc.engine.executor import EngineContext

_EXIGE = Medida(("332",), "mov_d", "VPD de serviços (3.3.2)")


@register_rule
class R113(Rule):
    """VPD de serviços ausente no mês."""

    rule_id = "R113"
    rule_name = "VPD de serviços ausente no mês"
    dimensao = "Completude"

    def execute(self, df: pd.DataFrame, context: EngineContext) -> pd.DataFrame:
        """Acusa a matriz mensal sem o movimento exigido."""
        return self.build_issues(exige_movimento(df, context, exige=_EXIGE))
