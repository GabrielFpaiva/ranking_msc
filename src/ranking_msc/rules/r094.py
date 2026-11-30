"""
Regra R094 — Ajuste de perdas de estoques maior que o estoque (Ranking Siconfi D2_00053).

Dimensão: Fechamento
Severidade padrão: ERRO

Lógica:
    Na MSC de encerramento (mês 13), saldo final: Estoques (1.1.5 e 1.2.1.4) × (-) ajuste de
    perdas de estoques.
    A redutora não pode passar do ativo (ativo líquido negativo).

Referência:
    Ranking Siconfi — verificação D2_00053 (ref/ranking_descricao_verificacoes.csv); F7-18.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

import pandas as pd

from ranking_msc.rules.base import Rule, register_rule
from ranking_msc.rules.redutoras import redutora_maior_que_ativo, redutora_por_titulo

if TYPE_CHECKING:
    from ranking_msc.engine.executor import EngineContext


@register_rule
class R094(Rule):
    """Ajuste de perdas de estoques maior que o estoque no encerramento."""

    rule_id = "R094"
    rule_name = "Ajuste de perdas de estoques maior que o estoque"
    dimensao = "Fechamento"

    def execute(self, df: pd.DataFrame, context: EngineContext) -> pd.DataFrame:
        """Acusa quando a redutora passa do ativo no encerramento."""
        return self.build_issues(redutora_maior_que_ativo(
            df, context,
            prefixos_ativo=("115", "1214"),
            eh_redutora=redutora_por_titulo("AJUSTE DE PERDAS"),
            ativo="os estoques",
            redutora="O ajuste para perdas de estoques",
        ))
