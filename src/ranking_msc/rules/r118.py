"""
Regra R118 — Integridade da DDR: 7.2.1 igual a 8.2.1 (Ranking Siconfi D2_00083).

Dimensão: Interconta
Severidade padrão: ERRO

Lógica:
    O saldo final devedor líquido das disponibilidades por destinação de recurso a
    controlar (7.2.1) deve ser igual ao saldo final credor líquido da execução (8.2.1).
    A R052 compara as classes 7 e 8 inteiras; esta olha só o par da DDR.

Referência:
    Ranking Siconfi — verificação D2_00083 (ref/ranking_descricao_verificacoes.csv); F7-18.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

import pandas as pd

from ranking_msc.rules.base import TOLERANCIA_CENTAVO, Rule, register_rule

if TYPE_CHECKING:
    from ranking_msc.engine.executor import EngineContext


def _saldo_final(df: pd.DataFrame, prefixo: str) -> float:
    """Saldo final devedor − credor das contas que começam com ``prefixo``."""
    sub = df[df["conta_contabil"].astype(str).str.startswith(prefixo)]
    debito = pd.to_numeric(sub["saldo_final_debito"], errors="coerce").fillna(0.0).sum()
    credito = pd.to_numeric(sub["saldo_final_credito"], errors="coerce").fillna(0.0).sum()
    return float(debito - credito)


@register_rule
class R118(Rule):
    """DDR: saldo de 7.2.1 diferente do de 8.2.1."""

    rule_id = "R118"
    rule_name = "DDR 7.2.1 diferente de 8.2.1"
    dimensao = "Interconta"

    def execute(self, df: pd.DataFrame, context: EngineContext) -> pd.DataFrame:
        """Acusa diferença entre o devedor de 7.2.1 e o credor de 8.2.1."""
        if df.empty or "saldo_final_debito" not in df.columns:
            return self.build_issues([])
        controle, execucao = _saldo_final(df, "721"), -_saldo_final(df, "821")
        if abs(controle - execucao) <= TOLERANCIA_CENTAVO:
            return self.build_issues([])
        return self.build_issues([{
            "severidade": "ERRO",
            "conta_contabil": "821000000",
            "descricao": (
                f"DDR desequilibrada: 7.2.1 tem saldo {controle:,.2f} e 8.2.1 tem "
                f"{execucao:,.2f} (diferença {controle - execucao:,.2f})."
            ),
            "valor_esperado": f"{controle:.2f}",
            "valor_encontrado": f"{execucao:.2f}",
            "competencia": context.competencia,
        }])
