"""
Testes do healthcheck e endpoints sentinela do FastAPI MCRA PMJP.

Garante que ``app.api.main`` importa o motor ranking_msc corretamente e
expõe os endpoints básicos antes que rotas de negócio sejam adicionadas.
"""

from __future__ import annotations

from pathlib import Path

import pytest
from app.api.main import app
from fastapi.testclient import TestClient

client = TestClient(app)


class TestHealthcheck:
    def test_health_retorna_200_com_status_ok(self) -> None:
        """GET /api/health responde 200 com payload mínimo esperado."""
        response = client.get("/api/health")
        assert response.status_code == 200
        body = response.json()
        assert body["status"] == "ok"
        assert "app_title" in body
        assert "rules_enabled" in body

    def test_health_reflete_motor_carregado(self) -> None:
        """rules_enabled vem do settings real e deve ser numérico ≥ 0."""
        response = client.get("/api/health")
        body = response.json()
        rules_enabled = int(body["rules_enabled"])
        assert rules_enabled >= 0


    def test_health_sem_banco_informa_sem_banco(self) -> None:
        """Sem DATABASE_URL o health não tenta conectar."""
        assert client.get("/api/health").json()["db"] == "sem_banco"

    def test_health_com_banco_fora_responde_200_com_db_erro(
        self, monkeypatch: pytest.MonkeyPatch, tmp_path: Path
    ) -> None:
        """Banco fora não derruba o health: o Render não deve reiniciar a API por isso."""
        monkeypatch.setenv("DATABASE_URL", "postgresql://x:y@127.0.0.1:1/z")
        monkeypatch.setattr("ranking_msc.config.settings._load_users_from_db", lambda url: [])
        config = tmp_path / "settings.yaml"
        config.write_text("security:\n  secret_key: " + "d" * 64 + "\n", encoding="utf-8")
        monkeypatch.setenv("RANKING_MSC_CONFIG", str(config))
        response = client.get("/api/health")
        assert response.status_code == 200
        assert response.json()["db"] == "erro"

    def test_health_com_banco_ok(
        self, pg_url: str, monkeypatch: pytest.MonkeyPatch, tmp_path: Path
    ) -> None:
        """Banco no ar e tabela usuarios vazia: config aceita (setup pendente) e db ok."""
        monkeypatch.setenv("DATABASE_URL", pg_url)
        config = tmp_path / "settings.yaml"
        config.write_text("security:\n  secret_key: " + "d" * 64 + "\n", encoding="utf-8")
        monkeypatch.setenv("RANKING_MSC_CONFIG", str(config))
        response = client.get("/api/health")
        assert response.status_code == 200
        assert response.json()["db"] == "ok"


class TestApiRoot:
    def test_api_root_retorna_servico_e_versao(self) -> None:
        """GET /api/ identifica o serviço (sentinel para o front)."""
        response = client.get("/api/")
        assert response.status_code == 200
        body = response.json()
        assert body["service"] == "mcra-pmjp"
        assert body["version"]
