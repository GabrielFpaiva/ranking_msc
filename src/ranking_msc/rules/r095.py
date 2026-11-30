"""
Regra R095 — Amortização acumulada maior que o intangível (Ranking Siconfi D2_00055).

Dimensão: Fechamento
Severidade padrão: ERRO

Lógica:
    Na MSC de encerramento (mês 13), saldo final: Intangível (1.2.4, sem redutoras) × (-)
    amortização acumulada (1.2.4.8).
    A redutora não pode passar do ativo (ativo líquido negativo).

Referência:
    Ranking Siconfi — verificação D2_00055 (ref/ranking_descricao_verificacoes.csv); F7-18.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

import pandas as pd

from ranking_msc.rules.base import Rule, register_rule
from ranking_msc.rules.redutoras import redutora_maior_que_ativo

if TYPE_CHECKING:
    from ranking_msc.engine.executor import EngineContext


@register_rule
class R095(Rule):
    """Amortização acumulada maior que o intangível no encerramento."""

    rule_id = "R095"
    rule_name = "Amortização acumulada maior que o intangível"
    dimensao = "Fechamento"

    def execute(self, df: pd.DataFrame, context: EngineContext) -> pd.DataFrame:
        """Acusa quando a redutora passa do ativo no encerramento."""
        return self.build_issues(redutora_maior_que_ativo(
            df, context,
            prefixos_ativo=("124",),
            eh_redutora=lambda conta, _tit: conta.startswith("1248"),
            ativo="o intangível",
            redutora="A amortização acumulada",
        ))
