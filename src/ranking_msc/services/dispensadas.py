"""Pendências dispensadas pela equipe (F7-14).

A chave é **regra + conta** e vale para sempre, em todos os meses, na prévia e na
homologada. A pendência continua no resultado (o Ranking oficial conta ela); o que muda
é o score ajustado, que a desconsidera, e a marcação na lista.
"""

from __future__ import annotations

from collections.abc import Iterable

import pandas as pd

from ranking_msc.io.store import Dispensada


def mascara_dispensadas(pendencias: pd.DataFrame, dispensadas: Iterable[Dispensada]) -> pd.Series:
    """Série booleana alinhada às pendências: True nas que casam regra + conta dispensada."""
    chaves = {(d.regra_id, d.conta_contabil) for d in dispensadas}
    if pendencias.empty or not chaves:
        return pd.Series(False, index=pendencias.index, dtype=bool)
    contas = pendencias["conta_contabil"].fillna("").astype(str)
    pares = zip(pendencias["regra_id"].astype(str), contas, strict=True)
    return pd.Series([par in chaves for par in pares], index=pendencias.index, dtype=bool)
