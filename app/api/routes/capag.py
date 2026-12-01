"""
app.api.routes.capag
~~~~~~~~~~~~~~~~~~~~

GET /api/capag — CAPAG estimada a partir das MSCs de dezembro do Siconfi (F7-19).

Puxa os dezembros (MSCC, mês 12) do ano e dos dois anteriores pela API do Siconfi e aplica o
método da Portaria MF 1.583/2023. É estimativa: a nota oficial é do Tesouro.
"""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Query, status
from pydantic import BaseModel

from app.api.deps import get_current_user, get_logger
from ranking_msc.engine.capag import (
    ApuracaoAno,
    aplicar_icf,
    apurar_ano,
    estimar_capag,
    saldos_finais,
)
from ranking_msc.exceptions import SiconfiIndisponivelError
from ranking_msc.siconfi.msc import buscar_itens_msc

router = APIRouter(prefix="/api", tags=["capag"], dependencies=[Depends(get_current_user)])

# shortcut: cache em memória do processo (dezembro fechado não muda); some a cada deploy.
_APURACOES: dict[tuple[int, int], ApuracaoAno] = {}


class IndicadorOut(BaseModel):
    """Um indicador da CAPAG."""

    nome: str
    valor: float
    nota: str


class CapagOut(BaseModel):
    """CAPAG estimada de um ano-base."""

    ano: int
    indicadores: list[IndicadorOut]
    nota: str
    nota_se_icf_a: str


def _apuracao(id_ente: int, ano: int) -> ApuracaoAno:
    """Dezembro de ``ano`` do Siconfi, apurado e guardado no cache."""
    chave = (id_ente, ano)
    if chave not in _APURACOES:
        itens = buscar_itens_msc(id_ente, f"{ano}-12")
        if not itens:
            raise HTTPException(
                status.HTTP_404_NOT_FOUND, f"O Siconfi não tem a MSC de dezembro de {ano}."
            )
        _APURACOES[chave] = apurar_ano(saldos_finais(itens))
    return _APURACOES[chave]


@router.get("/capag", response_model=CapagOut, summary="CAPAG estimada pelas MSCs de dezembro")
def get_capag(
    siconfi: str = Query(..., pattern=r"^\d{7}[a-zA-Z0-9_-]*$"),
    ano: int = Query(..., ge=2018, le=2100),
) -> CapagOut:
    """Estima a CAPAG do ano-base ``ano`` (dezembros de ano-2, ano-1 e ano).

    Raises:
        HTTPException 404: falta algum dos três dezembros no Siconfi.
        HTTPException 502: o Siconfi não respondeu.
    """
    id_ente = int(siconfi[:7])
    try:
        apuracoes = {a: _apuracao(id_ente, a) for a in (ano - 2, ano - 1, ano)}
    except SiconfiIndisponivelError as exc:
        get_logger().warning("CAPAG: consulta ao Siconfi falhou: %s", exc)
        raise HTTPException(
            status.HTTP_502_BAD_GATEWAY, "O Siconfi não respondeu. Tente de novo em instantes."
        ) from exc
    capag = estimar_capag(ano, apuracoes)
    return CapagOut(
        ano=ano,
        indicadores=[
            IndicadorOut(nome=i.nome, valor=i.valor, nota=i.nota)
            for i in (capag.endividamento, capag.poupanca_corrente, capag.liquidez)
        ],
        nota=capag.nota,
        nota_se_icf_a=aplicar_icf(capag.nota, "A") or capag.nota,
    )
