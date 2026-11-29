"""
Matriz homologada pela API de dados abertos do Siconfi (F7-12).

A API devolve, linha a linha, o mesmo conteúdo do CSV entregue (spike F7-03): uma
consulta por classe de conta (1–8) × tipo de valor, paginada. Este módulo busca tudo,
monta o CSV no leiaute oficial e o entrega ao ``read_msc_csv`` — assim a homologada
passa exatamente pelo mesmo leitor e motor que a prévia.

Duas coisas precisam bater com o arquivo original para as regras de leiaute não
acusarem erro que a matriz não tem:

- a ordem das linhas: ``entrada_msc`` é a posição da linha no arquivo entregue;
- a posição de cada IC: segue o "Conjunto de IC" oficial da conta (``id_ic`` do PCASP,
  Anexo II da Portaria STN 642), com o slot vazio quando a IC não veio.

Doc: https://apidatalake.tesouro.gov.br/docs/siconfi/
"""

from __future__ import annotations

import io
import logging
from collections.abc import Mapping
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import httpx

from ranking_msc.exceptions import InputFormatError, SiconfiIndisponivelError
from ranking_msc.io.reader_msc import RawMSC, read_msc_csv
from ranking_msc.io.ref_loader import load_pcasp

logger = logging.getLogger("ranking_msc")

BASE_URL = "https://apidatalake.tesouro.gov.br/ords/siconfi/tt"
_ENDPOINT_POR_CLASSE = {
    1: "msc_patrimonial", 2: "msc_patrimonial", 3: "msc_patrimonial", 4: "msc_patrimonial",
    5: "msc_orcamentaria", 6: "msc_orcamentaria", 7: "msc_controle", 8: "msc_controle",
}
_TIPOS_VALOR = ("beginning_balance", "period_change", "ending_balance")
_LIMITE = 5000
_MAX_PAGINAS = 20  # 100 mil linhas por classe × tipo; a matriz inteira tem ~30 mil.

# Conjunto de IC oficial (aba "Conjunto de IC" do leiaute STN): id_ic → tipo de cada slot.
CONJUNTOS_IC: dict[str, tuple[str, ...]] = {
    "1": ("PO",),
    "2": ("PO", "FP"),
    "3": ("PO", "FP", "DC"),
    "4": ("PO", "FP", "FR", "CO"),
    "5": ("PO", "FR", "CO"),
    "6": ("PO", "FR", "CO", "NR"),
    "7": ("PO", "FS", "FR", "CO", "ND"),
    "8": ("PO", "FP", "DC", "FR"),
    "9": ("PO", "FS", "FR", "CO", "ND", "AI"),
}


class MatrizNaoEntregueError(SiconfiIndisponivelError):
    """A API respondeu, mas não há matriz do ente para a competência."""


def parametros_matriz(competencia: str) -> tuple[int, str, int]:
    """``(ano, co_tipo_matriz, me_referencia)``: mês 13 é a MSCE (encerramento) de dezembro."""
    ano, mes = (int(p) for p in competencia.split("-"))
    return (ano, "MSCE", 12) if mes == 13 else (ano, "MSCC", mes)


def _buscar_fatia(
    client: httpx.Client, id_ente: int, competencia: str, classe: int, tipo_valor: str
) -> list[dict[str, object]]:
    """Todas as páginas de uma classe × tipo de valor."""
    ano, tipo_matriz, mes = parametros_matriz(competencia)
    url = f"{BASE_URL}/{_ENDPOINT_POR_CLASSE[classe]}"
    itens: list[dict[str, object]] = []
    for pagina in range(_MAX_PAGINAS):
        resp = client.get(url, params={
            "id_ente": id_ente, "an_referencia": ano, "me_referencia": mes,
            "co_tipo_matriz": tipo_matriz, "classe_conta": classe, "id_tv": tipo_valor,
            "limit": _LIMITE, "offset": pagina * _LIMITE,
        })
        resp.raise_for_status()
        dados = resp.json()
        itens.extend(dados.get("items", []))
        if not dados.get("hasMore"):
            return itens
    raise SiconfiIndisponivelError(
        f"Resposta do Siconfi truncada: classe {classe}, {tipo_valor} passou de "
        f"{_MAX_PAGINAS} páginas."
    )


def buscar_itens_msc(
    id_ente: int,
    competencia: str,
    *,
    transport: httpx.BaseTransport | None = None,
    timeout: float = 60.0,
) -> list[dict[str, object]]:
    """Busca as 24 fatias (classe × tipo de valor) em paralelo e junta os itens.

    Raises:
        SiconfiIndisponivelError: erro HTTP, timeout, falha de conexão ou JSON inválido.
    """
    fatias = [(c, tv) for c in _ENDPOINT_POR_CLASSE for tv in _TIPOS_VALOR]
    try:
        with httpx.Client(transport=transport, timeout=timeout) as client, ThreadPoolExecutor(
            max_workers=6
        ) as pool:
            partes = pool.map(
                lambda f: _buscar_fatia(client, id_ente, competencia, f[0], f[1]), fatias
            )
            return [item for parte in partes for item in parte]
    except (httpx.HTTPError, ValueError) as exc:
        raise SiconfiIndisponivelError(f"Falha ao consultar a MSC no Siconfi: {exc}") from exc


def _texto(valor: object) -> str:
    """Valor da API como texto do CSV (``None`` vira vazio)."""
    return "" if valor is None else str(valor)


def _valores_ic(item: Mapping[str, object]) -> dict[str, str]:
    """Valor de cada tipo de IC no item da API (vazio quando a IC não veio)."""
    funcao, subfuncao = item.get("funcao"), item.get("subfuncao")
    fs = f"{int(str(funcao)):02d}{int(str(subfuncao)):03d}" if funcao and subfuncao else ""
    return {
        "PO": _texto(item.get("poder_orgao")),
        "FP": _texto(item.get("financeiro_permanente")),
        "DC": _texto(item.get("divida_consolidada")),
        "FR": _texto(item.get("fonte_recursos")),
        "CO": _texto(item.get("complemento_fonte")),
        "NR": _texto(item.get("natureza_receita")),
        "ND": _texto(item.get("natureza_despesa")),
        "FS": fs,
        "AI": _texto(item.get("ano_inscricao")),
    }


def montar_csv(
    itens: list[dict[str, object]],
    siconfi: str,
    competencia: str,
    conjunto_por_conta: Mapping[str, str],
) -> bytes:
    """Monta o CSV da matriz no leiaute de entrega, na ordem de ``entrada_msc``.

    Raises:
        InputFormatError: conta sem conjunto de IC conhecido no PCASP.
    """
    linhas = [
        f"{siconfi};{competencia}",
        "CONTA;IC1;TIPO1;IC2;TIPO2;IC3;TIPO3;IC4;TIPO4;IC5;TIPO5;IC6;TIPO6;"
        "Valor;Tipo_valor;Natureza_valor",
    ]
    for item in sorted(itens, key=lambda i: int(str(i["entrada_msc"]))):
        conta = str(item["conta_contabil"])
        conjunto = CONJUNTOS_IC.get(conjunto_por_conta.get(conta, ""))
        if conjunto is None:
            raise InputFormatError(
                f"Conta {conta} da matriz homologada sem conjunto de IC conhecido no PCASP."
            )
        valores = _valores_ic(item)
        slots: list[str] = []
        for i in range(6):
            tipo = conjunto[i] if i < len(conjunto) else ""
            valor = valores.get(tipo, "")
            slots += [valor, tipo if valor else ""]
        linhas.append(";".join([
            conta, *slots, _texto(item["valor"]), str(item["tipo_valor"]),
            str(item["natureza_conta"]),
        ]))
    return ("\n".join(linhas) + "\n").encode("utf-8")


def buscar_msc_homologada(
    siconfi: str,
    competencia: str,
    *,
    ref_dir: str | Path,
    transport: httpx.BaseTransport | None = None,
) -> RawMSC:
    """Busca a matriz homologada do ente e devolve no mesmo formato do upload.

    Args:
        siconfi: código do ente como no CSV (ex.: ``2507507EX``); os 7 primeiros dígitos
            são o código IBGE.
        competencia: ``YYYY-MM`` (mês 13 = encerramento).
        ref_dir: pasta das tabelas de referência (PCASP com ``id_ic``).
        transport: transporte httpx alternativo, para testes sem rede.

    Raises:
        InputFormatError: ``siconfi`` sem código IBGE, ou conta fora do PCASP.
        MatrizNaoEntregueError: o Siconfi não tem matriz para a competência.
        SiconfiIndisponivelError: falha de rede ou resposta inválida.
    """
    if not (len(siconfi) >= 7 and siconfi[:7].isdigit()):
        raise InputFormatError(f"Código SICONFI sem código IBGE no início: {siconfi!r}.")
    itens = buscar_itens_msc(int(siconfi[:7]), competencia, transport=transport)
    if not itens:
        raise MatrizNaoEntregueError(
            f"O Siconfi ainda não tem matriz homologada de {competencia} para {siconfi}."
        )
    pcasp = load_pcasp(ref_dir)
    conjunto_por_conta = dict(
        zip(pcasp["conta_contabil"].str.strip(), pcasp["id_ic"].str.strip(), strict=True)
    )
    logger.info("Matriz homologada %s %s: %d linhas da API.", siconfi, competencia, len(itens))
    return read_msc_csv(io.BytesIO(montar_csv(itens, siconfi, competencia, conjunto_por_conta)))
