"""Testes das dispensadas (F7-14): marcação regra + conta e armazenamento sem banco."""

from __future__ import annotations

from datetime import datetime
from pathlib import Path

import pandas as pd
import pytest

from ranking_msc.exceptions import SnapshotError
from ranking_msc.io.store import Dispensada, ParquetStore
from ranking_msc.services.dispensadas import mascara_dispensadas


def _d(regra: str, conta: str) -> Dispensada:
    """Dispensa mínima."""
    return Dispensada(regra, conta, "motivo", "ana", datetime.now())


def test_mascara_casa_regra_e_conta_inclusive_pendencia_sem_conta() -> None:
    """Só a combinação exata conta; conta vazia (ou NaN) casa com dispensa de conta ''."""
    pend = pd.DataFrame({
        "regra_id": ["R082", "R082", "R054", "R010"],
        "conta_contabil": ["111", "222", "111", None],
    })
    mask = mascara_dispensadas(pend, [_d("R082", "111"), _d("R010", "")])
    assert mask.tolist() == [True, False, False, True]


def test_mascara_sem_dispensadas_ou_sem_pendencias_e_toda_falsa() -> None:
    """Casos vazios não quebram."""
    pend = pd.DataFrame({"regra_id": ["R082"], "conta_contabil": ["111"]})
    assert mascara_dispensadas(pend, []).tolist() == [False]
    vazio = pd.DataFrame(columns=["regra_id", "conta_contabil"])
    assert mascara_dispensadas(vazio, [_d("R082", "111")]).tolist() == []


def test_parquet_store_dispensar_trocar_motivo_e_desfazer(tmp_path: Path) -> None:
    """Dispensar de novo troca o motivo sem duplicar; desfazer tira; motivo vazio é recusado."""
    store = ParquetStore(tmp_path)
    store.dispensar("R082", "111", "conta encerrada", usuario="ana")
    store.dispensar("R082", "111", "  saldo transitório  ", usuario="bia")
    store.dispensar("R054", "", "regra não se aplica", usuario="ana")
    todas = store.list_dispensadas()
    assert [(d.regra_id, d.conta_contabil) for d in todas] == [("R054", ""), ("R082", "111")]
    assert todas[1].motivo == "saldo transitório" and todas[1].usuario == "bia"
    with pytest.raises(SnapshotError, match="motivo"):
        store.dispensar("R001", "1", "   ", usuario="ana")
    assert store.desfazer_dispensa("R082", "111") is True
    assert store.desfazer_dispensa("R082", "111") is False
    assert [d.regra_id for d in store.list_dispensadas()] == ["R054"]
