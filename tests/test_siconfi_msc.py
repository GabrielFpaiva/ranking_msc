"""Testes da matriz homologada via API do Siconfi (siconfi/msc.py, F7-12).

Sem rede: a API é simulada com ``httpx.MockTransport``. A conferência contra o CSV
homologado real roda só com ``MCRA_LIVE_SICONFI=1`` (chama a API pública, ~20 s).
"""

from __future__ import annotations

import os
from pathlib import Path

import httpx
import pandas as pd
import pytest

from ranking_msc.exceptions import InputFormatError, SiconfiIndisponivelError
from ranking_msc.io.reader_msc import read_msc_csv
from ranking_msc.siconfi.msc import (
    MatrizNaoEntregueError,
    buscar_msc_homologada,
    montar_csv,
    parametros_matriz,
)

_REF = Path(__file__).resolve().parents[1] / "ref"


def _item(**campos: object) -> dict[str, object]:
    """Item da API com os campos de IC nulos, salvo os dados."""
    base: dict[str, object] = {
        "poder_orgao": "10131", "financeiro_permanente": None, "divida_consolidada": None,
        "fonte_recursos": None, "complemento_fonte": None, "natureza_receita": None,
        "natureza_despesa": None, "funcao": None, "subfuncao": None, "ano_inscricao": None,
        "tipo_valor": "ending_balance", "natureza_conta": "D",
    }
    return base | campos


def test_parametros_matriz_mes_13_e_encerramento_de_dezembro() -> None:
    """Mês comum → MSCC do mês; mês 13 → MSCE com referência 12."""
    assert parametros_matriz("2025-11") == (2025, "MSCC", 11)
    assert parametros_matriz("2025-13") == (2025, "MSCE", 12)


def test_montar_csv_respeita_slots_do_conjunto_e_ordem_de_entrada() -> None:
    """IC ausente deixa o slot vazio no lugar; linhas saem na ordem de entrada_msc."""
    itens = [
        _item(entrada_msc=2, conta_contabil="531100000", funcao="4", subfuncao="121",
              fonte_recursos="2500", natureza_despesa="33903099", ano_inscricao=2024,
              valor=11324.9),
        _item(entrada_msc=1, conta_contabil="111110200", financeiro_permanente=1,
              fonte_recursos="1500", valor=10.5, tipo_valor="beginning_balance"),
    ]
    texto = montar_csv(itens, "2507507EX", "2025-12", {"531100000": "9", "111110200": "4"})
    linhas = texto.decode().splitlines()
    assert linhas[0] == "2507507EX;2025-12"
    assert linhas[2] == "111110200;10131;PO;1;FP;1500;FR;;;;;;;10.5;beginning_balance;D"
    assert linhas[3] == (
        "531100000;10131;PO;04121;FS;2500;FR;;;33903099;ND;2024;AI;11324.9;ending_balance;D"
    )


def test_montar_csv_conta_fora_do_pcasp_levanta_inputformaterror() -> None:
    """Sem conjunto de IC não há como posicionar as ICs."""
    with pytest.raises(InputFormatError, match="999999999"):
        montar_csv([_item(entrada_msc=1, conta_contabil="999999999", valor=1)], "x", "2025-12", {})


def _transporte(itens_por_classe: dict[int, list[dict[str, object]]]) -> httpx.MockTransport:
    """API falsa: devolve os itens da classe pedida só no ending_balance, em uma página."""

    def responder(request: httpx.Request) -> httpx.Response:
        classe = int(request.url.params["classe_conta"])
        tv = request.url.params["id_tv"]
        assert request.url.params["co_tipo_matriz"] == "MSCC"
        itens = [i for i in itens_por_classe.get(classe, []) if i["tipo_valor"] == tv]
        return httpx.Response(200, json={"items": itens, "hasMore": False})

    return httpx.MockTransport(responder)


def test_buscar_msc_homologada_vira_rawmsc_do_leitor() -> None:
    """Itens de classes diferentes viram uma RawMSC com saldos pivotados."""
    itens = {
        1: [_item(entrada_msc=1, conta_contabil="111110200", financeiro_permanente=1,
                  fonte_recursos="1500", complemento_fonte="1001", valor=100.0)],
        8: [_item(entrada_msc=2, conta_contabil="821110100", fonte_recursos="1500",
                  valor=7.0, natureza_conta="C")],
    }
    raw = buscar_msc_homologada(
        "2507507EX", "2025-12", ref_dir=_REF, transport=_transporte(itens)
    )
    assert (raw.siconfi, raw.competencia) == ("2507507EX", "2025-12")
    df = raw.df.set_index("conta_contabil")
    assert df.loc["111110200", "saldo_final_debito"] == 100.0
    assert df.loc["821110100", "tipo2"] == "FR"
    assert df.loc["821110100", "saldo_final_credito"] == 7.0


def test_buscar_msc_homologada_sem_itens_levanta_matriznaoentregue() -> None:
    """API sem nenhum item → matriz não entregue (vira 404 na rota)."""
    with pytest.raises(MatrizNaoEntregueError, match="2025-12"):
        buscar_msc_homologada("2507507EX", "2025-12", ref_dir=_REF, transport=_transporte({}))


def test_buscar_msc_homologada_erro_http_levanta_siconfiindisponivel() -> None:
    """HTTP 500 do Siconfi → SiconfiIndisponivelError."""
    transporte = httpx.MockTransport(lambda request: httpx.Response(500))
    with pytest.raises(SiconfiIndisponivelError):
        buscar_msc_homologada("2507507EX", "2025-12", ref_dir=_REF, transport=transporte)


def test_siconfi_sem_codigo_ibge_levanta_inputformaterror() -> None:
    """O id_ente sai dos 7 primeiros dígitos do código."""
    with pytest.raises(InputFormatError, match="IBGE"):
        buscar_msc_homologada("EX", "2025-12", ref_dir=_REF, transport=_transporte({}))


@pytest.mark.skipif(not os.environ.get("MCRA_LIVE_SICONFI"), reason="chama a API pública")
@pytest.mark.parametrize(
    ("competencia", "arquivo"),
    [("2025-12", "2507507EX-2025-12-001.csv"), ("2025-13", "2507507EX-2025-13-001.csv")],
)
def test_ao_vivo_api_igual_ao_csv_homologado(competencia: str, arquivo: str) -> None:
    """A matriz montada da API é idêntica ao CSV homologado de João Pessoa."""
    api = buscar_msc_homologada("2507507EX", competencia, ref_dir=_REF).df
    csv = read_msc_csv(_REF / "amostras" / arquivo).df
    pd.testing.assert_frame_equal(api.reset_index(drop=True), csv.reset_index(drop=True))
