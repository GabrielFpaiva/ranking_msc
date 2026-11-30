"""
Regra R100 — Despesa executada com fonte condicionada (Ranking Siconfi D1_00039).

Dimensão: FR
Severidade padrão: ERRO

Lógica:
    Contas de execução da despesa orçamentária (6.2.2) com valor em fonte de recurso cujo 1º dígito
    é 9 (recursos condicionados). O código 9 é da LOA; na execução deve estar reclassificado.

Referência:
    Ranking Siconfi — verificação D1_00039 (ref/ranking_descricao_verificacoes.csv); F7-18.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

import pandas as pd

from ranking_msc.rules.base import Rule, register_rule
from ranking_msc.rules.fonte_condicionada import fonte_condicionada_na_execucao

if TYPE_CHECKING:
    from ranking_msc.engine.executor import EngineContext


@register_rule
class R100(Rule):
    """Despesa executada com fonte condicionada."""

    rule_id = "R100"
    rule_name = "Despesa executada com fonte condicionada"
    dimensao = "FR"

    def execute(self, df: pd.DataFrame, context: EngineContext) -> pd.DataFrame:
        """Acusa cada conta de execução com valor em fonte condicionada (9xxx)."""
        return self.build_issues(
            fonte_condicionada_na_execucao(df, context, prefixo="622", objeto="despesa")
        )
