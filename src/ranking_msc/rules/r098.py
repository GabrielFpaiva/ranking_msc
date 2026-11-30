"""
Regra R098 — Depreciação acumulada maior que os bens móveis (Ranking Siconfi D2_00067).

Dimensão: Fechamento
Severidade padrão: ERRO

Lógica:
    Na MSC de encerramento (mês 13), saldo final: Bens móveis (1.2.3.1) × (-) depreciação
    acumulada de bens móveis (1.2.3.8.x.01, inclusive concessão .07).
    A redutora não pode passar do ativo (ativo líquido negativo).

Referência:
    Ranking Siconfi — verificação D2_00067 (ref/ranking_descricao_verificacoes.csv); F7-18.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

import pandas as pd

from ranking_msc.rules.base import Rule, register_rule
from ranking_msc.rules.redutoras import redutora_maior_que_ativo, redutora_por_detalhe

if TYPE_CHECKING:
    from ranking_msc.engine.executor import EngineContext


@register_rule
class R098(Rule):
    """Depreciação acumulada maior que os bens móveis no encerramento."""

    rule_id = "R098"
    rule_name = "Depreciação acumulada maior que os bens móveis"
    dimensao = "Fechamento"

    def execute(self, df: pd.DataFrame, context: EngineContext) -> pd.DataFrame:
        """Acusa quando a redutora passa do ativo no encerramento."""
        return self.build_issues(redutora_maior_que_ativo(
            df, context,
            prefixos_ativo=("1231",),
            eh_redutora=redutora_por_detalhe(frozenset({"01", "07"})),
            prefixos_redutora=("1238",),
            ativo="os bens móveis",
            redutora="A depreciação acumulada de bens móveis",
        ))
