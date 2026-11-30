"""
Regra R096 — Ajuste de perdas maior que os créditos (Ranking Siconfi D2_00059).

Dimensão: Fechamento
Severidade padrão: ERRO

Lógica:
    Na MSC de encerramento (mês 13), saldo final: Créditos a curto (1.1.2) e longo prazo
    (1.2.1.1) × (-) ajustes/perdas estimadas.
    A redutora não pode passar do ativo (ativo líquido negativo).

Referência:
    Ranking Siconfi — verificação D2_00059 (ref/ranking_descricao_verificacoes.csv); F7-18.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

import pandas as pd

from ranking_msc.rules.base import Rule, register_rule
from ranking_msc.rules.redutoras import redutora_maior_que_ativo, redutora_por_titulo

if TYPE_CHECKING:
    from ranking_msc.engine.executor import EngineContext


@register_rule
class R096(Rule):
    """Ajuste de perdas maior que os créditos no encerramento."""

    rule_id = "R096"
    rule_name = "Ajuste de perdas maior que os créditos"
    dimensao = "Fechamento"

    def execute(self, df: pd.DataFrame, context: EngineContext) -> pd.DataFrame:
        """Acusa quando a redutora passa do ativo no encerramento."""
        return self.build_issues(redutora_maior_que_ativo(
            df, context,
            prefixos_ativo=("112", "1211"),
            eh_redutora=redutora_por_titulo("AJUSTE DE PERDAS", "PERDAS ESTIMADAS"),
            ativo="os créditos a curto e longo prazo",
            redutora="O ajuste para perdas de créditos",
        ))
