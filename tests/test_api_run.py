"""
Testes do endpoint POST /api/run.

Cobre o ciclo completo: upload do CSV → motor → snapshot/Excel/metadata
gravados em diretório temporário. Usa monkeypatch para apontar
``app.api.deps.absolute_snapshots_dir`` e ``absolute_reports_dir`` para
diretórios isolados, evitando colisão com data/snapshots reais.
"""

from __future__ import annotations

import io
from collections.abc import Iterator
from pathlib import Path

import pytest
from app.api import deps as api_deps
from app.api.main import app
from app.api.routes import capag as capag_routes
from fastapi.testclient import TestClient

from ranking_msc.engine.locks import acquire_execution_lock, release_execution_lock
from tests.conftest import _build_msc_csv_bytes  # type: ignore[attr-defined]
from tests.test_capag import apuracoes_jp


@pytest.fixture
def isolated_dirs(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> Iterator[tuple[Path, Path]]:
    """Redireciona snapshots/reports para tmp_path durante o teste."""
    snapshots = tmp_path / "snapshots"
    reports = tmp_path / "reports"
    snapshots.mkdir()
    reports.mkdir()

    monkeypatch.setattr(api_deps, "absolute_snapshots_dir", lambda: snapshots)
    monkeypatch.setattr(api_deps, "absolute_reports_dir", lambda: reports)
    # Os módulos de rotas importaram a função, não o módulo — patcheia também lá.
    from app.api.routes import run as run_module

    monkeypatch.setattr(run_module, "absolute_snapshots_dir", lambda: snapshots)
    monkeypatch.setattr(run_module, "absolute_reports_dir", lambda: reports)
    yield snapshots, reports


class TestRunEndpoint:
    def test_run_csv_minimo_retorna_resumo_com_score(
        self,
        isolated_dirs: tuple[Path, Path],
    ) -> None:
        """POST /api/run com CSV mínimo válido devolve RunSummaryOut completo."""
        snapshots, _ = isolated_dirs
        csv_bytes = _build_msc_csv_bytes()
        client = TestClient(app)

        response = client.post(
            "/api/run",
            files={"file": ("msc.csv", csv_bytes, "text/csv")},
        )

        assert response.status_code == 200, response.text
        body = response.json()
        assert body["siconfi"] == "2507507EX"
        assert body["competencia"] == "2025-11"
        assert body["status"] in {"OK", "PARCIAL", "ERRO"}
        assert body["score"]["pontuacao"] >= 0
        assert body["score"]["banda"] in {"A", "B", "C", "D", "E"}
        assert isinstance(body["top_regras"], list)
        # Snapshots foram persistidos no diretório isolado
        snapshot_path = (
            snapshots / body["siconfi"] / body["competencia"] / "resultado_regras.parquet"
        )
        assert snapshot_path.exists()

    def test_run_excel_gerado_pela_api_contem_aba_score(
        self,
        isolated_dirs: tuple[Path, Path],
    ) -> None:
        """Regressão: o Excel gerado pelo /api/run inclui a aba Score.

        A cópia antiga do pipeline na rota não passava score_result ao
        export_issues_excel e o relatório saía sem a aba Score.
        """
        from openpyxl import load_workbook

        _, reports = isolated_dirs
        client = TestClient(app)

        response = client.post(
            "/api/run",
            files={"file": ("msc.csv", _build_msc_csv_bytes(), "text/csv")},
        )

        assert response.status_code == 200, response.text
        body = response.json()
        report_path = reports / f"pendencias_{body['siconfi']}_{body['competencia']}.xlsx"
        assert report_path.exists()
        workbook = load_workbook(report_path, read_only=True)
        assert "Score" in workbook.sheetnames

    def test_run_arquivo_vazio_retorna_400(
        self,
        isolated_dirs: tuple[Path, Path],
    ) -> None:
        """Arquivo vazio falha com 400 e mensagem clara."""
        client = TestClient(app)
        response = client.post(
            "/api/run",
            files={"file": ("empty.csv", b"", "text/csv")},
        )
        assert response.status_code == 400
        assert "vazio" in response.json()["detail"].lower()

    def test_run_csv_invalido_retorna_400(
        self,
        isolated_dirs: tuple[Path, Path],
    ) -> None:
        """CSV sem metadata válida → InputFormatError → 400."""
        client = TestClient(app)
        response = client.post(
            "/api/run",
            files={"file": ("bad.csv", b"linha solta sem metadata\n", "text/csv")},
        )
        assert response.status_code == 400

    def test_run_mesmo_siconfi_competencia_em_andamento_retorna_409(
        self,
        isolated_dirs: tuple[Path, Path],
    ) -> None:
        """Lock por ente/competencia evita sobrescrita concorrente de snapshots."""
        snapshots, _ = isolated_dirs
        lock = acquire_execution_lock(
            snapshots / ".locks",
            siconfi="2507507EX",
            competencia="2025-11",
            usuario="outro-user",
        )
        client = TestClient(app)

        try:
            response = client.post(
                "/api/run",
                files={"file": ("msc.csv", _build_msc_csv_bytes(), "text/csv")},
            )
        finally:
            release_execution_lock(lock)

        assert response.status_code == 409
        assert "em andamento" in response.json()["detail"]


class TestPreviaDoMes:
    """F7-10: ano/mês conferidos com o CSV, aviso de prévia existente, consulta e exclusão."""

    def _enviar(self, client: TestClient, **form: str) -> object:
        """POST /api/run com o CSV mínimo (11/2025) e os campos de formulário dados."""
        return client.post(
            "/api/run",
            files={"file": ("msc.csv", _build_msc_csv_bytes(), "text/csv")},
            data=form,
        )

    def test_mes_escolhido_diferente_do_csv_retorna_400(
        self, isolated_dirs: tuple[Path, Path]
    ) -> None:
        """Escolheu 10/2025 mas o CSV é de 11/2025 → 400 e nada gravado."""
        snapshots, _ = isolated_dirs
        client = TestClient(app)
        response = self._enviar(client, ano="2025", mes="10")
        assert response.status_code == 400
        assert "2025-11" in response.json()["detail"]
        assert not (snapshots / "2507507EX").exists()

    def test_segundo_envio_pede_confirmacao_e_substituir_troca(
        self, isolated_dirs: tuple[Path, Path]
    ) -> None:
        """Mês já enviado → 409 com quem enviou; com substituir=true roda de novo."""
        client = TestClient(app)
        assert self._enviar(client, ano="2025", mes="11").status_code == 200

        conflito = self._enviar(client, ano="2025", mes="11")
        assert conflito.status_code == 409
        detail = conflito.json()["detail"]
        assert detail["codigo"] == "previa_existente"
        assert detail["competencia"] == "2025-11"
        assert detail["enviado_por"] == "test-user"
        assert detail["enviado_em"]

        assert self._enviar(client, ano="2025", mes="11", substituir="true").status_code == 200

    def test_consulta_e_exclusao_da_previa(self, isolated_dirs: tuple[Path, Path]) -> None:
        """GET devolve quem enviou; DELETE apaga; depois os dois dão 404."""
        client = TestClient(app)
        params = {"siconfi": "2507507EX", "competencia": "2025-11"}
        assert client.get("/api/previa", params=params).status_code == 404
        assert self._enviar(client).status_code == 200

        previa = client.get("/api/previa", params=params)
        assert previa.status_code == 200
        assert previa.json()["enviado_por"] == "test-user"

        assert client.delete("/api/previa", params=params).status_code == 204
        assert client.get("/api/previa", params=params).status_code == 404
        assert client.delete("/api/previa", params=params).status_code == 404
        assert client.get("/api/competencias").json() == []
        assert self._enviar(client).status_code == 200  # apagada não pede confirmação


def test_historico_de_envios_registra_envio_substituicao_e_exclusao(
    isolated_dirs: tuple[Path, Path],
) -> None:
    """GET /api/envios lista as três ações do mês, mais recente primeiro."""
    client = TestClient(app)
    csv = {"file": ("msc.csv", _build_msc_csv_bytes(), "text/csv")}
    assert client.get("/api/envios", params={"siconfi": "2507507EX"}).json() == []
    assert client.post("/api/run", files=csv).status_code == 200
    csv = {"file": ("msc.csv", _build_msc_csv_bytes(), "text/csv")}
    assert client.post("/api/run", files=csv, data={"substituir": "true"}).status_code == 200
    params = {"siconfi": "2507507EX", "competencia": "2025-11"}
    assert client.delete("/api/previa", params=params).status_code == 204

    envios = client.get("/api/envios", params={"siconfi": "2507507EX"}).json()
    assert [e["acao"] for e in envios] == ["exclusao", "substituicao", "envio"]
    assert {e["usuario"] for e in envios} == {"test-user"}
    assert all(e["competencia"] == "2025-11" and e["origem"] == "previa" for e in envios)


def test_homologada_busca_roda_regras_e_guarda_separada_da_previa(
    isolated_dirs: tuple[Path, Path], monkeypatch: pytest.MonkeyPatch
) -> None:
    """POST /api/homologada roda o motor na origem homologada; GET mostra quem buscou."""
    from app.api.routes import homologada as homologada_module

    from ranking_msc.io.reader_msc import read_msc_csv

    raw = read_msc_csv(io.BytesIO(_build_msc_csv_bytes()))
    monkeypatch.setattr(homologada_module, "buscar_msc_homologada", lambda *a, **k: raw)
    monkeypatch.setattr(homologada_module, "absolute_snapshots_dir", lambda: isolated_dirs[0])
    monkeypatch.setattr(homologada_module, "absolute_reports_dir", lambda: isolated_dirs[1])
    client = TestClient(app)
    params = {"siconfi": "2507507EX", "competencia": "2025-11"}
    assert client.get("/api/homologada", params=params).status_code == 404

    resposta = client.post("/api/homologada", params=params)
    assert resposta.status_code == 200, resposta.text
    assert resposta.json()["competencia"] == "2025-11"

    assert client.get("/api/homologada", params=params).json()["enviado_por"] == "test-user"
    assert client.get("/api/previa", params=params).status_code == 404  # prévia intacta
    assert client.get("/api/competencias").json() == []  # lista de prévias não mistura
    envios = client.get("/api/envios", params={"siconfi": "2507507EX"}).json()
    assert [(e["acao"], e["origem"]) for e in envios] == [("busca", "homologada")]
    snap = isolated_dirs[0] / "2507507EX" / "homologada" / "2025-11" / "resultado_regras.parquet"
    assert snap.exists()
    resumo = client.get("/api/summary", params=params | {"origem": "homologada"})
    assert resumo.status_code == 200
    assert resumo.json()["total_pendencias"] == resposta.json()["total_pendencias"]
    assert client.get("/api/summary", params=params).status_code == 404  # sem prévia


def test_homologada_nao_entregue_retorna_404(
    isolated_dirs: tuple[Path, Path], monkeypatch: pytest.MonkeyPatch
) -> None:
    """Siconfi sem a matriz do mês → 404 com a mensagem."""
    from app.api.routes import homologada as homologada_module

    from ranking_msc.siconfi.msc import MatrizNaoEntregueError

    def falha(*_a: object, **_k: object) -> None:
        raise MatrizNaoEntregueError("ainda não tem matriz homologada de 2026-10")

    monkeypatch.setattr(homologada_module, "buscar_msc_homologada", falha)
    resposta = TestClient(app).post(
        "/api/homologada", params={"siconfi": "2507507EX", "competencia": "2026-10"}
    )
    assert resposta.status_code == 404
    assert "2026-10" in resposta.json()["detail"]


def test_dispensar_pendencia_marca_lista_e_gera_score_ajustado(
    isolated_dirs: tuple[Path, Path],
) -> None:
    """Dispensa regra + conta: pendência marcada, score ajustado no resumo, desfazer volta."""
    client = TestClient(app)
    assert client.post(
        "/api/run", files={"file": ("msc.csv", _build_msc_csv_bytes(), "text/csv")}
    ).status_code == 200
    params = {"siconfi": "2507507EX", "competencia": "2025-11"}
    pagina = client.get("/api/pendencias", params=params | {"limit": 1000}).json()
    assert pagina["total"] > 0 and not any(p["dispensada"] for p in pagina["items"])
    alvo = pagina["items"][0]
    mesmas = sum(
        1 for p in pagina["items"]
        if (p["regra_id"], p["conta_contabil"]) == (alvo["regra_id"], alvo["conta_contabil"])
    )

    assert client.post("/api/dispensadas", json={
        "regra_id": alvo["regra_id"], "conta_contabil": alvo["conta_contabil"], "motivo": "  ",
    }).status_code == 422
    assert client.post("/api/dispensadas", json={
        "regra_id": alvo["regra_id"], "conta_contabil": alvo["conta_contabil"],
        "motivo": "conta encerrada em 2024",
    }).status_code == 204

    lista = client.get("/api/dispensadas").json()
    assert [(d["regra_id"], d["usuario"]) for d in lista] == [(alvo["regra_id"], "test-user")]
    marcadas = client.get("/api/pendencias", params=params | {"limit": 1000}).json()
    assert sum(p["dispensada"] for p in marcadas["items"]) == mesmas
    ocultas = client.get(
        "/api/pendencias", params=params | {"limit": 1000, "ocultar_dispensadas": "true"}
    ).json()
    assert ocultas["total"] == pagina["total"] - mesmas

    resumo = client.get("/api/summary", params=params).json()
    assert resumo["total_dispensadas"] == mesmas
    assert resumo["total_pendencias"] == pagina["total"]  # o oficial não muda
    assert resumo["score_ajustado"]["pontuacao"] >= resumo["score"]["pontuacao"]

    desfazer = {"regra_id": alvo["regra_id"], "conta_contabil": alvo["conta_contabil"]}
    assert client.delete("/api/dispensadas", params=desfazer).status_code == 204
    assert client.delete("/api/dispensadas", params=desfazer).status_code == 404
    assert client.get("/api/summary", params=params).json()["score_ajustado"] is None


def test_pendencias_trazem_codigo_e_dimensao_oficiais(isolated_dirs: tuple[Path, Path]) -> None:
    """Cada pendência vem com as verificações oficiais da regra (de-para F7-02)."""
    from ranking_msc.io.ref_loader import load_verificacoes_por_regra

    client = TestClient(app)
    assert client.post(
        "/api/run", files={"file": ("msc.csv", _build_msc_csv_bytes(), "text/csv")}
    ).status_code == 200
    itens = client.get(
        "/api/pendencias",
        params={"siconfi": "2507507EX", "competencia": "2025-11", "limit": 1000},
    ).json()["items"]
    mapa = load_verificacoes_por_regra("ref")
    assert itens
    for p in itens:
        esperado = [{"codigo": c, "dimensao": d} for c, d in mapa.get(p["regra_id"], [])]
        assert p["verificacoes_oficiais"] == esperado


def test_balancete_soma_ics_por_conta_e_totaliza_classe_e_grupo(
    isolated_dirs: tuple[Path, Path],
) -> None:
    """Uma linha por conta com título; totais de classe = soma das contas da classe."""
    client = TestClient(app)
    params = {"siconfi": "2507507EX", "competencia": "2025-11"}
    assert client.get("/api/balancete", params=params).status_code == 404
    assert client.post(
        "/api/run", files={"file": ("msc.csv", _build_msc_csv_bytes(), "text/csv")}
    ).status_code == 200

    b = client.get("/api/balancete", params=params).json()
    pendencias = client.get(
        "/api/pendencias", params={**params, "limit": 1000}
    ).json()["items"]
    contas = b["contas"]
    assert contas and len({c["conta_contabil"] for c in contas}) == len(contas)
    assert all(c["nivel"] == "conta" and c["titulo"] for c in contas)
    for total in b["totais"]:
        digitos = 1 if total["nivel"] == "classe" else 2
        prefixo = total["conta_contabil"][:digitos]
        membros = [c for c in contas if c["conta_contabil"].startswith(prefixo)]
        assert total["saldo_final"] == pytest.approx(sum(c["saldo_final"] for c in membros))
        assert total["debito"] == pytest.approx(sum(c["debito"] for c in membros))
        # O total conta também pendências na conta do grupo (ex.: 331000000), sem linha própria.
        assert total["pendencias"] == sum(
            1 for p in pendencias if (p["conta_contabil"] or "").startswith(prefixo)
        )
        assert total["pendencias"] >= sum(c["pendencias"] for c in membros)
    assert {t["nivel"] for t in b["totais"]} == {"classe", "grupo"}
    pend_total = client.get("/api/summary", params=params).json()["total_pendencias"]
    assert sum(c["pendencias"] for c in contas) <= pend_total  # globais não têm conta


def test_historico_score_lista_mes_com_previa_e_continua_apos_apagar(
    isolated_dirs: tuple[Path, Path],
) -> None:
    """Cada envio grava o score; apagar a prévia não tira o mês do histórico."""
    client = TestClient(app)
    assert client.get("/api/historico-score", params={"siconfi": "2507507EX"}).json() == []
    assert client.post(
        "/api/run", files={"file": ("msc.csv", _build_msc_csv_bytes(), "text/csv")}
    ).status_code == 200
    score = client.get(
        "/api/summary", params={"siconfi": "2507507EX", "competencia": "2025-11"}
    ).json()["score"]
    assert client.delete(
        "/api/previa", params={"siconfi": "2507507EX", "competencia": "2025-11"}
    ).status_code == 204

    meses = client.get("/api/historico-score", params={"siconfi": "2507507EX"}).json()
    assert [m["competencia"] for m in meses] == ["2025-11"]
    assert meses[0]["homologada"] is None
    assert meses[0]["previa"]["pontuacao"] == pytest.approx(score["pontuacao"])
    assert meses[0]["previa"]["banda"] == score["banda"]


def test_api_capag_estima_com_os_tres_dezembros(
    isolated_dirs: tuple[Path, Path], monkeypatch: pytest.MonkeyPatch
) -> None:
    """A rota junta os três dezembros e devolve indicadores, nota e nota com ICF A."""
    apuracoes = apuracoes_jp()
    monkeypatch.setattr(capag_routes, "_APURACOES", {(2507507, a): v for a, v in apuracoes.items()})
    resp = TestClient(app).get("/api/capag", params={"siconfi": "2507507EX", "ano": 2025})
    assert resp.status_code == 200
    body = resp.json()
    assert [i["nota"] for i in body["indicadores"]] == ["A", "B", "B"]
    assert (body["nota"], body["nota_se_icf_a"]) == ("B", "B+")


def test_api_capag_sem_dezembro_no_siconfi_da_404(
    isolated_dirs: tuple[Path, Path], monkeypatch: pytest.MonkeyPatch
) -> None:
    """Siconfi sem a matriz de um dos dezembros → 404 com o ano."""
    monkeypatch.setattr(capag_routes, "_APURACOES", {})
    monkeypatch.setattr(capag_routes, "buscar_itens_msc", lambda *_a, **_k: [])
    resp = TestClient(app).get("/api/capag", params={"siconfi": "2507507EX", "ano": 2025})
    assert resp.status_code == 404 and "2023" in resp.json()["detail"]


def test_run_pipeline_e_sincrona_para_nao_travar_o_event_loop() -> None:
    """/api/run roda em thread: como async, o motor travava o /api/health no Render."""
    import inspect

    from app.api.routes.run import run_pipeline

    assert not inspect.iscoroutinefunction(run_pipeline)
