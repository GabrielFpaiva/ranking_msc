"""
Verificação comum às regras "se há A, tem de haver B" (F7-18: R107–R111).

Várias verificações do Ranking (dimensão D2) cobram a contrapartida de um registro: folha do
RPPS exige contribuição patronal, juros de parcelamento exigem o crédito no ativo, etc.
Cada regra diz o gatilho, o que é exigido e em que matriz vale (mensal ou encerramento).
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING, Literal

import pandas as pd

from ranking_msc.rules.base import TOLERANCIA_CENTAVO, competencia_de_encerramento

if TYPE_CHECKING:
    from ranking_msc.engine.executor import EngineContext

#: ``mov_d``/``mov_c`` movimento devedor/credor; ``si``/``sf`` saldo inicial/final em módulo.
Campo = Literal["mov_d", "mov_c", "si", "sf"]


@dataclass(frozen=True)
class Medida:
    """Soma de um campo nas contas que começam com algum dos prefixos."""

    prefixos: tuple[str, ...]
    campo: Campo
    nome: str


def _valor(df: pd.DataFrame, medida: Medida) -> float:
    """Soma do campo nas contas da medida (saldos em módulo do líquido D − C)."""
    sub = df[df["conta_contabil"].astype(str).str.startswith(medida.prefixos)]
    if sub.empty:
        return 0.0

    def col(nome: str) -> float:
        if nome not in sub.columns:
            return 0.0
        return float(pd.to_numeric(sub[nome], errors="coerce").fillna(0.0).sum())

    if medida.campo == "mov_d":
        return col("movimento_debito")
    if medida.campo == "mov_c":
        return col("movimento_credito")
    if medida.campo == "si":
        return abs(col("saldo_inicial_debito") - col("saldo_inicial_credito"))
    return abs(col("saldo_final_debito") - col("saldo_final_credito"))


def exige_contrapartida(
    df: pd.DataFrame,
    context: EngineContext,
    *,
    quando: Medida,
    exige: Medida,
    matriz: Literal["mensal", "encerramento"],
) -> list[dict[str, object]]:
    """Uma pendência quando ``quando`` tem valor e ``exige`` está zerado.

    Args:
        df: matriz normalizada.
        context: execução.
        quando: gatilho (ex.: salário do RPPS com movimento devedor).
        exige: contrapartida obrigatória (ex.: contribuição patronal com movimento devedor).
        matriz: ``mensal`` verifica toda competência menos a 13; ``encerramento`` só a 13.

    Returns:
        Lista com a pendência (conta = 1º prefixo da contrapartida, 9 dígitos) ou vazia.
    """
    encerramento = competencia_de_encerramento(context.competencia)
    if df.empty or encerramento != (matriz == "encerramento"):
        return []
    gatilho, contrapartida = _valor(df, quando), _valor(df, exige)
    if gatilho <= TOLERANCIA_CENTAVO or contrapartida > TOLERANCIA_CENTAVO:
        return []
    return [{
        "severidade": "ERRO",
        "conta_contabil": exige.prefixos[0].ljust(9, "0"),
        "descricao": (
            f"Há {quando.nome} ({gatilho:,.2f}) sem {exige.nome}. "
            "O registro exige a contrapartida."
        ),
        "valor_esperado": f"{exige.nome} > 0",
        "valor_encontrado": "0.00",
        "competencia": context.competencia,
    }]


def exige_movimento(
    df: pd.DataFrame, context: EngineContext, *, exige: Medida
) -> list[dict[str, object]]:
    """Uma pendência quando ``exige`` está zerado numa matriz mensal (não roda na 13).

    Serve às verificações "houve reconhecimento de X em todos os meses": cada MSC mensal
    tem de trazer o movimento.
    """
    if df.empty or competencia_de_encerramento(context.competencia):
        return []
    if _valor(df, exige) > TOLERANCIA_CENTAVO:
        return []
    return [{
        "severidade": "ERRO",
        "conta_contabil": exige.prefixos[0].ljust(9, "0"),
        "descricao": f"Sem {exige.nome} no mês. O Ranking cobra o reconhecimento todo mês.",
        "valor_esperado": f"{exige.nome} > 0",
        "valor_encontrado": "0.00",
        "competencia": context.competencia,
    }]
