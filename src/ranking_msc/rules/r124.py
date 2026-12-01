"""
Regra R124 — CO 1001 fora da função educação ou das FR de impostos (Ranking D3_00055).

Dimensão: CO
Severidade padrão: ERRO

Lógica:
    Toda despesa executada (6.2.2) com CO 1001 (MDE) precisa estar na função 12 (educação) ou 28
    (encargos especiais) e numa FR de impostos (código-base 500, 502 ou 761 — FCEP, aceita
    desde o Ranking 2026). Uma pendência por conta fora disso.

Referência:
    Ranking Siconfi — verificação D3_00055 (ref/ranking_descricao_verificacoes.csv); F7-18.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

import pandas as pd

from ranking_msc.rules.base import Rule, register_rule
from ranking_msc.rules.co_despesa import co_fora_de_funcao_ou_fonte

if TYPE_CHECKING:
    from ranking_msc.engine.executor import EngineContext


@register_rule
class R124(Rule):
    """CO 1001 (MDE) fora da função educação/encargos ou das FR de impostos."""

    rule_id = "R124"
    rule_name = "CO 1001 fora da função ou FR de impostos"
    dimensao = "CO"

    def execute(self, df: pd.DataFrame, context: EngineContext) -> pd.DataFrame:
        """Acusa contas com despesa no CO 1001 fora da função 12/28 ou das FR 500/502/761."""
        return self.build_issues(
            co_fora_de_funcao_ou_fonte(df, context, co="1001", funcao="12", area="MDE")
        )
