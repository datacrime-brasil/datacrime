"""Testes das validações de esquema, anomalias e notificação (#14)."""

from __future__ import annotations

import copy
import json
from datetime import date
from pathlib import Path

import polars as pl
import pytest
from shapely.geometry.base import BaseGeometry

from datacrime.etl import ETLResult, run_etl
from datacrime.notifications import (
    ANOMALY_MARKER,
    build_anomaly_issue,
    ensure_anomaly_issue,
)
from datacrime.reference import ReferenceData
from datacrime.validations import (
    Anomaly,
    SchemaValidationError,
    ValidationReport,
    build_report,
    detect_anomalies,
    extract_historical_reviews,
    load_baseline,
    validate_raw_schema,
)

DATA_EXTRACAO = date(2026, 12, 16)


@pytest.fixture(scope="module")
def etl_result(
    frame_2022: pl.DataFrame,
    frame_2026: pl.DataFrame,
    references: ReferenceData,
    polygon: BaseGeometry,
) -> ETLResult:
    return run_etl(
        {2022: frame_2022, 2026: frame_2026},
        data_extracao=DATA_EXTRACAO,
        references=references,
        polygon=polygon,
    )


def _baseline_base() -> dict:
    return {
        "dataExtracao": "2026-12-09",
        "cobertura": {"fim": "2026-10-31"},
        "qualidadePorArquivo": {
            "2022": {
                "linhasSaoCarlos": 33,
                "registrosSemCoordenadaValida": 1,
            },
            "2026": {
                "linhasSaoCarlos": 9,
                "registrosSemCoordenadaValida": 2,
            },
        },
    }


def test_schema_coluna_obrigatoria_ausente(frame_2022: pl.DataFrame) -> None:
    frame = frame_2022.drop("NATUREZA_APURADA")
    anomalias = validate_raw_schema(frame, 2022)
    assert any(a.codigo == "esquema_colunas" and a.severidade == "critica" for a in anomalias)
    with pytest.raises(SchemaValidationError):
        run_etl({2022: frame}, data_extracao=DATA_EXTRACAO)


def test_schema_coluna_desconhecida_gera_aviso(frame_2022: pl.DataFrame) -> None:
    frame = frame_2022.with_columns(pl.lit("x").alias("COLUNA_NOVA"))
    anomalias = validate_raw_schema(frame, 2022)
    assert any(a.codigo == "colunas_desconhecidas" and a.severidade == "aviso" for a in anomalias)


def test_schema_tipo_data_invalido(frame_2022: pl.DataFrame) -> None:
    frame = frame_2022.with_columns(pl.lit("nao-e-data").alias("DATA_OCORRENCIA_BO"))
    anomalias = validate_raw_schema(frame, 2022)
    assert any(a.codigo == "esquema_tipo_data" and a.severidade == "critica" for a in anomalias)


def test_schema_tipo_coordenada_invalido(frame_2022: pl.DataFrame) -> None:
    frame = frame_2022.with_columns(pl.lit("abc").alias("LATITUDE"))
    anomalias = validate_raw_schema(frame, 2022)
    assert any(
        a.codigo == "esquema_tipo_coordenada" and a.severidade == "critica" for a in anomalias
    )


def test_schema_valores_obrigatorios_vazios(frame_2022: pl.DataFrame) -> None:
    frame = frame_2022.with_columns(pl.lit(None).alias("NATUREZA_APURADA"))
    anomalias = validate_raw_schema(frame, 2022)
    assert any(
        a.codigo == "valores_obrigatorios_ausentes" and a.severidade == "critica" for a in anomalias
    )


def test_sem_baseline_nao_gera_critica(etl_result: ETLResult) -> None:
    anomalias = detect_anomalies(etl_result, data_extracao=DATA_EXTRACAO, baseline=None)
    assert not [a for a in anomalias if a.severidade == "critica"]


def test_detecta_variacao_brusca_de_registros(etl_result: ETLResult) -> None:
    baseline = _baseline_base()
    baseline["qualidadePorArquivo"]["2022"]["linhasSaoCarlos"] = 100
    anomalias = detect_anomalies(etl_result, data_extracao=DATA_EXTRACAO, baseline=baseline)
    assert any(
        a.codigo == "variacao_brusca_registros" and a.severidade == "critica" for a in anomalias
    )
    assert any(a.metricas["ano"] == 2022 for a in anomalias)


def test_detecta_aumento_de_coordenadas_invalidas(etl_result: ETLResult) -> None:
    baseline = _baseline_base()
    baseline["qualidadePorArquivo"]["2026"]["linhasSaoCarlos"] = 100
    baseline["qualidadePorArquivo"]["2026"]["registrosSemCoordenadaValida"] = 0
    anomalias = detect_anomalies(etl_result, data_extracao=DATA_EXTRACAO, baseline=baseline)
    assert any(
        a.codigo == "aumento_coordenadas_invalidas" and a.severidade == "critica" for a in anomalias
    )


def test_detecta_ausencia_de_avanco_na_data_maxima(etl_result: ETLResult) -> None:
    baseline = _baseline_base()
    anomalias = detect_anomalies(etl_result, data_extracao=DATA_EXTRACAO, baseline=baseline)
    assert any(
        a.codigo == "sem_avanco_data_maxima" and a.severidade == "critica" for a in anomalias
    )
    # Se a extração anterior foi há menos de 7 dias, não bloqueia ainda.
    baseline_recente = copy.deepcopy(baseline)
    baseline_recente["dataExtracao"] = "2026-12-14"
    anomalias_recentes = detect_anomalies(
        etl_result, data_extracao=DATA_EXTRACAO, baseline=baseline_recente
    )
    assert not any(a.codigo == "sem_avanco_data_maxima" for a in anomalias_recentes)


def test_detecta_ano_historico_alterado(etl_result: ETLResult) -> None:
    anomalias = detect_anomalies(
        etl_result,
        data_extracao=DATA_EXTRACAO,
        revisoes_historicas=[2022],
    )
    assert any(
        a.codigo == "ano_historico_alterado" and a.metricas == {"ano": 2022} for a in anomalias
    )


def test_extrai_revisoes_historicas_do_estado() -> None:
    assert extract_historical_reviews({"revisoesPendentes": {"2022": {}, "x": {}}}) == [2022]
    assert extract_historical_reviews(None) == []


def test_build_report_bloqueia_quando_critica(etl_result: ETLResult) -> None:
    report = build_report(
        etl_result,
        data_extracao=DATA_EXTRACAO,
        baseline=_baseline_base(),
        revisoes_historicas=[2022],
    )
    assert report.bloqueado is True
    assert len(report.criticas) >= 2
    assert report.to_dict()["bloqueado"] is True


def test_load_baseline(tmp_path: Path) -> None:
    path = tmp_path / "indice.json"
    assert load_baseline(path) is None
    path.write_text(json.dumps(_baseline_base()), encoding="utf-8")
    loaded = load_baseline(path)
    assert loaded is not None
    assert loaded["cobertura"]["fim"] == "2026-10-31"


class FakeIssueClient:
    def __init__(self) -> None:
        self.open_issues: list[dict] = []
        self.created: list[dict] = []

    def find_open_issue(self, marker: str) -> dict | None:
        for issue in self.open_issues:
            if marker in issue.get("title", "") or marker in issue.get("body", ""):
                return issue
        return None

    def create_issue(self, title: str, body: str) -> dict:
        issue = {
            "number": len(self.created) + 1,
            "title": title,
            "body": body,
            "html_url": "https://example.invalid/issues/1",
        }
        self.created.append(issue)
        self.open_issues.append(issue)
        return issue


def test_abertura_de_issue_simulada_e_idempotente() -> None:
    report = ValidationReport(
        anomalias=[
            Anomaly(
                codigo="ano_historico_alterado",
                severidade="critica",
                mensagem="Arquivo do ano histórico 2022 mudou",
                metricas={"ano": 2022},
            )
        ]
    )
    client = FakeIssueClient()
    first = ensure_anomaly_issue(
        report, client, data_extracao="2026-12-21", workflow_url="https://example.invalid/run/1"
    )
    assert first["status"] == "criada"
    assert len(client.created) == 1
    criada = client.created[0]
    assert ANOMALY_MARKER in criada["title"]
    assert "ano_historico_alterado" in criada["body"]
    assert "microdados" in criada["body"]
    for proibido in ("LATITUDE", "LONGITUDE", "LOGRADOURO", "NUM_BO", "DATA_OCORRENCIA_BO"):
        assert proibido not in criada["body"]

    second = ensure_anomaly_issue(report, client)
    assert second["status"] == "existente"
    assert len(client.created) == 1


def test_sem_anomalia_critica_nao_abre_issue() -> None:
    report = ValidationReport(
        anomalias=[Anomaly(codigo="defasagem_data_maxima", severidade="aviso", mensagem="aviso")]
    )
    client = FakeIssueClient()
    result = ensure_anomaly_issue(report, client)
    assert result == {"status": "sem_anomalia_critica"}
    assert client.created == []


def test_build_anomaly_issue_apenas_metricas_agregadas() -> None:
    report = ValidationReport(
        anomalias=[
            Anomaly(
                codigo="variacao_brusca_registros",
                severidade="critica",
                mensagem="Variação brusca",
                metricas={"ano": 2022, "linhasAnteriores": 100, "linhasAtuais": 10},
            )
        ]
    )
    title, body = build_anomaly_issue(report, data_extracao="2026-12-21")
    assert title.startswith(ANOMALY_MARKER)
    assert "variacao_brusca_registros" in body
    assert "linhasAtuais" in body
    assert "LATITUDE" not in body


def test_cli_etl_bloqueia_publicacao_em_anomalia(tmp_path: Path) -> None:
    import xlsxwriter

    from datacrime.cli import main

    xlsx_dir = tmp_path / "cache"
    xlsx_dir.mkdir()
    output_dir = tmp_path / "public-data"
    output_dir.mkdir()
    baseline = {
        "dataExtracao": "2026-12-06",
        "cobertura": {"fim": "2026-07-01"},
        "qualidadePorArquivo": {"2026": {"linhasSaoCarlos": 2, "registrosSemCoordenadaValida": 0}},
    }
    (output_dir / "indice.json").write_text(json.dumps(baseline), encoding="utf-8")

    path = xlsx_dir / "SPDadosCriminais_2026.xlsx"
    workbook = xlsxwriter.Workbook(path)
    headers = [
        "COD IBGE",
        "NOME_MUNICIPIO_CIRCUNSCRICAO",
        "DATA_OCORRENCIA_BO",
        "NATUREZA_APURADA",
        "RUBRICA",
        "DESCR_TIPOLOCAL",
        "BAIRRO",
        "LATITUDE",
        "LONGITUDE",
    ]
    for sheet_name, data_iso in [
        ("JAN-JUN_2026", "2026-06-01"),
        ("JUL-DEZ_2026", "2026-07-01"),
    ]:
        sheet = workbook.add_worksheet(sheet_name)
        sheet.write_row(0, 0, headers)
        sheet.write_row(
            1,
            0,
            [
                "3548906",
                "S.CARLOS",
                data_iso,
                "FURTO - OUTROS",
                "",
                "Via Pública",
                "CENTRO",
                -22.0174,
                -47.8908,
            ],
        )
    workbook.close()

    code = main(
        [
            "etl",
            "--xlsx-dir",
            str(xlsx_dir),
            "--output-dir",
            str(output_dir),
            "--data-extracao",
            "2026-12-16",
        ]
    )
    assert code == 3
    assert not (output_dir / "2026.json").exists()
