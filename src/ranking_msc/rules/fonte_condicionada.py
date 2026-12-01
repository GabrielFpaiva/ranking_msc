"""
Verificações de fonte de recurso (F7-18: R100, R101 condicionada; R116 fonte da União).

A FR da MSC tem 4 dígitos; o primeiro é o indicador de exercício (1 corrente, 2 anteriores)
ou ``9`` para recursos condicionados. O código 9 serve à LOA (receita prevista que depende de
lei); na execução da receita (6.2.1) e da despesa (6.2.2) já deveria ter sido reclassificado.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

import pandas as pd

from ranking_msc.rules.base import linhas_com_valor

if TYPE_CHECKING:
    from ranking_msc.engine.executor import EngineContext

def fonte_condicionada_na_execucao(
    df: pd.DataFrame, context: EngineContext, *, prefixo: str, objeto: str
) -> list[dict[str, object]]:
    """Uma pendência por conta sob ``prefixo`` com valor em FR iniciada por ``9``.

    Args:
        df: matriz normalizada (coluna ``fr`` e valores).
        context: execução.
        prefixo: contas de execução verificadas (``621`` receita, ``622`` despesa).
        objeto: "receita" ou "despesa", para a mensagem.

    Returns:
        Lista de pendências (dicts), vazia se não houver fonte condicionada com valor.
    """
    if "fr" not in df.columns or df.empty:
        return []
    contas = df["conta_contabil"].astype(str)
    fr = df["fr"].fillna("").astype(str).str.strip()
    alvo = df.assign(conta_contabil=contas, fr=fr)[
        contas.str.startswith(prefixo) & fr.str.startswith("9")
        & linhas_com_valor(df)
    ]
    issues: list[dict[str, object]] = []
    for conta, grupo in alvo.groupby("conta_contabil", sort=True):
        fontes = ", ".join(sorted(grupo["fr"].unique()))
        issues.append({
            "severidade": "ERRO",
            "conta_contabil": str(conta),
            "descricao": (
                f"Execução da {objeto} na conta {conta} com fonte de recurso condicionado "
                f"(1º dígito 9): {fontes}. Reclassifique para a fonte definitiva."
            ),
            "valor_esperado": "FR com 1º dígito 1 ou 2",
            "valor_encontrado": fontes,
            "competencia": context.competencia,
        })
    return issues


def fonte_da_uniao(df: pd.DataFrame, context: EngineContext) -> list[dict[str, object]]:
    """Uma pendência por conta com valor em fonte da União (base 000–499 após o indicador).

    Estados e municípios usam as fontes 500 em diante; 000–499 são da União.
    """
    if "fr" not in df.columns or df.empty:
        return []
    fr = df["fr"].fillna("").astype(str).str.strip()
    base = fr.str[1:4]
    alvo = df.assign(conta_contabil=df["conta_contabil"].astype(str), fr=fr)[
        (fr.str.len() == 4) & base.str.isdigit() & (base < "500") & linhas_com_valor(df)
    ]
    issues: list[dict[str, object]] = []
    for conta, grupo in alvo.groupby("conta_contabil", sort=True):
        fontes = ", ".join(sorted(grupo["fr"].unique()))
        issues.append({
            "severidade": "ERRO",
            "conta_contabil": str(conta),
            "descricao": (
                f"Conta {conta} com fonte de recurso da União (000–499): {fontes}. "
                "Ente subnacional usa as fontes a partir de 500."
            ),
            "valor_esperado": "FR com base >= 500",
            "valor_encontrado": fontes,
            "competencia": context.competencia,
        })
    return issues
