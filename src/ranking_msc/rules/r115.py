"""
Regra R115 — Almoxarifado sem baixa por consumo no mês (Ranking Siconfi D2_00093).

Dimensão: Completude
Severidade padrão: ERRO

Lógica:
    Toda MSC mensal (não a 13) precisa de movimento credor no almoxarifado 1.1.5.6.1
    (consumo reconhecido).

Referência:
    Ranking Siconfi — verificação D2_00093 (ref/ranking_descricao_verificacoes.csv); F7-18.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

import pandas as pd

from ranking_msc.rules.base import Rule, register_rule
from ranking_msc.rules.contrapartida import Medida, exige_movimento

if TYPE_CHECKING:
    from ranking_msc.engine.executor import EngineContext

_EXIGE = Medida(("11561",), "mov_c", "baixa (crédito) no almoxarifado (1.1.5.6.1)")


@register_rule
class R115(Rule):
    """Almoxarifado sem baixa por consumo no mês."""

    rule_id = "R115"
    rule_name = "Almoxarifado sem baixa por consumo no mês"
    dimensao = "Completude"

    def execute(self, df: pd.DataFrame, context: EngineContext) -> pd.DataFrame:
        """Acusa a matriz mensal sem o movimento exigido."""
        return self.build_issues(exige_movimento(df, context, exige=_EXIGE))
