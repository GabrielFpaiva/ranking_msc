"""
Verificação comum às regras "conta redutora maior que o ativo" no encerramento (F7-18).

O Ranking Siconfi (dimensão D2, MSC de encerramento, saldo final) acusa quando o ajuste
para perdas, a depreciação ou a amortização acumulada passa do valor do ativo que reduz:
o ativo líquido ficaria negativo. Cada regra (R094–R099) só diz quais contas são o ativo
e quais são a redutora.
"""

from __future__ import annotations

from collections.abc import Callable
from typing import TYPE_CHECKING

import pandas as pd

from ranking_msc.io.ref_loader import load_pcasp_titulos
from ranking_msc.rules.base import TOLERANCIA_CENTAVO, competencia_de_encerramento

if TYPE_CHECKING:
    from ranking_msc.engine.executor import EngineContext

#: Recebe código (9 dígitos) e título PCASP; diz se a conta é a redutora.
Predicado = Callable[[str, str], bool]


def _eh_redutora_por_titulo(titulo: str) -> bool:
    """Contas redutoras do PCASP têm título começando por "(-)"."""
    return titulo.startswith("(-)")


def redutora_maior_que_ativo(
    df: pd.DataFrame,
    context: EngineContext,
    *,
    prefixos_ativo: tuple[str, ...],
    eh_redutora: Predicado,
    ativo: str,
    redutora: str,
    prefixos_redutora: tuple[str, ...] | None = None,
) -> list[dict[str, object]]:
    """Compara, no encerramento, o saldo final da redutora com o do ativo.

    Ativo = contas sob ``prefixos_ativo`` que não são redutoras (saldo devedor − credor).
    Redutora = contas sob ``prefixos_redutora`` (padrão: os do ativo) para as quais
    ``eh_redutora`` é verdadeiro (saldo credor − devedor).

    Args:
        df: matriz normalizada.
        context: execução; fora da competência 13 não há verificação.
        prefixos_ativo: prefixos das contas do ativo (ex.: ``("1231",)``).
        eh_redutora: predicado sobre (conta, título) que marca a redutora.
        ativo: nome do ativo para a mensagem.
        redutora: nome da redutora para a mensagem.
        prefixos_redutora: onde procurar a redutora, quando fica fora do grupo do ativo
            (ex.: depreciação em ``1238``).

    Returns:
        Uma pendência (dict) quando a redutora passa do ativo; lista vazia caso contrário.
    """
    if not competencia_de_encerramento(context.competencia) or df.empty:
        return []

    titulo = dict(
        load_pcasp_titulos(context.settings.paths.ref_dir)[["conta_contabil", "titulo"]]
        .itertuples(index=False, name=None)
    )
    sf = df.assign(
        conta_contabil=df["conta_contabil"].astype(str),
        _sf=pd.to_numeric(df["saldo_final_debito"], errors="coerce").fillna(0.0)
        - pd.to_numeric(df["saldo_final_credito"], errors="coerce").fillna(0.0),
    ).groupby("conta_contabil")["_sf"].sum()

    onde_redutora = prefixos_redutora or prefixos_ativo
    valor_ativo = valor_redutora = 0.0
    for conta, saldo in sf.items():
        conta_s, tit = str(conta), titulo.get(str(conta), "")
        if conta_s.startswith(onde_redutora) and eh_redutora(conta_s, tit):
            valor_redutora -= float(saldo)
        elif conta_s.startswith(prefixos_ativo) and not _eh_redutora_por_titulo(tit):
            valor_ativo += float(saldo)

    if valor_redutora <= valor_ativo + TOLERANCIA_CENTAVO:
        return []
    return [{
        "severidade": "ERRO",
        "conta_contabil": prefixos_ativo[0].ljust(9, "0"),
        "descricao": (
            f"{redutora} ({valor_redutora:,.2f}) maior que {ativo} ({valor_ativo:,.2f}) "
            "no encerramento: o ativo líquido ficaria negativo."
        ),
        "valor_esperado": f"<= {valor_ativo:.2f}",
        "valor_encontrado": f"{valor_redutora:.2f}",
        "competencia": context.competencia,
    }]


def redutora_por_titulo(*palavras: str) -> Predicado:
    """Redutora = título "(-)" que contém alguma das ``palavras``."""
    return lambda _conta, tit: _eh_redutora_por_titulo(tit) and any(p in tit for p in palavras)


def redutora_por_detalhe(detalhes: frozenset[str]) -> Predicado:
    """Redutora pelos dígitos 6–7 do código (ex.: ``01`` = bens móveis em 1.2.3.8).

    O 5º dígito é o nível de consolidação (1 consolidação, 2 intra, 3–5 inter OFSS).
    """
    return lambda conta, _tit: conta[5:7] in detalhes
