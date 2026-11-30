"""
Verificação comum às regras de fonte condicionada na execução (F7-18: R100, R101).

A FR da MSC tem 4 dígitos; o primeiro é o indicador de exercício (1 corrente, 2 anteriores)
ou ``9`` para recursos condicionados. O código 9 serve à LOA (receita prevista que depende de
lei); na execução da receita (6.2.1) e da despesa (6.2.2) já deveria ter sido reclassificado.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

import pandas as pd

from ranking_msc.rules.base import TOLERANCIA_CENTAVO

if TYPE_CHECKING:
    from ranking_msc.engine.executor import EngineContext

_VALORES = (
    "saldo_inicial_debito", "saldo_inicial_credito", "movimento_debito",
    "movimento_credito", "saldo_final_debito", "saldo_final_credito",
)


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
    cols = [c for c in _VALORES if c in df.columns]
    com_valor = df[cols].apply(pd.to_numeric, errors="coerce").fillna(0.0).abs().max(axis=1)
    alvo = df.assign(conta_contabil=contas, fr=fr)[
        contas.str.startswith(prefixo) & fr.str.startswith("9")
        & (com_valor > TOLERANCIA_CENTAVO)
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
