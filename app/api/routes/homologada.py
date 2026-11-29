"""
app.api.routes.homologada
~~~~~~~~~~~~~~~~~~~~~~~~~

GET/POST /api/homologada — matriz homologada puxada da API do Siconfi (F7-12).

A busca leva ~10 s (24 consultas em paralelo) e roda as mesmas regras da prévia. O
resultado fica guardado com quem buscou e quando; buscar de novo substitui. Não há
exclusão: a matriz voltaria na próxima busca.
"""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Query, status

from app.api.deps import (
    absolute_reports_dir,
    absolute_snapshots_dir,
    get_current_user,
    get_logger,
    get_settings,
    get_store,
)
from app.api.routes.previas import PreviaOut
from app.api.routes.run import _acquire_run_lock, build_run_summary
from app.api.schemas import RunSummaryOut
from ranking_msc.engine.locks import release_execution_lock
from ranking_msc.exceptions import InputFormatError, SiconfiIndisponivelError
from ranking_msc.io.store import MatrizRef
from ranking_msc.services.pipeline import run_full_pipeline
from ranking_msc.siconfi.msc import MatrizNaoEntregueError, buscar_msc_homologada

router = APIRouter(prefix="/api", tags=["homologada"], dependencies=[Depends(get_current_user)])

_SICONFI = Query(..., pattern=r"^\d{7}[a-zA-Z0-9_-]*$")
_COMPETENCIA = Query(..., pattern=r"^\d{4}-(0[1-9]|1[0-3])$")


@router.get("/homologada", response_model=PreviaOut, summary="Quando a homologada foi buscada")
def get_homologada(siconfi: str = _SICONFI, competencia: str = _COMPETENCIA) -> PreviaOut:
    """Quem buscou a homologada do mês e quando, ou 404 se nunca foi buscada."""
    envio = get_store().load_envio(MatrizRef(siconfi, competencia, "homologada"))
    if envio is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Homologada ainda não buscada.")
    return PreviaOut(
        siconfi=siconfi, competencia=competencia,
        enviado_por=envio.enviado_por, enviado_em=envio.enviado_em,
    )


@router.post(
    "/homologada", response_model=RunSummaryOut, summary="Busca a homologada no Siconfi e roda"
)
def buscar_homologada(
    siconfi: str = _SICONFI,
    competencia: str = _COMPETENCIA,
    current_user: str = Depends(get_current_user),  # noqa: B008
) -> RunSummaryOut:
    """Busca a matriz homologada no Siconfi, roda as regras e guarda o resultado.

    Raises:
        HTTPException 404: o Siconfi ainda não tem a matriz do mês.
        HTTPException 409: já há execução em andamento para o mês.
        HTTPException 502: o Siconfi não respondeu ou respondeu algo inválido.
    """
    settings = get_settings()
    api_logger = get_logger()
    try:
        raw = buscar_msc_homologada(siconfi, competencia, ref_dir=settings.paths.ref_dir)
    except MatrizNaoEntregueError as exc:
        raise HTTPException(status.HTTP_404_NOT_FOUND, str(exc)) from exc
    except SiconfiIndisponivelError as exc:
        api_logger.warning("Busca da homologada falhou: %s", exc)
        raise HTTPException(
            status.HTTP_502_BAD_GATEWAY, "O Siconfi não respondeu. Tente de novo em instantes."
        ) from exc
    except InputFormatError as exc:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_ENTITY, str(exc)) from exc

    lock = _acquire_run_lock(
        snapshots_dir=absolute_snapshots_dir(), siconfi=siconfi,
        competencia=competencia, current_user=current_user,
    )
    try:
        run = run_full_pipeline(
            raw,
            settings=settings,
            store=get_store(),
            reports_dir=absolute_reports_dir(),
            logger=api_logger,
            usuario=current_user,
            lock_token=lock.token,
            report_filename=f"pendencias_{siconfi}_{competencia}_homologada.xlsx",
            log_message="Busca da homologada concluida",
            origem="homologada",
        )
        return build_run_summary(raw, run)
    finally:
        release_execution_lock(lock)
