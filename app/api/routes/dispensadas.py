"""
app.api.routes.dispensadas
~~~~~~~~~~~~~~~~~~~~~~~~~~

GET/POST/DELETE /api/dispensadas — "esse erro não faz sentido" (F7-14).

Chave regra + conta, vale para sempre (todo mês, prévia e homologada). Qualquer usuário
dispensa e desfaz; motivo obrigatório; grava quem e quando.
"""

from __future__ import annotations

from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException, Query, Response, status
from pydantic import BaseModel, Field

from app.api.deps import get_current_user, get_store
from ranking_msc.exceptions import SnapshotError

router = APIRouter(prefix="/api", tags=["dispensadas"], dependencies=[Depends(get_current_user)])

_REGRA = r"^R\d{3,4}$"


class DispensadaIn(BaseModel):
    """Pedido de dispensa: regra + conta ('' para pendência sem conta) e o motivo."""

    regra_id: str = Field(..., pattern=_REGRA)
    conta_contabil: str = Field("", pattern=r"^\d{0,9}$")
    motivo: str = Field(..., min_length=1, max_length=500)


class DispensadaOut(BaseModel):
    """Pendência dispensada, com quem e quando."""

    regra_id: str
    conta_contabil: str
    motivo: str
    usuario: str
    dispensada_em: datetime


@router.get("/dispensadas", response_model=list[DispensadaOut], summary="Lista as dispensadas")
def list_dispensadas() -> list[DispensadaOut]:
    """Todas as pendências dispensadas, mais recente primeiro."""
    return [DispensadaOut(**d.__dict__) for d in get_store().list_dispensadas()]


@router.post("/dispensadas", status_code=status.HTTP_204_NO_CONTENT, summary="Dispensa")
def dispensar(
    body: DispensadaIn,
    current_user: str = Depends(get_current_user),  # noqa: B008
) -> Response:
    """Dispensa a regra + conta; de novo troca o motivo e o autor."""
    try:
        get_store().dispensar(
            body.regra_id, body.conta_contabil, body.motivo, usuario=current_user
        )
    except SnapshotError as exc:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_ENTITY, str(exc)) from exc
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.delete("/dispensadas", status_code=status.HTTP_204_NO_CONTENT, summary="Desfaz")
def desfazer(
    regra_id: str = Query(..., pattern=_REGRA),
    conta_contabil: str = Query("", pattern=r"^\d{0,9}$"),
) -> Response:
    """Volta a contar a pendência no score ajustado."""
    if not get_store().desfazer_dispensa(regra_id, conta_contabil):
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Essa pendência não estava dispensada.")
    return Response(status_code=status.HTTP_204_NO_CONTENT)
