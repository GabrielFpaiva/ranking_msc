"""
Regra R121 — Pagamentos antecipados sem baixa no ano (Ranking Siconfi D2_00079).

Dimensão: Temporal
Severidade padrão: ERRO

Lógica:
    Na MSC de dezembro, o saldo final do grupo 1.1.9 (demais créditos e VPD pagas
    antecipadamente) precisa ser diferente do de janeiro do mesmo ano: igual indica que as
    despesas antecipadas (seguros, assinaturas) não foram apropriadas mês a mês. Saldo zero
    nos dois meses não é cobrado (não há antecipação). Sem a MSC de janeiro guardada, a regra
    é saltada.

Referência:
    Ranking Siconfi — verificação D2_00079 (ref/ranking_descricao_verificacoes.csv); F7-18.
"""

from __future__ import annotations

import logging
from typing import TYPE_CHECKING

import pandas as pd

from ranking_msc.exceptions import SnapshotNotFoundError
from ranking_msc.rules.base import TOLERANCIA_CENTAVO, Rule, register_rule

if TYPE_CHECKING:
    from ranking_msc.engine.executor import EngineContext

logger = logging.getLogger("ranking_msc")


def _saldo_119(df: pd.DataFrame) -> float:
    """Saldo final devedor − credor do grupo 1.1.9."""
    sub = df[df["conta_contabil"].astype(str).str.startswith("119")]
    debito = pd.to_numeric(sub["saldo_final_debito"], errors="coerce").fillna(0.0).sum()
    credito = pd.to_numeric(sub["saldo_final_credito"], errors="coerce").fillna(0.0).sum()
    return float(debito - credito)


@register_rule
class R121(Rule):
    """Saldo de 1.1.9 em dezembro igual ao de janeiro."""

    rule_id = "R121"
    rule_name = "Pagamentos antecipados sem baixa"
    dimensao = "Temporal"

    def execute(self, df: pd.DataFrame, context: EngineContext) -> pd.DataFrame:
        """Compara o saldo de 1.1.9 de dezembro com o de janeiro (só na MSC de dezembro)."""
        ano, mes = context.competencia.split("-")
        if mes != "12" or df.empty or "saldo_final_debito" not in df.columns:
            return self.build_issues([])
        try:
            janeiro = context.get_store().load_msc(context.ref(f"{ano}-01"))
        except SnapshotNotFoundError:
            logger.info("R121: MSC de janeiro/%s ausente — regra saltada.", ano)
            return self.build_issues([])
        dezembro, inicio = _saldo_119(df), _saldo_119(janeiro)
        if abs(dezembro) <= TOLERANCIA_CENTAVO or abs(dezembro - inicio) > TOLERANCIA_CENTAVO:
            return self.build_issues([])
        return self.build_issues([{
            "severidade": "ERRO",
            "conta_contabil": "119000000",
            "descricao": (
                f"Saldo de pagamentos antecipados (1.1.9) em dezembro igual ao de janeiro "
                f"({dezembro:,.2f}): as despesas antecipadas não foram baixadas no ano."
            ),
            "valor_esperado": f"diferente de {inicio:.2f}",
            "valor_encontrado": f"{dezembro:.2f}",
            "competencia": context.competencia,
        }])
