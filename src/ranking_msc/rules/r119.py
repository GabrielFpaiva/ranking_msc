"""
Regra R119 — Ano de inscrição (AI) nas contas de restos a pagar (Ranking Siconfi D1_00044).

Dimensão: AI
Severidade padrão: ERRO

Lógica:
    Nas contas de restos a pagar listadas pela verificação oficial (5.3.1.1, 5.3.1.2, 5.3.1.6,
    5.3.1.7, 5.3.2.x, 6.3.1.x, 6.3.2.x), toda linha com valor precisa da IC AI preenchida.
    R020/R029 cobrem o mapa de ICs e o formato do AI; esta fixa a lista oficial.

Referência:
    Ranking Siconfi — verificação D1_00044 (ref/ranking_descricao_verificacoes.csv); F7-18.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

import pandas as pd

from ranking_msc.rules.base import Rule, ic_mask_informada, linhas_com_valor, register_rule

if TYPE_CHECKING:
    from ranking_msc.engine.executor import EngineContext

#: Contas da verificação oficial sem os zeros finais (531100000 → 5311).
_CONTAS_RP: tuple[str, ...] = (
    "5311", "5312", "5316", "5317", "5321", "5322", "5326", "5327",
    "6311", "6312", "6313", "6314", "6315", "6316", "63171", "63172", "63191", "63199",
    "6321", "6322", "6326", "6327", "63291", "63299",
)


@register_rule
class R119(Rule):
    """Restos a pagar sem ano de inscrição (AI)."""

    rule_id = "R119"
    rule_name = "Restos a pagar sem AI"
    dimensao = "AI"

    def execute(self, df: pd.DataFrame, context: EngineContext) -> pd.DataFrame:
        """Uma pendência por conta de RP com linha de valor sem AI."""
        if df.empty:
            return self.build_issues([])
        contas = df["conta_contabil"].astype(str)
        ai = df["ai"] if "ai" in df.columns else pd.Series("", index=df.index)
        sem_ai = df[contas.str.startswith(_CONTAS_RP) & linhas_com_valor(df)
                    & ~ic_mask_informada(ai)]
        return self.build_issues([
            {
                "severidade": "ERRO",
                "conta_contabil": str(conta),
                "descricao": (
                    f"Conta de restos a pagar {conta} com {len(grupo)} linha(s) com valor "
                    "sem o ano de inscrição (IC AI)."
                ),
                "valor_esperado": "AI preenchido",
                "valor_encontrado": "AI vazio",
                "competencia": context.competencia,
            }
            for conta, grupo in sem_ai.groupby(contas[sem_ai.index], sort=True)
        ])
