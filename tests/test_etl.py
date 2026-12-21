"""Testes do ETL: filtro, datas, categorias, bairros, coordenadas e H3."""

from __future__ import annotations

from datetime import date

import polars as pl
import pytest
from shapely.geometry.base import BaseGeometry

from datacrime.etl import (
    SchemaError,
    normalize_columns,
    parse_date,
    prepare_frame,
    read_ssp_xlsx,
    run_etl,
)
from datacrime.reference import ReferenceData

DATA_EXTRACAO = date(2026, 12, 16)


def test_parse_date_formatos() -> None:
    assert parse_date("2022-01-10") == date(2022, 1, 10)
    assert parse_date("2022-01-10 00:00:00") == date(2022, 1, 10)
    assert parse_date("10/01/2022") == date(2022, 1, 10)
    assert parse_date("") is None
    assert parse_date("NULL") is None
    assert parse_date("nao-e-data") is None
    assert parse_date(None) is None


def test_normalize_columns_aceita_variantes_2026(frame_2026: pl.DataFrame) -> None:
    normalized = normalize_columns(frame_2026)
    assert {"codigo_ibge", "municipio_circunscricao", "data_ocorrencia", "tipo_local"} <= set(
        normalized.columns
    )
    assert normalized["codigo_ibge"][0] == "3548906"


def test_normalize_columns_erro_sem_obrigatoria(frame_2022: pl.DataFrame) -> None:
    frame = frame_2022.drop("NATUREZA_APURADA")
    with pytest.raises(SchemaError, match="natureza_apurada"):
        normalize_columns(frame)


def test_prepare_frame_2022_qualidade_e_classificacao(
    frame_2022: pl.DataFrame,
    references: ReferenceData,
    polygon: BaseGeometry,
) -> None:
    result = prepare_frame(
        frame_2022,
        ano_arquivo=2022,
        data_extracao=DATA_EXTRACAO,
        references=references,
        polygon=polygon,
    )
    q = result.qualidade
    assert q["linhasOrigem"] == 34
    assert q["linhasOutrasCidades"] == 1
    assert q["linhasSaoCarlos"] == 33
    assert q["municipioCircunscricaoDivergente"] == 0
    assert q["registrosSemData"] == 1
    assert q["registrosForaCobertura"] == 1
    assert q["registrosComCoordenadaValida"] == 32
    assert q["registrosSemCoordenadaValida"] == 1
    assert q["coordenadasZero"] == 1
    assert q["coordenadasNaoNumericas"] == 0
    assert q["coordenadasForaMunicipio"] == 0
    assert q["registrosBairroNaoClassificado"] == 1
    assert q["registrosNaturezaNaoClassificada"] == 0

    records = result.records
    assert records.height == 31  # 33 SC - 1 sem data - 1 fora da cobertura
    assert sorted(records["ano_ocorrencia"].unique().to_list()) == [2022, 2023]
    assert records.filter(pl.col("categoria_id") == "violencia_domestica").height == 10
    assert records.filter(pl.col("categoria_id") == "crimes_sexuais").height == 9
    assert records.filter(pl.col("categoria_id") == "violencia_domestica")["sensivel"].all()
    assert records.filter(pl.col("bairro_id") == "jardim_macarengo").height == 4
    assert records.filter(pl.col("bairro_id") == "vila_prado").height == 10
    assert records.filter(pl.col("bairro_id") == "nao_classificado").height == 1
    assert records["tipo_local_id"].unique().to_list() == ["nao_classificado"]
    assert records.filter(pl.col("coordenada_valida")).height == 30
    assert records.filter(~pl.col("coordenada_valida")).height == 1  # coordenada (0,0)


def test_prepare_frame_2026_variantes_de_layout_e_coordenadas(
    frame_2026: pl.DataFrame,
    references: ReferenceData,
    polygon: BaseGeometry,
) -> None:
    result = prepare_frame(
        frame_2026,
        ano_arquivo=2026,
        data_extracao=DATA_EXTRACAO,
        references=references,
        polygon=polygon,
    )
    q = result.qualidade
    assert q["linhasSaoCarlos"] == 9
    assert q["coordenadasNaoNumericas"] == 1
    assert q["coordenadasForaMunicipio"] == 1
    assert q["registrosComCoordenadaValida"] == 7
    assert q["registrosNaturezaNaoClassificada"] == 1
    assert q["registrosBairroNaoClassificado"] == 0
    records = result.records
    assert records.height == 9
    assert records.filter(pl.col("categoria_id") == "nao_classificado").height == 1
    assert records.filter(pl.col("categoria_id") == "nao_classificado")["sensivel"].all()
    assert records.filter(pl.col("categoria_id") == "violencia_domestica").height == 1
    assert set(records["tipo_local_id"].unique().to_list()) == {"via_publica", "residencia"}
    assert records.filter(pl.col("celula_id").is_not_null()).height == 7


def test_run_etl_particiona_por_ano_da_ocorrencia(
    frame_2022: pl.DataFrame,
    frame_2026: pl.DataFrame,
    references: ReferenceData,
    polygon: BaseGeometry,
) -> None:
    result = run_etl(
        {2022: frame_2022, 2026: frame_2026},
        data_extracao=DATA_EXTRACAO,
        references=references,
        polygon=polygon,
    )
    counts = {
        int(ano): result.records.filter(pl.col("ano_ocorrencia") == ano).height
        for ano in sorted(result.records["ano_ocorrencia"].unique().to_list())
    }
    assert counts == {2022: 30, 2023: 1, 2026: 9}
    assert set(result.qualidade_por_arquivo) == {2022, 2026}
    assert result.data_extracao == DATA_EXTRACAO


def test_read_ssp_xlsx_le_duas_abas_com_calamine(tmp_path) -> None:
    import xlsxwriter

    path = tmp_path / "SPDadosCriminais_2026.xlsx"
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

    frame = read_ssp_xlsx(path, 2026)
    assert frame.height == 2
    assert set(frame["COD IBGE"].to_list()) == {"3548906"}


def test_datas_futuras_ficam_fora_da_cobertura(
    frame_2022: pl.DataFrame,
    references: ReferenceData,
    polygon: BaseGeometry,
) -> None:
    frame = frame_2022.with_columns(
        pl.when(pl.col("DATA_OCORRENCIA_BO") == "2022-01-10")
        .then(pl.lit("2027-01-01"))
        .otherwise(pl.col("DATA_OCORRENCIA_BO"))
        .alias("DATA_OCORRENCIA_BO")
    )
    result = prepare_frame(
        frame,
        ano_arquivo=2022,
        data_extracao=DATA_EXTRACAO,
        references=references,
        polygon=polygon,
    )
    assert result.qualidade["registrosForaCobertura"] == 6  # 2021 + 5 futuros
