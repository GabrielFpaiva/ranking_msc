"""
Regra R117 — Dados do Legislativo idênticos entre meses (Ranking Siconfi D1_00024).

Dimensão: Temporal
Severidade padrão: ALERTA

Lógica:
    Mesma verificação da R083, para o Poder Legislativo (PO iniciado por 2, ex.: 20231 da
    Câmara Municipal): se todas as contas+ICs do Legislativo têm saldo final idêntico ao
    do mês anterior, o arquivo foi copiado. Sem o mês anterior, a regra é saltada.

Referência:
    Ranking Siconfi — verificação D1_00024 (ref/ranking_descricao_verificacoes.csv); F7-18.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

import pandas as pd

from ranking_msc.rules.base import Rule, register_rule
from ranking_msc.rules.r083 import comparar_com_mes_anterior

if TYPE_CHECKING:
    from ranking_msc.engine.executor import EngineContext


@register_rule
class R117(Rule):
    """Detecta dados do Poder Legislativo idênticos ao mês anterior."""

    rule_id = "R117"
    rule_name = "Dados legislativo iguais entre meses"
    dimensao = "Temporal"

    def execute(self, df: pd.DataFrame, context: EngineContext) -> pd.DataFrame:
        """Compara os saldos finais do Legislativo (PO 2xxxx) com os do mês anterior."""
        return self.build_issues(comparar_com_mes_anterior(
            df, context, rule_id=self.rule_id,
            selecionar_po=lambda po: po.str.startswith("2"),
            poder="Legislativo (PO 2xxxx)",
        ))
