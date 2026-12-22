"""Testes de contrato de privacidade T-PRIV-01..11."""

from __future__ import annotations

import copy
import json
from dataclasses import replace
from datetime import date

import h3
import polars as pl
import pytest
from shapely.geometry.base import BaseGeometry

from datacrime.etl import run_etl
from datacrime.export_json import build_public_data
from datacrime.privacy import PrivacyViolation, validate_public_year
from datacrime.reference import ReferenceData

DATA_EXTRACAO = date(2026, 12, 16)
COLUNAS = [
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


def _frame(
    *,
    natureza: str,
    n: int,
    rubrica: str = "",
    bairro: str = "CENTRO",
    tipo_local: str = "Via Pública",
    data: str = "2026-10-31",
) -> pl.DataFrame:
    return pl.DataFrame(
        {
            "COD IBGE": ["3548906"] * n,
            "NOME_MUNICIPIO_CIRCUNSCRICAO": ["S.CARLOS"] * n,
            "DATA_OCORRENCIA_BO": [data] * n,
            "NATUREZA_APURADA": [natureza] * n,
            "RUBRICA": [rubrica] * n,
            "DESCR_TIPOLOCAL": [tipo_local] * n,
            "BAIRRO": [bairro] * n,
            "LATITUDE": [-22.0174] * n,
            "LONGITUDE": [-47.8908] * n,
        }
    )


def _doc(
    frame: pl.DataFrame,
    references: ReferenceData,
    polygon: BaseGeometry,
) -> dict:
    result = run_etl(
        {2026: frame},
        data_extracao=DATA_EXTRACAO,
        references=references,
        polygon=polygon,
    )
    docs, _ = build_public_data(result, references=references)
    return docs[2026]


CASOS_SENSIVEIS = [
    ("crimes_sexuais", "ESTUPRO", ""),
    ("homicidios", "HOMICÍDIO DOLOSO", ""),
    ("latrocinio", "LATROCÍNIO", ""),
    ("extorsao_sequestro", "EXTORSÃO MEDIANTE SEQUESTRO", ""),
    (
        "violencia_domestica",
        "LESÃO CORPORAL DOLOSA",
        "Lesão corporal (art 129 § 9º)",
    ),
    ("nao_classificado", "NATUREZA DESCONHECIDA", ""),
]

CASOS_NAO_SENSIVEIS = [
    ("furtos", "FURTO - OUTROS"),
    ("roubos", "ROUBO - OUTROS"),
    ("contra_pessoa", "LESÃO CORPORAL DOLOSA"),
    ("transito", "LESÃO CORPORAL CULPOSA POR ACIDENTE DE TRÂNSITO"),
    ("drogas", "TRÁFICO DE ENTORPECENTES"),
    ("armas", "PORTE DE ARMA"),
]


# T-PRIV-01: nenhum JSON público contém chave/valor de colunas brutas.
def test_t_priv_01_sem_colunas_brutas(references: ReferenceData, polygon: BaseGeometry) -> None:
    doc = _doc(_frame(natureza="FURTO - OUTROS", n=5), references, polygon)
    serializado = json.dumps(doc, ensure_ascii=False)
    for proibida in references.politica["colunasBrutasProibidas"]:
        assert proibida not in serializado
    mutado = copy.deepcopy(doc)
    mutado["celulas"][0][1] = "LATITUDE"
    with pytest.raises(PrivacyViolation, match="coluna bruta proibida"):
        validate_public_year(mutado, references)


# T-PRIV-02: categorias sensíveis nunca em celulas/bairros.
@pytest.mark.parametrize(("categoria", "natureza", "rubrica"), CASOS_SENSIVEIS)
def test_t_priv_02_sensiveis_fora_de_celulas_e_bairros(
    categoria: str,
    natureza: str,
    rubrica: str,
    references: ReferenceData,
    polygon: BaseGeometry,
) -> None:
    doc = _doc(
        _frame(natureza=natureza, rubrica=rubrica, n=10),
        references,
        polygon,
    )
    assert not any(entrada[2] == categoria for entrada in doc["celulas"])
    assert not any(entrada[2] == categoria for entrada in doc["bairros"])
    assert any(entrada[1] == categoria for entrada in doc["totaisMunicipio"])


# T-PRIV-03: celulas >= 4; 3 omitidas, 4 mantidas.
def test_t_priv_03_limiar_de_celula(references: ReferenceData, polygon: BaseGeometry) -> None:
    doc3 = _doc(_frame(natureza="FURTO - OUTROS", n=3), references, polygon)
    assert doc3["celulas"] == []
    doc4 = _doc(_frame(natureza="FURTO - OUTROS", n=4), references, polygon)
    assert len(doc4["celulas"]) == 1
    assert doc4["celulas"][0][4] == 4


# T-PRIV-04: bairros >= 4; 3 omitidos, 4 mantidos.
def test_t_priv_04_limiar_de_bairro(references: ReferenceData, polygon: BaseGeometry) -> None:
    doc3 = _doc(_frame(natureza="FURTO - OUTROS", n=3), references, polygon)
    assert doc3["bairros"] == []
    doc4 = _doc(_frame(natureza="FURTO - OUTROS", n=4), references, polygon)
    assert doc4["bairros"] == [[doc4["bairros"][0][0], "centro", "furtos", 4]]


# T-PRIV-05: categorias sensíveis >= 10 em totais/recortes; 9 omitidas.
@pytest.mark.parametrize(("categoria", "natureza", "rubrica"), CASOS_SENSIVEIS)
def test_t_priv_05_limiar_sensivel(
    categoria: str,
    natureza: str,
    rubrica: str,
    references: ReferenceData,
    polygon: BaseGeometry,
) -> None:
    doc9 = _doc(_frame(natureza=natureza, rubrica=rubrica, n=9), references, polygon)
    assert not any(e[1] == categoria for e in doc9["totaisMunicipio"])
    assert doc9["recortesAmplos"] == []

    doc10 = _doc(_frame(natureza=natureza, rubrica=rubrica, n=10), references, polygon)
    assert any(e[1] == categoria and e[2] == 10 for e in doc10["totaisMunicipio"])
    assert doc10["recortesAmplos"] == [["2026-10", categoria, 10]]


# T-PRIV-06: categorias/flag sensivel coerentes entre dicionário e política.
def test_t_priv_06_consistencia_dicionario_politica(
    references: ReferenceData,
) -> None:
    references.validar_consistencia()
    politica = copy.deepcopy(references.politica)
    politica["categoriasSensiveis"] = politica["categoriasSensiveis"][:-1]
    with pytest.raises(ValueError, match="sensíveis divergem"):
        replace(references, politica=politica).validar_consistencia()


# T-PRIV-07: dias sem cobertura não aparecem como zero.
def test_t_priv_07_sem_preenchimento_com_zero(
    references: ReferenceData, polygon: BaseGeometry
) -> None:
    doc = _doc(_frame(natureza="FURTO - OUTROS", n=5), references, polygon)
    totais = doc["totaisMunicipio"]
    assert all(entrada[2] > 0 for entrada in totais)
    assert len({entrada[0] for entrada in totais}) == 1  # só o dia com dados
    mutado = copy.deepcopy(doc)
    mutado["totaisMunicipio"].append([99, "furtos", 0])
    with pytest.raises(PrivacyViolation, match="total inválido"):
        validate_public_year(mutado, references)


# T-PRIV-08: saída pública só contém cubos já suprimidos (fonte para UI/CSV).
def test_t_priv_08_somente_cubos_suprimidos(
    references: ReferenceData, polygon: BaseGeometry
) -> None:
    doc = _doc(_frame(natureza="FURTO - OUTROS", n=5), references, polygon)
    for entrada in doc["celulas"]:
        assert entrada[4] >= references.politica["limiares"]["celula"]
    for entrada in doc["bairros"]:
        assert entrada[3] >= references.politica["limiares"]["bairro"]
    for entrada in doc["totaisMunicipio"] + doc["recortesAmplos"]:
        categoria = entrada[1]
        if categoria in references.categorias_sensiveis:
            assert entrada[-1] >= 10


# T-PRIV-09: natureza/tipo de local desconhecidos caem no fallback sensível.
def test_t_priv_09_fallback_conservador(references: ReferenceData, polygon: BaseGeometry) -> None:
    frame = _frame(
        natureza="NATUREZA NOVA",
        tipo_local="Tipo de local novo",
        n=3,
    )
    result = run_etl(
        {2026: frame},
        data_extracao=DATA_EXTRACAO,
        references=references,
        polygon=polygon,
    )
    assert result.records["categoria_id"].to_list() == ["nao_classificado"] * 3
    assert result.records["tipo_local_id"].to_list() == ["nao_classificado"] * 3
    assert result.records["sensivel"].all()


# T-PRIV-10: IDs de categoria, tipo de local, H3 (>=9) e bairro válidos.
@pytest.mark.parametrize(
    ("mutacao", "mensagem"),
    [
        (lambda d: d["totaisMunicipio"][0].__setitem__(1, "categoria_x"), "inexistente"),
        (lambda d: d["celulas"][0].__setitem__(3, "tipo_x"), "tipoLocalId"),
        (lambda d: d["bairros"][0].__setitem__(1, "bairro_x"), "bairroId"),
        (
            lambda d: d["celulas"][0].__setitem__(1, h3.latlng_to_cell(-22.0174, -47.8908, 8)),
            "resolução mínima",
        ),
    ],
)
def test_t_priv_10_ids_validos(
    mutacao,
    mensagem: str,
    references: ReferenceData,
    polygon: BaseGeometry,
) -> None:
    doc = _doc(_frame(natureza="FURTO - OUTROS", n=5), references, polygon)
    mutado = copy.deepcopy(doc)
    mutacao(mutado)
    with pytest.raises(PrivacyViolation, match=mensagem):
        validate_public_year(mutado, references)


# T-PRIV-11: bairro fallback excluído do cubo bairros, mas nos totais.
def test_t_priv_11_fallback_de_bairro_excluido(
    references: ReferenceData, polygon: BaseGeometry
) -> None:
    frame = _frame(natureza="FURTO - OUTROS", n=10, bairro="BAIRRO INEXISTENTE XYZ")
    doc = _doc(frame, references, polygon)
    assert doc["bairros"] == []
    assert any(entrada[1] == "furtos" and entrada[2] == 10 for entrada in doc["totaisMunicipio"])
    mutado = copy.deepcopy(doc)
    mutado["bairros"] = [[0, "nao_classificado", "furtos", 5]]
    with pytest.raises(PrivacyViolation, match="fallback"):
        validate_public_year(mutado, references)


@pytest.mark.parametrize(("categoria", "natureza"), CASOS_NAO_SENSIVEIS)
def test_categorias_nao_sensiveis_publicam_celula_e_bairro(
    categoria: str,
    natureza: str,
    references: ReferenceData,
    polygon: BaseGeometry,
) -> None:
    doc = _doc(_frame(natureza=natureza, n=5), references, polygon)
    assert any(entrada[2] == categoria for entrada in doc["celulas"])
    assert any(entrada[2] == categoria for entrada in doc["bairros"])
    assert any(entrada[1] == categoria for entrada in doc["totaisMunicipio"])
    assert doc["recortesAmplos"] == []
