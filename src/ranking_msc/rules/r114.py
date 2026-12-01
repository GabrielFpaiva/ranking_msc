"""
Regra R114 — VPA de transferências intergovernamentais ausente no mês (Ranking Siconfi D2_00088).

Dimensão: Completude
Severidade padrão: ERRO

Lógica:
    Toda MSC mensal (não a 13) precisa de movimento credor em 4.5.2 (transferências
    intergovernamentais recebidas).

Referência:
    Ranking Siconfi — verificação D2_00088 (ref/ranking_descricao_verificacoes.csv); F7-18.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

import pandas as pd

from ranking_msc.rules.base import Rule, register_rule
from ranking_msc.rules.contrapartida import Medida, exige_movimento

if TYPE_CHECKING:
    from ranking_msc.engine.executor import EngineContext

_EXIGE = Medida(("452",), "mov_c", "VPA de transferências intergovernamentais (4.5.2)")


@register_rule
class R114(Rule):
    """VPA de transferências intergovernamentais ausente no mês."""

    rule_id = "R114"
    rule_name = "VPA de transferências intergovernamentais ausente no mês"
    dimensao = "Completude"

    def execute(self, df: pd.DataFrame, context: EngineContext) -> pd.DataFrame:
        """Acusa a matriz mensal sem o movimento exigido."""
        return self.build_issues(exige_movimento(df, context, exige=_EXIGE))
