"""
Regra R110 — Juros de parcelamento previdenciário sem o crédito (Ranking Siconfi D2_00076).

Dimensão: Completude
Severidade padrão: ERRO

Lógica:
    Na MSC de encerramento, saldo inicial em 4.4.2.5.2.02 exige saldo final em 1.1.2.1.2.71,
    1.2.1.1.2.06 ou 1.1.3.6.2.02 (crédito previdenciário parcelado).

Referência:
    Ranking Siconfi — verificação D2_00076 (ref/ranking_descricao_verificacoes.csv); F7-18.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

import pandas as pd

from ranking_msc.rules.base import Rule, register_rule
from ranking_msc.rules.contrapartida import Medida, exige_contrapartida

if TYPE_CHECKING:
    from ranking_msc.engine.executor import EngineContext

_QUANDO = Medida(
    ("4425202",), "si",
    "VPA de juros de contribuições parceladas (4.4.2.5.2.02)",
)
_EXIGE = Medida(
    ("1121271", "1211206", "1136202"), "sf",
    "crédito previdenciário parcelado no ativo",
)


@register_rule
class R110(Rule):
    """Juros de parcelamento previdenciário sem o crédito."""

    rule_id = "R110"
    rule_name = "Juros de parcelamento previdenciário sem o crédito"
    dimensao = "Completude"

    def execute(self, df: pd.DataFrame, context: EngineContext) -> pd.DataFrame:
        """Acusa o gatilho com valor e a contrapartida zerada."""
        return self.build_issues(
            exige_contrapartida(df, context, quando=_QUANDO, exige=_EXIGE, matriz="encerramento")
        )
