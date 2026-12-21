"""Downloader dos XLSX anuais da SSP-SP com detecção de mudanças.

O downloader grava apenas metadados/hashes em ``data/estado.json`` e mantém
os arquivos brutos em cache local ignorado pelo Git. Nenhum XLSX bruto é
versionado ou publicado em Releases.
"""

from __future__ import annotations

import hashlib
import json
import shutil
import time
import urllib.error
import urllib.request
from collections.abc import Callable, Iterable
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Protocol

from datacrime.config import ESTADO_PATH, RAW_DATA_DIR, SSP_XLSX_URL_TEMPLATE

STATE_VERSION = 1
DEFAULT_TIMEOUT = 30
DEFAULT_RETRIES = 3
DEFAULT_BACKOFF = 0.5
TRANSIENT_HTTP_CODES = {429, 500, 502, 503, 504}


class TransientHttpError(RuntimeError):
    """Erro temporário de rede/servidor que pode ser repetido."""


@dataclass(frozen=True)
class RemoteMetadata:
    etag: str | None
    last_modified: str | None
    content_length: int | None


@dataclass(frozen=True)
class DownloadOutcome:
    ano: int
    status: str  # "downloaded" | "unchanged" | "manual_review"
    url: str
    path: Path | None = None
    sha256: str | None = None
    etag: str | None = None
    last_modified: str | None = None
    tamanho: int | None = None


class HttpClient(Protocol):
    def head(self, url: str) -> RemoteMetadata: ...

    def download(self, url: str, destination: Path) -> None: ...


class UrllibHttpClient:
    """Cliente HTTP baseado na stdlib, com timeout explícito."""

    def __init__(self, timeout: float = DEFAULT_TIMEOUT) -> None:
        self.timeout = timeout

    def _open(self, request: urllib.request.Request):
        try:
            return urllib.request.urlopen(request, timeout=self.timeout)  # noqa: S310
        except urllib.error.HTTPError as exc:
            if exc.code in TRANSIENT_HTTP_CODES:
                raise TransientHttpError(f"HTTP {exc.code} para {request.full_url}") from exc
            raise
        except (urllib.error.URLError, TimeoutError, ConnectionError) as exc:
            raise TransientHttpError(str(exc)) from exc

    def head(self, url: str) -> RemoteMetadata:
        request = urllib.request.Request(
            url,
            method="HEAD",
            headers={"User-Agent": "datacrime-pipeline/0.1"},
        )
        with self._open(request) as response:
            headers = response.headers
            raw_length = headers.get("Content-Length")
            try:
                content_length = int(raw_length) if raw_length is not None else None
            except ValueError:
                content_length = None
            return RemoteMetadata(
                etag=headers.get("ETag"),
                last_modified=headers.get("Last-Modified"),
                content_length=content_length,
            )

    def download(self, url: str, destination: Path) -> None:
        destination.parent.mkdir(parents=True, exist_ok=True)
        partial = destination.with_suffix(destination.suffix + ".part")
        request = urllib.request.Request(
            url,
            headers={"User-Agent": "datacrime-pipeline/0.1"},
        )
        try:
            with self._open(request) as response, partial.open("wb") as output:
                shutil.copyfileobj(response, output)
            partial.replace(destination)
        except BaseException:
            partial.unlink(missing_ok=True)
            raise


def utc_now_iso(now: datetime | None = None) -> str:
    value = now or datetime.now(UTC)
    if value.tzinfo is None:
        value = value.replace(tzinfo=UTC)
    return value.astimezone(UTC).replace(microsecond=0).isoformat().replace("+00:00", "Z")


def empty_state() -> dict:
    return {
        "versao": STATE_VERSION,
        "atualizadoEm": None,
        "arquivos": {},
        "revisoesPendentes": {},
    }


def load_state(path: Path = ESTADO_PATH) -> dict:
    if not path.is_file():
        return empty_state()
    data = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(data, dict):
        raise ValueError(f"estado inválido em {path}")
    if data.get("versao") != STATE_VERSION:
        raise ValueError(f"versão de estado não suportada: {data.get('versao')!r}")
    data.setdefault("arquivos", {})
    data.setdefault("revisoesPendentes", {})
    return data


def save_state(path: Path, state: dict, now: datetime | None = None) -> None:
    state = dict(state)
    state["versao"] = STATE_VERSION
    state["atualizadoEm"] = utc_now_iso(now)
    payload = json.dumps(state, ensure_ascii=False, indent=2, sort_keys=False) + "\n"
    path.parent.mkdir(parents=True, exist_ok=True)
    partial = path.with_suffix(path.suffix + ".tmp")
    partial.write_text(payload, encoding="utf-8")
    partial.replace(path)


def metadata_unchanged(entry: dict, remote: RemoteMetadata) -> bool:
    checks: list[bool] = []
    if entry.get("etag") and remote.etag:
        checks.append(entry["etag"] == remote.etag)
    if entry.get("lastModified") and remote.last_modified:
        checks.append(entry["lastModified"] == remote.last_modified)
    if not checks:
        return False
    return all(checks)


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _with_retries(
    operation: Callable[[], object],
    *,
    retries: int,
    delay: float,
    sleep: Callable[[float], None],
):
    last_error: Exception | None = None
    for attempt in range(1, max(retries, 1) + 1):
        try:
            return operation()
        except (TransientHttpError, TimeoutError, ConnectionError, urllib.error.URLError) as exc:
            last_error = exc
            if attempt >= retries:
                break
            sleep(delay * (2 ** (attempt - 1)))
    assert last_error is not None
    raise last_error


def download_year(
    ano: int,
    state: dict,
    client: HttpClient,
    *,
    cache_dir: Path = RAW_DATA_DIR,
    current_year: int | None = None,
    force: bool = False,
    allow_historical_change: bool = False,
    now: datetime | None = None,
    retries: int = DEFAULT_RETRIES,
    retry_delay: float = DEFAULT_BACKOFF,
    sleep: Callable[[float], None] = time.sleep,
    url_template: str = SSP_XLSX_URL_TEMPLATE,
) -> DownloadOutcome:
    """Baixa um ano se necessário e atualiza ``state`` em memória."""
    if ano < 1900 or ano > 9999:
        raise ValueError(f"ano inválido: {ano}")
    state.setdefault("arquivos", {})
    state.setdefault("revisoesPendentes", {})
    current = current_year if current_year is not None else (now or datetime.now(UTC)).year
    url = url_template.format(ano=ano)
    remote = _with_retries(
        lambda: client.head(url), retries=retries, delay=retry_delay, sleep=sleep
    )

    key = str(ano)
    existing = state["arquivos"].get(key)
    if existing and metadata_unchanged(existing, remote) and not force:
        return DownloadOutcome(
            ano=ano,
            status="unchanged",
            url=url,
            etag=remote.etag,
            last_modified=remote.last_modified,
            tamanho=remote.content_length,
        )

    changed = existing is not None and not metadata_unchanged(existing, remote)
    if changed and ano < current and not allow_historical_change:
        state["revisoesPendentes"][key] = {
            "url": url,
            "etag": remote.etag,
            "lastModified": remote.last_modified,
            "tamanho": remote.content_length,
            "detectadoEm": utc_now_iso(now),
        }
        return DownloadOutcome(
            ano=ano,
            status="manual_review",
            url=url,
            etag=remote.etag,
            last_modified=remote.last_modified,
            tamanho=remote.content_length,
        )

    destination = cache_dir / f"SPDadosCriminais_{ano}.xlsx"
    _with_retries(
        lambda: client.download(url, destination),
        retries=retries,
        delay=retry_delay,
        sleep=sleep,
    )
    if not destination.is_file():
        raise RuntimeError(f"download não gerou arquivo: {destination}")
    size = destination.stat().st_size
    if remote.content_length is not None and size != remote.content_length:
        destination.unlink(missing_ok=True)
        raise RuntimeError(
            f"tamanho divergente para {ano}: esperado {remote.content_length}, obtido {size}"
        )
    digest = sha256_file(destination)
    state["arquivos"][key] = {
        "url": url,
        "etag": remote.etag,
        "lastModified": remote.last_modified,
        "tamanho": size,
        "sha256": digest,
        "extraidoEm": utc_now_iso(now),
        "periodoCoberto": {
            "inicio": f"{ano}-01-01",
            "fim": f"{ano}-12-31",
        },
    }
    state["revisoesPendentes"].pop(key, None)
    return DownloadOutcome(
        ano=ano,
        status="downloaded",
        url=url,
        path=destination,
        sha256=digest,
        etag=remote.etag,
        last_modified=remote.last_modified,
        tamanho=size,
    )


def run_downloads(
    years: Iterable[int],
    state: dict,
    client: HttpClient,
    *,
    state_path: Path = ESTADO_PATH,
    cache_dir: Path = RAW_DATA_DIR,
    current_year: int | None = None,
    force: bool = False,
    allow_historical_change: bool = False,
    now: datetime | None = None,
    retries: int = DEFAULT_RETRIES,
    retry_delay: float = DEFAULT_BACKOFF,
    sleep: Callable[[float], None] = time.sleep,
    url_template: str = SSP_XLSX_URL_TEMPLATE,
) -> list[DownloadOutcome]:
    outcomes: list[DownloadOutcome] = []
    for ano in sorted(set(years)):
        outcomes.append(
            download_year(
                ano,
                state,
                client,
                cache_dir=cache_dir,
                current_year=current_year,
                force=force,
                allow_historical_change=allow_historical_change,
                now=now,
                retries=retries,
                retry_delay=retry_delay,
                sleep=sleep,
                url_template=url_template,
            )
        )
    save_state(state_path, state, now=now)
    return outcomes
