"""Heartbeat mínimo de execução bem-sucedida do pipeline."""

from __future__ import annotations

import json
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from datacrime.config import HEARTBEAT_PATH, INDICE_PATH
from datacrime.downloader import utc_now_iso

HEARTBEAT_VERSION = 1


def build_heartbeat(
    *,
    data_extracao: str | None = None,
    ultimo_dia_disponivel: str | None = None,
    status: str = "ok",
    now: datetime | None = None,
) -> dict[str, Any]:
    return {
        "versao": HEARTBEAT_VERSION,
        "atualizadoEm": utc_now_iso(now),
        "status": status,
        "dataExtracao": data_extracao,
        "ultimoDiaDisponivel": ultimo_dia_disponivel,
    }


def write_heartbeat(
    *,
    index_path: Path = INDICE_PATH,
    output_path: Path = HEARTBEAT_PATH,
    status: str = "ok",
    now: datetime | None = None,
) -> dict[str, Any]:
    data_extracao = None
    ultimo_dia = None
    if index_path.is_file():
        indice = json.loads(index_path.read_text(encoding="utf-8"))
        if isinstance(indice, dict):
            data_extracao = indice.get("dataExtracao")
            ultimo_dia = (indice.get("cobertura") or {}).get("ultimoDiaDisponivel")
    else:
        status = "sem_dados" if status == "ok" else status
    heartbeat = build_heartbeat(
        data_extracao=data_extracao,
        ultimo_dia_disponivel=ultimo_dia,
        status=status,
        now=now,
    )
    output_path.parent.mkdir(parents=True, exist_ok=True)
    temporal = output_path.with_suffix(output_path.suffix + ".tmp")
    temporal.write_text(
        json.dumps(heartbeat, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    temporal.replace(output_path)
    return heartbeat


def heartbeat_now() -> str:
    return utc_now_iso(datetime.now(UTC))
