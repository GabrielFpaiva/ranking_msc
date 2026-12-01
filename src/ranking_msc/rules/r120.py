"""
Regra R120 — Poderes obrigatórios do município na MSC (Ranking Siconfi D1_00022).

Dimensão: PO
Severidade padrão: ERRO

Lógica:
    A MSC do município precisa trazer o Poder Executivo (PO 10131, Prefeitura) e o Poder
    Legislativo (PO 20231, Câmara). O RPPS (10132) só é obrigatório para quem tem regime
    próprio — a matriz sozinha não diz isso, então não é cobrado. A R034 cobra PO em cada
    linha; esta cobra que os poderes apareçam.

Referência:
    Ranking Siconfi — verificação D1_00022 (ref/ranking_descricao_verificacoes.csv); F7-18.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

import pandas as pd

from ranking_msc.rules.base import Rule, register_rule

if TYPE_CHECKING:
    from ranking_msc.engine.executor import EngineContext

_PO_OBRIGATORIOS: dict[str, str] = {
    "10131": "Executivo (Prefeitura)",
    "20231": "Legislativo (Câmara)",
}


@register_rule
class R120(Rule):
    """Executivo (10131) ou Legislativo (20231) ausente da MSC."""

    rule_id = "R120"
    rule_name = "Poderes obrigatórios ausentes"
    dimensao = "PO"

    def execute(self, df: pd.DataFrame, context: EngineContext) -> pd.DataFrame:
        """Uma pendência por PO obrigatório sem nenhuma linha na matriz."""
        if df.empty or "po" not in df.columns:
            return self.build_issues([])
        presentes = set(df["po"].dropna().astype(str).str.strip())
        return self.build_issues([
            {
                "severidade": "ERRO",
                "conta_contabil": "",
                "descricao": f"A MSC não traz o Poder {nome} (PO {po}).",
                "valor_esperado": f"PO {po}",
                "valor_encontrado": "ausente",
                "competencia": context.competencia,
            }
            for po, nome in _PO_OBRIGATORIOS.items()
            if po not in presentes
        ])
