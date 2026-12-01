"""Testes da CAPAG estimada (F7-19): regressão com João Pessoa 2025 e a API."""

from __future__ import annotations

from pathlib import Path

import pandas as pd
import pytest

from ranking_msc.engine.capag import (
    ApuracaoAno,
    aplicar_icf,
    apurar_ano,
    combinar,
    estimar_capag,
    saldos_finais,
)

_FIXTURE = Path(__file__).parent / "fixtures" / "capag_jp_2023_2025.csv"


def apuracoes_jp() -> dict[int, ApuracaoAno]:
    """Dezembros 2023–2025 de João Pessoa (saldos das contas usadas, agregados)."""
    df = pd.read_csv(_FIXTURE, sep=";", dtype=str, keep_default_na=False)
    df["sf"] = df["sf"].astype(float)
    return {int(a): apurar_ano(g.drop(columns="ano")) for a, g in df.groupby("ano")}


def test_joao_pessoa_2025_bate_com_a_capag_oficial() -> None:
    """Oficial (Tesouro, 01/09/2026): I 0,260358 A; II 0,891227 B; III 0,030504 B; B → B+."""
    capag = estimar_capag(2025, apuracoes_jp(), icf="A")
    assert capag.endividamento.valor == pytest.approx(0.260358, abs=5e-7)
    assert capag.poupanca_corrente.valor == pytest.approx(0.891227, abs=5e-7)
    # demais obrigações financeiras ficam R$ 81 mil abaixo do RGF (ver capag.py)
    assert capag.liquidez.valor == pytest.approx(0.030504, abs=5e-5)
    assert (capag.endividamento.nota, capag.poupanca_corrente.nota, capag.liquidez.nota) == (
        "A", "B", "B",
    )
    assert (capag.nota, capag.nota_com_icf) == ("B", "B+")


def test_saldos_finais_usa_so_ending_balance_e_credor_negativo() -> None:
    """beginning_balance some; saldo credor vira negativo."""
    itens = [
        {"tipo_valor": "beginning_balance", "conta_contabil": "111110100", "valor": 9.0,
         "natureza_conta": "D"},
        {"tipo_valor": "ending_balance", "conta_contabil": "621200000", "valor": 5.0,
         "natureza_conta": "C", "natureza_receita": 11180000.0},
    ]
    df = saldos_finais(itens)
    assert list(df["conta_contabil"]) == ["621200000"]
    assert df["sf"].iloc[0] == -5.0 and df["nr"].iloc[0] == "11180000"


@pytest.mark.parametrize(
    ("notas", "final"),
    [(("A", "A", "B"), "A"), (("A", "B", "B"), "B"), (("C", "B", "B"), "B"),
     (("C", "C", "B"), "C"), (("A", "C", "A"), "C"), (("C", "C", "C"), "D")],
)
def test_combinar_segue_a_tabela_oficial(notas: tuple[str, str, str], final: str) -> None:
    """Combinações da Portaria MF 1.583/2023."""
    assert combinar(notas) == final


def test_icf_sobe_a_e_b_e_e_torna_nao_elegivel() -> None:
    """ICF A: A→A+, B→B+, C fica C; ICF E: n.e.; sem ICF: None."""
    assert [aplicar_icf(n, "A") for n in ("A", "B", "C")] == ["A+", "B+", "C"]
    assert aplicar_icf("A", "E") == "n.e." and aplicar_icf("B", None) is None
