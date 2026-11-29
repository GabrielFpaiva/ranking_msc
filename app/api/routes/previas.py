"""
app.api.routes.previas
~~~~~~~~~~~~~~~~~~~~~~

GET/DELETE /api/previa — quem enviou a prévia do mês e exclusão dela (F7-10).
GET /api/envios — histórico de envios do ente (F7-11).
"""

from __future__ import annotations

from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException, Query, Response, status
from pydantic import BaseModel

from app.api.deps import get_current_user, get_store
from ranking_msc.io.store import MatrizRef

router = APIRouter(prefix="/api", tags=["previas"], dependencies=[Depends(get_current_user)])

_SICONFI = Query(..., pattern=r"^[a-zA-Z0-9_-]+$")
_COMPETENCIA = Query(..., pattern=r"^\d{4}-(0[1-9]|1[0-3])$")


class PreviaOut(BaseModel):
    """Prévia gravada: quem enviou e quando (nulos em dado anterior à F7-10)."""

    siconfi: str
    competencia: str
    enviado_por: str | None
    enviado_em: datetime | None


class RegistroEnvioOut(BaseModel):
    """Linha do histórico de envios (envio, substituição ou exclusão)."""

    competencia: str
    origem: str
    acao: str
    usuario: str | None
    em: datetime


@router.get(
    "/envios", response_model=list[RegistroEnvioOut], summary="Histórico de envios do ente"
)
def list_envios(
    siconfi: str = _SICONFI, limite: int = Query(50, ge=1, le=500)
) -> list[RegistroEnvioOut]:
    """Envios, substituições e exclusões de matrizes do ente, mais recente primeiro."""
    return [
        RegistroEnvioOut(
            competencia=r.competencia, origem=r.origem, acao=r.acao, usuario=r.usuario, em=r.em
        )
        for r in get_store().list_envios(siconfi, limite)
    ]


@router.get("/previa", response_model=PreviaOut, summary="Quem enviou a prévia do mês")
def get_previa(siconfi: str = _SICONFI, competencia: str = _COMPETENCIA) -> PreviaOut:
    """Devolve o envio da prévia, ou 404 se não há prévia do mês."""
    envio = get_store().load_envio(MatrizRef(siconfi, competencia))
    if envio is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Nenhuma prévia para esta competência.")
    return PreviaOut(
        siconfi=siconfi, competencia=competencia,
        enviado_por=envio.enviado_por, enviado_em=envio.enviado_em,
    )


@router.delete("/previa", status_code=status.HTTP_204_NO_CONTENT, summary="Apaga a prévia")
def delete_previa(
    siconfi: str = _SICONFI,
    competencia: str = _COMPETENCIA,
    current_user: str = Depends(get_current_user),  # noqa: B008
) -> Response:
    """Apaga a prévia, a execução e as pendências do mês; o histórico de score fica."""
    if not get_store().delete_msc(MatrizRef(siconfi, competencia), usuario=current_user):
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Nenhuma prévia para esta competência.")
    return Response(status_code=status.HTTP_204_NO_CONTENT)
