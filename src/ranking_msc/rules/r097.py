"""
Regra R097 — Ajuste de perdas maior que os demais créditos (Ranking Siconfi D2_00060).

Dimensão: Fechamento
Severidade padrão: ERRO

Lógica:
    Na MSC de encerramento (mês 13), saldo final: Demais créditos e valores a curto (1.1.3)
    e longo prazo (1.2.1.2) × (-) ajustes/perdas estimadas.
    A redutora não pode passar do ativo (ativo líquido negativo).

Referência:
    Ranking Siconfi — verificação D2_00060 (ref/ranking_descricao_verificacoes.csv); F7-18.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

import pandas as pd

from ranking_msc.rules.base import Rule, register_rule
from ranking_msc.rules.redutoras import redutora_maior_que_ativo, redutora_por_titulo

if TYPE_CHECKING:
    from ranking_msc.engine.executor import EngineContext


@register_rule
class R097(Rule):
    """Ajuste de perdas maior que os demais créditos no encerramento."""

    rule_id = "R097"
    rule_name = "Ajuste de perdas maior que os demais créditos"
    dimensao = "Fechamento"

    def execute(self, df: pd.DataFrame, context: EngineContext) -> pd.DataFrame:
        """Acusa quando a redutora passa do ativo no encerramento."""
        return self.build_issues(redutora_maior_que_ativo(
            df, context,
            prefixos_ativo=("113", "1212"),
            eh_redutora=redutora_por_titulo("AJUSTE DE PERDAS", "PERDAS ESTIMADAS"),
            ativo="os demais créditos e valores",
            redutora="O ajuste para perdas de demais créditos",
        ))
