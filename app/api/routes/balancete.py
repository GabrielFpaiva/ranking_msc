"""
app.api.routes.balancete
~~~~~~~~~~~~~~~~~~~~~~~~

GET /api/balancete — a matriz como balancete: uma linha por conta (somando as ICs),
com título do PCASP, saldo inicial, débito, crédito, saldo final e pendências da conta,
mais os totais por classe e grupo (F7-16). Busca e filtros ficam no frontend: a matriz
agregada tem algumas centenas de contas.
"""

from __future__ import annotations

from typing import Literal

from fastapi import APIRouter, Depends, HTTPException, Query, status
from pydantic import BaseModel

from app.api.deps import get_current_user, get_settings, get_store
from ranking_msc.exceptions import SnapshotNotFoundError
from ranking_msc.io.ref_loader import load_pcasp_titulos
from ranking_msc.io.store import MatrizRef
from ranking_msc.outputs.aggregations import balancete

router = APIRouter(prefix="/api", tags=["balancete"], dependencies=[Depends(get_current_user)])


class LinhaBalanceteOut(BaseModel):
    """Conta ou total do balancete; saldos devedor − credor (negativo = credor)."""

    conta_contabil: str
    titulo: str
    nivel: Literal["classe", "grupo", "conta"]
    saldo_inicial: float
    debito: float
    credito: float
    saldo_final: float
    pendencias: int


class BalanceteOut(BaseModel):
    """Contas da matriz e totais por classe e grupo."""

    siconfi: str
    competencia: str
    origem: str
    contas: list[LinhaBalanceteOut]
    totais: list[LinhaBalanceteOut]


@router.get("/balancete", response_model=BalanceteOut, summary="Balancete da matriz")
def get_balancete(
    siconfi: str = Query(..., pattern=r"^[a-zA-Z0-9_-]+$"),
    competencia: str = Query(..., pattern=r"^\d{4}-(0[1-9]|1[0-3])$"),
    origem: Literal["previa", "homologada"] = Query("previa"),
) -> BalanceteOut:
    """Balancete da prévia ou da homologada do mês; 404 se a matriz não existe."""
    try:
        b = balancete(
            get_store(), MatrizRef(siconfi, competencia, origem),
            load_pcasp_titulos(get_settings().paths.ref_dir),
        )
    except SnapshotNotFoundError as exc:
        raise HTTPException(
            status.HTTP_404_NOT_FOUND, f"Matriz não encontrada para {siconfi}/{competencia}."
        ) from exc
    return BalanceteOut(
        siconfi=siconfi, competencia=competencia, origem=origem,
        contas=[LinhaBalanceteOut(**linha.__dict__) for linha in b.contas],
        totais=[LinhaBalanceteOut(**linha.__dict__) for linha in b.totais],
    )
