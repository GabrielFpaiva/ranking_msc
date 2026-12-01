"""
Regra R112 — VPD de material de consumo ausente no mês (Ranking Siconfi D2_00086).

Dimensão: Completude
Severidade padrão: ERRO

Lógica:
    Toda MSC mensal (não a 13) precisa de movimento devedor em 3.3.1 (uso de material de consumo).

Referência:
    Ranking Siconfi — verificação D2_00086 (ref/ranking_descricao_verificacoes.csv); F7-18.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

import pandas as pd

from ranking_msc.rules.base import Rule, register_rule
from ranking_msc.rules.contrapartida import Medida, exige_movimento

if TYPE_CHECKING:
    from ranking_msc.engine.executor import EngineContext

_EXIGE = Medida(("331",), "mov_d", "VPD de uso de material de consumo (3.3.1)")


@register_rule
class R112(Rule):
    """VPD de material de consumo ausente no mês."""

    rule_id = "R112"
    rule_name = "VPD de material de consumo ausente no mês"
    dimensao = "Completude"

    def execute(self, df: pd.DataFrame, context: EngineContext) -> pd.DataFrame:
        """Acusa a matriz mensal sem o movimento exigido."""
        return self.build_issues(exige_movimento(df, context, exige=_EXIGE))
