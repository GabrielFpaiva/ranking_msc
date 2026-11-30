"""
Regra R099 — Depreciação acumulada maior que os bens imóveis (Ranking Siconfi D2_00068).

Dimensão: Fechamento
Severidade padrão: ERRO

Lógica:
    Na MSC de encerramento (mês 13), saldo final: Bens imóveis (1.2.3.2) × (-) depreciação
    acumulada de bens imóveis (1.2.3.8.x.02, inclusive concessão .08).
    A redutora não pode passar do ativo (ativo líquido negativo).

Referência:
    Ranking Siconfi — verificação D2_00068 (ref/ranking_descricao_verificacoes.csv); F7-18.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

import pandas as pd

from ranking_msc.rules.base import Rule, register_rule
from ranking_msc.rules.redutoras import redutora_maior_que_ativo, redutora_por_detalhe

if TYPE_CHECKING:
    from ranking_msc.engine.executor import EngineContext


@register_rule
class R099(Rule):
    """Depreciação acumulada maior que os bens imóveis no encerramento."""

    rule_id = "R099"
    rule_name = "Depreciação acumulada maior que os bens imóveis"
    dimensao = "Fechamento"

    def execute(self, df: pd.DataFrame, context: EngineContext) -> pd.DataFrame:
        """Acusa quando a redutora passa do ativo no encerramento."""
        return self.build_issues(redutora_maior_que_ativo(
            df, context,
            prefixos_ativo=("1232",),
            eh_redutora=redutora_por_detalhe(frozenset({"02", "08"})),
            prefixos_redutora=("1238",),
            ativo="os bens imóveis",
            redutora="A depreciação acumulada de bens imóveis",
        ))
