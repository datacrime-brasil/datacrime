"""Testes do downloader com respostas HTTP simuladas."""

from __future__ import annotations

import hashlib
from datetime import UTC, datetime
from pathlib import Path

import pytest

from datacrime.downloader import (
    DownloadOutcome,
    RemoteMetadata,
    TransientHttpError,
    download_year,
    empty_state,
    load_state,
    metadata_unchanged,
    run_downloads,
    save_state,
    sha256_file,
)

URL_TEMPLATE = "https://example.invalid/SPDadosCriminais_{ano}.xlsx"


class FakeClient:
    def __init__(self) -> None:
        self.remote: dict[int, tuple[RemoteMetadata, bytes]] = {}
        self.head_calls: list[str] = []
        self.download_calls: list[str] = []
        self.head_failures: dict[int, int] = {}
        self.download_failures: dict[int, int] = {}

    def set_year(
        self,
        ano: int,
        content: bytes,
        *,
        etag: str = '"etag-1"',
        last_modified: str = "Tue, 30 Jun 2026 13:29:04 GMT",
        content_length: int | None = None,
    ) -> None:
        self.remote[ano] = (
            RemoteMetadata(
                etag=etag,
                last_modified=last_modified,
                content_length=len(content) if content_length is None else content_length,
            ),
            content,
        )

    @staticmethod
    def _year(url: str) -> int:
        return int(url.rsplit("_", 1)[1].split(".")[0])

    def head(self, url: str) -> RemoteMetadata:
        self.head_calls.append(url)
        ano = self._year(url)
        remaining = self.head_failures.get(ano, 0)
        if remaining:
            self.head_failures[ano] = remaining - 1
            raise TransientHttpError("falha simulada")
        return self.remote[ano][0]

    def download(self, url: str, destination: Path) -> None:
        self.download_calls.append(url)
        ano = self._year(url)
        remaining = self.download_failures.get(ano, 0)
        if remaining:
            self.download_failures[ano] = remaining - 1
            raise TransientHttpError("falha simulada")
        destination.parent.mkdir(parents=True, exist_ok=True)
        destination.write_bytes(self.remote[ano][1])


NOW = datetime(2026, 12, 21, 12, 0, tzinfo=UTC)


def test_primeiro_download_registra_metadados_e_hash(tmp_path: Path) -> None:
    client = FakeClient()
    content = b"xlsx-sintetico-2022"
    client.set_year(2022, content)
    state = empty_state()
    state_path = tmp_path / "estado.json"
    cache = tmp_path / "cache"

    outcomes = run_downloads(
        [2022],
        state,
        client,
        state_path=state_path,
        cache_dir=cache,
        current_year=2026,
        now=NOW,
        url_template=URL_TEMPLATE,
    )

    assert len(outcomes) == 1
    outcome = outcomes[0]
    assert outcome.status == "downloaded"
    assert outcome.path == cache / "SPDadosCriminais_2022.xlsx"
    assert outcome.path.read_bytes() == content
    assert outcome.sha256 == hashlib.sha256(content).hexdigest()

    saved = load_state(state_path)
    entry = saved["arquivos"]["2022"]
    assert entry["url"] == URL_TEMPLATE.format(ano=2022)
    assert entry["etag"] == '"etag-1"'
    assert entry["lastModified"] == "Tue, 30 Jun 2026 13:29:04 GMT"
    assert entry["tamanho"] == len(content)
    assert entry["sha256"] == sha256_file(outcome.path)
    assert entry["extraidoEm"] == "2026-12-21T12:00:00Z"
    assert entry["periodoCoberto"] == {"inicio": "2022-01-01", "fim": "2022-12-31"}
    assert saved["revisoesPendentes"] == {}


def test_ano_inalterado_nao_e_baixado_novamente(tmp_path: Path) -> None:
    client = FakeClient()
    client.set_year(2022, b"conteudo")
    state = empty_state()
    state_path = tmp_path / "estado.json"
    cache = tmp_path / "cache"
    kwargs = dict(
        state_path=state_path,
        cache_dir=cache,
        current_year=2026,
        now=NOW,
        url_template=URL_TEMPLATE,
    )

    first = run_downloads([2022], state, client, **kwargs)
    assert first[0].status == "downloaded"
    assert len(client.download_calls) == 1

    second = run_downloads([2022], state, client, **kwargs)
    assert second[0].status == "unchanged"
    assert len(client.download_calls) == 1
    assert len(client.head_calls) == 2


def test_ano_corrente_alterado_e_baixado_novamente(tmp_path: Path) -> None:
    client = FakeClient()
    state = empty_state()
    kwargs = dict(
        state_path=tmp_path / "estado.json",
        cache_dir=tmp_path / "cache",
        current_year=2026,
        now=NOW,
        url_template=URL_TEMPLATE,
    )
    client.set_year(2026, b"v1", etag='"etag-v1"')
    first = run_downloads([2026], state, client, **kwargs)
    assert first[0].status == "downloaded"

    client.set_year(2026, b"v2-conteudo", etag='"etag-v2"')
    second = run_downloads([2026], state, client, **kwargs)
    assert second[0].status == "downloaded"
    assert second[0].sha256 == hashlib.sha256(b"v2-conteudo").hexdigest()
    assert len(client.download_calls) == 2


def test_ano_historico_alterado_exige_revisao_manual(tmp_path: Path) -> None:
    client = FakeClient()
    state = empty_state()
    state_path = tmp_path / "estado.json"
    kwargs = dict(
        state_path=state_path,
        cache_dir=tmp_path / "cache",
        current_year=2026,
        now=NOW,
        url_template=URL_TEMPLATE,
    )
    client.set_year(2022, b"original", etag='"etag-1"')
    run_downloads([2022], state, client, **kwargs)
    original_entry = dict(state["arquivos"]["2022"])

    client.set_year(2022, b"alterado", etag='"etag-2"')
    outcomes = run_downloads([2022], state, client, **kwargs)
    assert outcomes[0].status == "manual_review"
    assert len(client.download_calls) == 1
    assert state["arquivos"]["2022"] == original_entry
    saved = load_state(state_path)
    assert saved["revisoesPendentes"]["2022"]["etag"] == '"etag-2"'

    allowed = run_downloads(
        [2022],
        state,
        client,
        **{**kwargs, "allow_historical_change": True},
    )
    assert allowed[0].status == "downloaded"
    assert state["arquivos"]["2022"]["etag"] == '"etag-2"'
    assert "2022" not in state["revisoesPendentes"]


def test_retry_em_erro_temporario(tmp_path: Path) -> None:
    client = FakeClient()
    client.set_year(2022, b"ok")
    client.head_failures[2022] = 2
    client.download_failures[2022] = 1
    sleeps: list[float] = []
    outcome = download_year(
        2022,
        empty_state(),
        client,
        cache_dir=tmp_path / "cache",
        current_year=2026,
        retries=3,
        retry_delay=0.5,
        sleep=sleeps.append,
        now=NOW,
        url_template=URL_TEMPLATE,
    )
    assert outcome.status == "downloaded"
    assert sleeps == [0.5, 1.0, 0.5]


def test_download_falha_quando_tamanho_diverge(tmp_path: Path) -> None:
    client = FakeClient()
    client.set_year(2022, b"curto", content_length=999)
    state = empty_state()
    with pytest.raises(RuntimeError, match="tamanho divergente"):
        download_year(
            2022,
            state,
            client,
            cache_dir=tmp_path / "cache",
            current_year=2026,
            now=NOW,
            url_template=URL_TEMPLATE,
        )
    assert not (tmp_path / "cache" / "SPDadosCriminais_2022.xlsx").exists()
    assert "2022" not in state["arquivos"]


def test_metadata_unchanged_exige_campos_comparaveis() -> None:
    remote = RemoteMetadata(etag='"abc"', last_modified=None, content_length=10)
    assert metadata_unchanged({"etag": '"abc"'}, remote) is True
    assert metadata_unchanged({"etag": '"outro"'}, remote) is False
    assert metadata_unchanged({}, remote) is False
    remote_sem_meta = RemoteMetadata(etag=None, last_modified=None, content_length=10)
    assert metadata_unchanged({"etag": '"abc"'}, remote_sem_meta) is False


def test_load_state_inexistente_e_empty(tmp_path: Path) -> None:
    assert load_state(tmp_path / "nao-existe.json") == empty_state()


def test_save_state_atualiza_timestamp(tmp_path: Path) -> None:
    path = tmp_path / "estado.json"
    save_state(path, empty_state(), now=NOW)
    saved = load_state(path)
    assert saved["atualizadoEm"] == "2026-12-21T12:00:00Z"


def test_estado_versionado_tem_metadados_dos_cinco_anos() -> None:
    from datacrime.config import ESTADO_PATH

    state = load_state(ESTADO_PATH)
    assert set(state["arquivos"]) == {"2022", "2023", "2024", "2025", "2026"}
    for entry in state["arquivos"].values():
        assert entry["url"].startswith("https://www.ssp.sp.gov.br/")
        assert entry["etag"].startswith('"')
        assert entry["lastModified"]
        assert entry["tamanho"] > 0
        assert len(entry["sha256"]) == 64
        assert entry["extraidoEm"].endswith("Z")
        assert set(entry["periodoCoberto"]) == {"inicio", "fim"}
    assert state["revisoesPendentes"] == {}


def test_run_downloads_explicita_tipos_de_outcome(tmp_path: Path) -> None:
    client = FakeClient()
    client.set_year(2023, b"a")
    outcomes: list[DownloadOutcome] = run_downloads(
        [2023],
        empty_state(),
        client,
        state_path=tmp_path / "estado.json",
        cache_dir=tmp_path / "cache",
        current_year=2026,
        now=NOW,
        url_template=URL_TEMPLATE,
    )
    assert [o.status for o in outcomes] == ["downloaded"]
