"""
Regra R122 — Passivo financeiro cobre os restos a pagar liquidados (Ranking Siconfi D3_00021).

Dimensão: Interconta
Severidade padrão: ERRO

Lógica:
    Na MSC de dezembro, para o Executivo (PO 10131) e o RPPS (10132): o passivo circulante e
    não circulante com atributo financeiro (2.1 + 2.2, FP = 1) precisa ser maior ou igual aos
    restos a pagar liquidados ou em liquidação — RPNP em liquidação (6.3.1.2 e 6.3.1.7.2),
    RPNP liquidados a pagar (6.3.1.3) e RPP a pagar (6.3.2.1 e 6.3.2.7).

Referência:
    Ranking Siconfi — verificação D3_00021 (ref/ranking_descricao_verificacoes.csv); F7-18.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

import pandas as pd

from ranking_msc.rules.base import TOLERANCIA_CENTAVO, Rule, register_rule

if TYPE_CHECKING:
    from ranking_msc.engine.executor import EngineContext

_PO_EXECUTIVO_RPPS = ("10131", "10132")
_PASSIVO = ("21", "22")
_RP_LIQUIDADOS = ("6312", "63172", "6313", "6321", "6327")


@register_rule
class R122(Rule):
    """Passivo financeiro menor que os RP liquidados ou em liquidação (dezembro)."""

    rule_id = "R122"
    rule_name = "Passivo financeiro menor que RP liquidados"
    dimensao = "Interconta"

    def execute(self, df: pd.DataFrame, context: EngineContext) -> pd.DataFrame:
        """Compara passivo F com os RP liquidados/em liquidação, só na MSC de dezembro."""
        if (not context.competencia.endswith("-12") or df.empty
                or not {"po", "fp", "saldo_final_credito"} <= set(df.columns)):
            return self.build_issues([])
        conta = df["conta_contabil"].astype(str)
        sub = df[df["po"].astype(str).str.strip().isin(_PO_EXECUTIVO_RPPS)]
        conta = conta[sub.index]
        credor = (pd.to_numeric(sub["saldo_final_credito"], errors="coerce").fillna(0.0)
                  - pd.to_numeric(sub["saldo_final_debito"], errors="coerce").fillna(0.0))
        financeiro = sub["fp"].fillna("").astype(str).str.strip() == "1"
        passivo = float(credor[conta.str.startswith(_PASSIVO) & financeiro].sum())
        restos = float(credor[conta.str.startswith(_RP_LIQUIDADOS)].sum())
        if passivo >= restos - TOLERANCIA_CENTAVO:
            return self.build_issues([])
        return self.build_issues([{
            "severidade": "ERRO",
            "conta_contabil": "",
            "descricao": (
                f"Passivo financeiro (2.1 + 2.2, FP=1) de {passivo:,.2f} menor que os restos a "
                f"pagar liquidados ou em liquidação ({restos:,.2f}), Executivo + RPPS."
            ),
            "valor_esperado": f">= {restos:.2f}",
            "valor_encontrado": f"{passivo:.2f}",
            "competencia": context.competencia,
        }])
