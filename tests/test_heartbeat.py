"""Testes do heartbeat mínimo do pipeline."""

from __future__ import annotations

import json
from datetime import UTC, datetime
from pathlib import Path

from datacrime.cli import main
from datacrime.heartbeat import build_heartbeat, write_heartbeat

NOW = datetime(2026, 12, 21, 12, 0, tzinfo=UTC)


def test_build_heartbeat_campos() -> None:
    heartbeat = build_heartbeat(
        data_extracao="2026-12-16",
        ultimo_dia_disponivel="2026-10-31",
        now=NOW,
    )
    assert heartbeat == {
        "versao": 1,
        "atualizadoEm": "2026-12-21T12:00:00Z",
        "status": "ok",
        "dataExtracao": "2026-12-16",
        "ultimoDiaDisponivel": "2026-10-31",
    }


def test_write_heartbeat_le_indice(tmp_path: Path) -> None:
    index = tmp_path / "indice.json"
    index.write_text(
        json.dumps(
            {
                "dataExtracao": "2026-12-16",
                "cobertura": {"ultimoDiaDisponivel": "2026-10-31"},
            }
        ),
        encoding="utf-8",
    )
    output = tmp_path / "heartbeat.json"
    heartbeat = write_heartbeat(index_path=index, output_path=output, now=NOW)
    assert heartbeat["status"] == "ok"
    assert heartbeat["ultimoDiaDisponivel"] == "2026-10-31"
    assert json.loads(output.read_text(encoding="utf-8")) == heartbeat


def test_write_heartbeat_sem_indice(tmp_path: Path) -> None:
    output = tmp_path / "heartbeat.json"
    heartbeat = write_heartbeat(index_path=tmp_path / "ausente.json", output_path=output)
    assert heartbeat["status"] == "sem_dados"
    assert heartbeat["ultimoDiaDisponivel"] is None


def test_cli_heartbeat(tmp_path: Path) -> None:
    index = tmp_path / "indice.json"
    index.write_text(
        json.dumps(
            {
                "dataExtracao": "2026-12-16",
                "cobertura": {"ultimoDiaDisponivel": "2026-10-31"},
            }
        ),
        encoding="utf-8",
    )
    output = tmp_path / "heartbeat.json"
    assert main(["heartbeat", "--index", str(index), "--output", str(output)]) == 0
    assert output.is_file()
