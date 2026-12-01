"""
Regra R068 — Existem contas de todas as 8 classes contábeis.

Dimensão: Completude
Severidade padrão: ALERTA

Lógica:
    A MSC de um ente deve conter registros de todas as 8 classes do PCASP
    (1=Ativo, 2=Passivo, 3=VPD, 4=VPA, 5..8=Controles).
    Ausência de uma classe inteira pode indicar problema sistêmico.

    classes_presentes = set(conta_contabil.str[0]) nas linhas com valor ≠ 0
    (Ranking D1_00028; sem colunas de valor, conta a presença da linha)
    faltantes = {"1","2","3","4","5","6","7","8"} - classes_presentes
    SE faltantes → ALERTA(classes ausentes)

Referência:
    ref/regras_catalogo.md — R068; Portaria STN 642/2026
"""

from __future__ import annotations

from typing import TYPE_CHECKING

import pandas as pd

from ranking_msc.rules.base import Rule, linhas_com_valor, register_rule

if TYPE_CHECKING:
    from ranking_msc.engine.executor import EngineContext

_CLASSES_ESPERADAS: frozenset[str] = frozenset("12345678")
_COLUNAS_VALOR = ("saldo_inicial_debito", "saldo_final_debito", "movimento_debito")


def _tem_colunas_valor(df: pd.DataFrame) -> bool:
    """Indica se a matriz traz colunas de saldo/movimento."""
    return any(c in df.columns for c in _COLUNAS_VALOR)


@register_rule
class R068(Rule):
    """Verifica se todas as 8 classes contábeis estão presentes na MSC."""

    rule_id = "R068"
    rule_name = "8 classes presentes"
    dimensao = "Completude"

    def execute(self, df: pd.DataFrame, context: EngineContext) -> pd.DataFrame:
        """Detecta classes contábeis ausentes na MSC.

        Args:
            df: DataFrame normalizado com coluna ``conta_contabil``.
            context: metadados da execução.

        Returns:
            DataFrame de pendências — uma linha por classe ausente.
        """
        if df.empty:
            return self.build_issues([])

        # Ranking D1_00028: a classe precisa de valor diferente de zero, não só de linha.
        # Sem colunas de valor (testes/entradas parciais) vale a presença da linha.
        base = df[linhas_com_valor(df)] if _tem_colunas_valor(df) else df
        classes_presentes = set(
            base["conta_contabil"].astype(str).str.strip().str[:1].unique()
        )
        faltantes = sorted(_CLASSES_ESPERADAS - classes_presentes)

        if not faltantes:
            return self.build_issues([])

        issues = [
            {
                "severidade": "ALERTA",
                "conta_contabil": f"Classe {c}",
                "descricao": (
                    f"Classe contábil {c} ausente ou zerada na MSC. "
                    f"Classes presentes: {sorted(classes_presentes)}."
                ),
                "valor_esperado": f"Classe {c} com valor diferente de zero",
                "valor_encontrado": "sem valor",
                "competencia": context.competencia,
            }
            for c in faltantes
        ]
        return self.build_issues(issues)
