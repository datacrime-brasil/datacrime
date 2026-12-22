"""Testes de agregação, privacidade e geração dos JSONs públicos."""

from __future__ import annotations

import json
from datetime import date
from pathlib import Path

import polars as pl
import pytest
from shapely.geometry.base import BaseGeometry

from datacrime.etl import DAY_ZERO, ETLResult, run_etl
from datacrime.export_json import build_public_data, write_public_data
from datacrime.privacy import PrivacyViolation, validate_public_year
from datacrime.reference import ReferenceData

DATA_EXTRACAO = date(2026, 12, 16)


@pytest.fixture(scope="module")
def etl_result(
    frame_2022: pl.DataFrame,
    frame_2026: pl.DataFrame,
    polygon: BaseGeometry,
    references: ReferenceData,
) -> ETLResult:
    return run_etl(
        {2022: frame_2022, 2026: frame_2026},
        data_extracao=DATA_EXTRACAO,
        references=references,
        polygon=polygon,
    )


def _dia(iso: str) -> int:
    return (date.fromisoformat(iso) - DAY_ZERO).days


def test_build_public_data_cubre_anos_e_suprime_corretamente(
    etl_result: ETLResult,
    references: ReferenceData,
) -> None:
    refs = references
    documentos, indice = build_public_data(etl_result, references=refs)
    assert set(documentos) == {2022, 2023, 2026}

    doc2022 = documentos[2022]
    assert set(doc2022) == {
        "versao",
        "ano",
        "cobertura",
        "totaisMunicipio",
        "celulas",
        "bairros",
        "recortesAmplos",
    }
    assert doc2022["cobertura"]["inicio"] == "2022-01-01"
    assert doc2022["cobertura"]["fim"] == "2022-03-10"
    assert doc2022["cobertura"]["completo"] is False
    assert doc2022["cobertura"]["preliminar"] is False
    assert doc2022["cobertura"]["diasComDados"] == 5

    # totais: furtos 5 (10/01), roubos 4 (11/01), violencia_domestica 10 (10/03),
    # furtos 2 (01/02). Estupro 9 não aparece (sensível < 10).
    assert doc2022["totaisMunicipio"] == [
        [_dia("2022-01-10"), "furtos", 5],
        [_dia("2022-01-11"), "roubos", 4],
        [_dia("2022-02-01"), "furtos", 2],
        [_dia("2022-03-10"), "violencia_domestica", 10],
    ]
    # celulas: furtos do Centro 5 e roubos no Jd. Macarenco 4 (limiar atual = 4)
    assert len(doc2022["celulas"]) == 2
    assert doc2022["celulas"][0][0] == _dia("2022-01-10")
    assert doc2022["celulas"][0][2:] == ["furtos", "nao_classificado", 5]
    assert doc2022["celulas"][1][0] == _dia("2022-01-11")
    assert doc2022["celulas"][1][2:] == ["roubos", "nao_classificado", 4]

    # bairros: Centro 5 e Jd. Macarenco 4; nao_classificado excluído
    assert doc2022["bairros"] == [
        [_dia("2022-01-10"), "centro", "furtos", 5],
        [_dia("2022-01-11"), "jardim_macarengo", "roubos", 4],
    ]

    # recortes: violencia_domestica 10 mantido; crimes_sexuais 9 omitido
    assert doc2022["recortesAmplos"] == [["2022-03", "violencia_domestica", 10]]

    doc2023 = documentos[2023]
    assert doc2023["totaisMunicipio"] == [[_dia("2023-01-05"), "furtos", 1]]
    assert doc2023["celulas"] == []
    assert doc2023["bairros"] == []
    assert doc2023["recortesAmplos"] == []

    doc2026 = documentos[2026]
    assert doc2026["cobertura"]["preliminar"] is True
    assert doc2026["cobertura"]["fim"] == "2026-10-31"
    assert doc2026["totaisMunicipio"] == [
        [_dia("2026-10-30"), "roubos", 2],
        [_dia("2026-10-31"), "furtos", 5],
    ]
    assert len(doc2026["celulas"]) == 1
    assert doc2026["celulas"][0][2:] == ["furtos", "via_publica", 5]
    assert doc2026["bairros"] == [[_dia("2026-10-31"), "centro", "furtos", 5]]
    assert doc2026["recortesAmplos"] == []

    assert indice["dataExtracao"] == "2026-12-16"
    assert indice["diaZero"] == "2022-01-01"
    assert indice["cobertura"]["inicio"] == "2022-01-01"
    assert indice["cobertura"]["fim"] == "2026-10-31"
    assert indice["cobertura"]["ultimoDiaDisponivel"] == "2026-10-31"
    assert indice["cobertura"]["anos"] == ["2022", "2023", "2026"]
    assert indice["cobertura"]["preliminar"] is True
    assert indice["anos"]["2026"]["preliminar"] is True
    assert indice["anos"]["2022"]["fim"] == "2022-03-10"
    assert indice["politicaPrivacidadeVersao"] == 3
    assert len(indice["categorias"]) == 12
    assert len(indice["tiposLocal"]) == 31
    assert len(indice["bairros"]) == 245
    assert indice["qualidadePorArquivo"]["2022"]["linhasSaoCarlos"] == 33
    # Contagens de fallback abaixo do limiar não são publicadas (sensível=10; bairro=4)
    assert "registrosNaturezaNaoClassificada" not in indice["qualidadePorArquivo"]["2026"]
    assert "registrosBairroNaoClassificado" not in indice["qualidadePorArquivo"]["2022"]


def test_saida_deterministica_e_sem_colunas_brutas(
    etl_result: ETLResult, references: ReferenceData
) -> None:
    refs = references
    docs1, indice1 = build_public_data(etl_result, references=refs)
    docs2, indice2 = build_public_data(etl_result, references=refs)
    assert docs1 == docs2
    assert indice1 == indice2
    serializado = json.dumps(docs1, ensure_ascii=False).upper()
    for proibida in ("LATITUDE", "LONGITUDE", "LOGRADOURO", "NUM_BO", "DATA_OCORRENCIA_BO"):
        assert proibida not in serializado


def test_write_public_data_grava_json_valido(
    etl_result: ETLResult,
    tmp_path: Path,
    references: ReferenceData,
) -> None:
    refs = references
    write_public_data(etl_result, references=refs, output_dir=tmp_path)
    assert sorted(path.name for path in tmp_path.glob("*.json")) == [
        "2022.json",
        "2023.json",
        "2026.json",
        "indice.json",
    ]
    doc = json.loads((tmp_path / "2026.json").read_text(encoding="utf-8"))
    validate_public_year(doc, refs)
    indice = json.loads((tmp_path / "indice.json").read_text(encoding="utf-8"))
    assert indice["cobertura"]["fim"] == "2026-10-31"


def test_write_public_data_preserva_anos_existentes(
    tmp_path: Path,
    frame_2022: pl.DataFrame,
    frame_2026: pl.DataFrame,
    references: ReferenceData,
    polygon: BaseGeometry,
) -> None:
    result_2022 = run_etl(
        {2022: frame_2022},
        data_extracao=DATA_EXTRACAO,
        references=references,
        polygon=polygon,
    )
    write_public_data(result_2022, references=references, output_dir=tmp_path)
    assert (tmp_path / "2022.json").is_file()
    assert not (tmp_path / "2026.json").exists()

    result_2026 = run_etl(
        {2026: frame_2026},
        data_extracao=DATA_EXTRACAO,
        references=references,
        polygon=polygon,
    )
    _, indice = write_public_data(
        result_2026,
        references=references,
        output_dir=tmp_path,
        merge_existing=True,
    )
    assert (tmp_path / "2022.json").is_file()
    assert (tmp_path / "2026.json").is_file()
    assert indice["cobertura"]["anos"] == ["2022", "2023", "2026"]
    assert indice["cobertura"]["fim"] == "2026-10-31"
    assert set(indice["qualidadePorArquivo"]) == {"2022", "2026"}


def test_cli_etl_gera_arquivos_a_partir_de_xlsx(tmp_path) -> None:
    import xlsxwriter

    from datacrime.cli import main

    xlsx_dir = tmp_path / "cache"
    xlsx_dir.mkdir()
    output_dir = tmp_path / "public-data"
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
    assert code == 0
    assert (output_dir / "2026.json").is_file()
    indice = json.loads((output_dir / "indice.json").read_text(encoding="utf-8"))
    assert indice["cobertura"]["anos"] == ["2026"]
    assert indice["cobertura"]["fim"] == "2026-07-01"


@pytest.mark.parametrize(
    ("mutacao", "mensagem"),
    [
        (lambda d: d["celulas"][0].__setitem__(2, "homicidios"), "sensível"),
        (lambda d: d["celulas"][0].__setitem__(4, 3), "limiar"),
        (lambda d: d["totaisMunicipio"].__setitem__(0, [0, "homicidios", 9]), "limiar"),
        (lambda d: d["bairros"].__setitem__(0, [0, "nao_classificado", "furtos", 5]), "fallback"),
        (lambda d: d["bairros"].__setitem__(0, [0, "centro", "furtos", 3]), "limiar"),
        (lambda d: d["recortesAmplos"].__setitem__(0, ["2022-03", "furtos", 10]), "não sensível"),
        (lambda d: d["celulas"][0].__setitem__(1, "nao-e-h3"), "H3"),
        (lambda d: d.__setitem__("extra", 1), "não permitidas"),
    ],
)
def test_validator_rejeita_violacoes(
    etl_result: ETLResult, mutacao, mensagem: str, references: ReferenceData
) -> None:
    refs = references
    docs, _ = build_public_data(etl_result, references=refs)
    doc = json.loads(json.dumps(docs[2022]))
    mutacao(doc)
    with pytest.raises(PrivacyViolation, match=mensagem):
        validate_public_year(doc, refs)
