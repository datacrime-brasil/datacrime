"""Agregação dos cubos públicos e geração de JSONs anuais + índice."""

from __future__ import annotations

import json
from datetime import date
from pathlib import Path
from typing import Any

import polars as pl

from datacrime.config import (
    DATA_INICIAL_PUBLICA,
    MUNICIPIO_IBGE,
    MUNICIPIO_NOME,
    PRIMEIRO_ANO,
    PUBLIC_DATA_DIR,
    SSP_XLSX_URL_TEMPLATE,
)
from datacrime.etl import DAY_ZERO, ETLResult
from datacrime.privacy import validate_index, validate_public_year
from datacrime.reference import ReferenceData, load_references

PUBLIC_YEAR_VERSION = 1
PUBLIC_INDEX_VERSION = 1


def _ordenar_anos(records: pl.DataFrame) -> list[int]:
    if records.is_empty():
        return []
    return sorted(int(ano) for ano in records["ano_ocorrencia"].unique().to_list())


def build_year_document(
    ano: int,
    records: pl.DataFrame,
    *,
    data_extracao: date,
    references: ReferenceData,
) -> dict[str, Any]:
    ano_df = records.filter(pl.col("ano_ocorrencia") == ano)
    sensiveis = sorted(references.categorias_sensiveis)
    nao_sensiveis = [
        categoria
        for categoria in references.categorias_por_id
        if categoria not in references.categorias_sensiveis
    ]
    limiares = references.politica["limiares"]
    fallback_bairro = references.bairros["fallback"]["id"]

    total_df = ano_df.group_by(["dia_indice", "categoria_id"]).len(name="total")
    total_df = total_df.filter(
        ~(
            pl.col("categoria_id").is_in(sensiveis)
            & (pl.col("total") < limiares["categoriaSensivel"])
        )
    ).sort(["dia_indice", "categoria_id"])
    totais = [
        [int(row["dia_indice"]), row["categoria_id"], int(row["total"])]
        for row in total_df.iter_rows(named=True)
    ]

    celulas_df = (
        ano_df.filter(
            (~pl.col("sensivel"))
            & pl.col("celula_id").is_not_null()
            & pl.col("categoria_id").is_in(nao_sensiveis)
        )
        .group_by(["dia_indice", "celula_id", "categoria_id", "tipo_local_id"])
        .len(name="total")
        .filter(pl.col("total") >= limiares["celula"])
        .sort(["dia_indice", "celula_id", "categoria_id", "tipo_local_id"])
    )
    celulas = [
        [
            int(row["dia_indice"]),
            row["celula_id"],
            row["categoria_id"],
            row["tipo_local_id"],
            int(row["total"]),
        ]
        for row in celulas_df.iter_rows(named=True)
    ]

    bairros_df = (
        ano_df.filter(
            (~pl.col("sensivel"))
            & pl.col("bairro_id").is_not_null()
            & (pl.col("bairro_id") != fallback_bairro)
            & pl.col("categoria_id").is_in(nao_sensiveis)
        )
        .group_by(["dia_indice", "bairro_id", "categoria_id"])
        .len(name="total")
        .filter(pl.col("total") >= limiares["bairro"])
        .sort(["dia_indice", "bairro_id", "categoria_id"])
    )
    bairros = [
        [int(row["dia_indice"]), row["bairro_id"], row["categoria_id"], int(row["total"])]
        for row in bairros_df.iter_rows(named=True)
    ]

    recortes_df = (
        ano_df.filter(pl.col("sensivel"))
        .group_by(["mes", "categoria_id"])
        .len(name="total")
        .filter(pl.col("total") >= limiares["categoriaSensivel"])
        .sort(["mes", "categoria_id"])
    )
    recortes = [
        [row["mes"], row["categoria_id"], int(row["total"])]
        for row in recortes_df.iter_rows(named=True)
    ]

    if ano_df.is_empty():
        inicio = date(ano, 1, 1)
        fim = inicio
        completo = False
        preliminar = ano == data_extracao.year
        dias_com_dados = 0
    else:
        inicio = date(ano, 1, 1)
        datas = ano_df["data"]
        fim = max(datas.to_list())
        completo = fim == date(ano, 12, 31)
        preliminar = ano == data_extracao.year and not completo
        dias_com_dados = int(datas.n_unique())

    return {
        "versao": PUBLIC_YEAR_VERSION,
        "ano": ano,
        "cobertura": {
            "inicio": inicio.isoformat(),
            "fim": fim.isoformat(),
            "completo": completo,
            "preliminar": preliminar,
            "diasComDados": dias_com_dados,
        },
        "totaisMunicipio": totais,
        "celulas": celulas,
        "bairros": bairros,
        "recortesAmplos": recortes,
    }


def build_public_data(
    result: ETLResult,
    *,
    references: ReferenceData | None = None,
) -> tuple[dict[int, dict[str, Any]], dict[str, Any]]:
    refs = references or load_references()
    anos = _ordenar_anos(result.records)
    documentos: dict[int, dict[str, Any]] = {}
    for ano in anos:
        documento = build_year_document(
            ano,
            result.records,
            data_extracao=result.data_extracao,
            references=refs,
        )
        validate_public_year(documento, refs)
        documentos[ano] = documento

    anos_info: dict[str, Any] = {}
    for ano, documento in documentos.items():
        cobertura = documento["cobertura"]
        anos_info[str(ano)] = {
            "arquivo": f"{ano}.json",
            "inicio": cobertura["inicio"],
            "fim": cobertura["fim"],
            "completo": cobertura["completo"],
            "preliminar": cobertura["preliminar"],
        }
    if documentos:
        inicio_global = date(min(anos), 1, 1).isoformat()
        fim_global = max(doc["cobertura"]["fim"] for doc in documentos.values())
        ultimo_ano = max(anos)
        preliminar_global = any(doc["cobertura"]["preliminar"] for doc in documentos.values())
        ano_ultimo = ultimo_ano
    else:
        inicio_global = DATA_INICIAL_PUBLICA
        fim_global = DATA_INICIAL_PUBLICA
        preliminar_global = False
        ano_ultimo = PRIMEIRO_ANO

    indice = {
        "versao": PUBLIC_INDEX_VERSION,
        "dataExtracao": result.data_extracao.isoformat(),
        "diaZero": DAY_ZERO.isoformat(),
        "municipio": {"ibge": MUNICIPIO_IBGE, "nome": MUNICIPIO_NOME},
        "fonte": {
            "nome": "SSP-SP",
            "urlTemplate": SSP_XLSX_URL_TEMPLATE,
        },
        "cobertura": {
            "inicio": inicio_global,
            "fim": fim_global,
            "ultimoDiaDisponivel": fim_global,
            "anos": [str(ano) for ano in anos],
            "preliminar": preliminar_global,
            "ultimoAno": ano_ultimo,
        },
        "anos": anos_info,
        "politicaPrivacidadeVersao": refs.politica["versao"],
        "limiares": refs.politica["limiares"],
        "categorias": refs.dicionario["categorias"],
        "tiposLocal": refs.dicionario["tiposLocal"],
        "bairros": refs.bairros["bairros"],
        "qualidadePorArquivo": {
            str(ano): _sanitizar_qualidade_publica(qualidade, refs.politica)
            for ano, qualidade in result.qualidade_por_arquivo.items()
        },
    }
    validate_index(indice, refs)
    return documentos, indice


def _sanitizar_qualidade_publica(
    qualidade: dict[str, int], politica: dict[str, Any]
) -> dict[str, int]:
    """Omite contagens de fallback abaixo dos limiares de privacidade."""
    publica = dict(qualidade)
    limiares = politica["limiares"]
    regras = {
        "registrosNaturezaNaoClassificada": limiares["categoriaSensivel"],
        "registrosBairroNaoClassificado": limiares["bairro"],
    }
    for campo, limiar in regras.items():
        if publica.get(campo, 0) < limiar:
            publica.pop(campo, None)
    return publica


def _write_json(path: Path, payload: Any, *, compact: bool) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    if compact:
        text = json.dumps(payload, ensure_ascii=False, separators=(",", ":"))
    else:
        text = json.dumps(payload, ensure_ascii=False, indent=2)
    temporal = path.with_suffix(path.suffix + ".tmp")
    temporal.write_text(text + "\n", encoding="utf-8")
    temporal.replace(path)


def _merge_indice_existente(
    indice: dict[str, Any],
    existente: dict[str, Any],
    references: ReferenceData,
) -> dict[str, Any]:
    """Preserva anos públicos já gerados que não vieram na execução atual."""
    anos_existentes = dict(existente.get("anos") or {})
    anos_novos = dict(indice.get("anos") or {})
    combinados = {**anos_existentes, **anos_novos}
    anos_ordenados = sorted(combinados, key=int)
    if not anos_ordenados:
        return indice
    qualidade = dict(existente.get("qualidadePorArquivo") or {})
    qualidade.update(indice.get("qualidadePorArquivo") or {})
    inicio = min(
        existente.get("cobertura", {}).get("inicio") or indice["cobertura"]["inicio"],
        indice["cobertura"]["inicio"],
    )
    fim = max(combinados[ano].get("fim", indice["cobertura"]["fim"]) for ano in anos_ordenados)
    preliminar = any(bool(combinados[ano].get("preliminar")) for ano in anos_ordenados)
    indice = dict(indice)
    indice["anos"] = {ano: combinados[ano] for ano in anos_ordenados}
    indice["cobertura"] = {
        **indice["cobertura"],
        "inicio": inicio,
        "fim": fim,
        "ultimoDiaDisponivel": fim,
        "anos": anos_ordenados,
        "preliminar": preliminar,
        "ultimoAno": int(anos_ordenados[-1]),
    }
    indice["qualidadePorArquivo"] = qualidade
    validate_index(indice, references)
    return indice


def write_public_data(
    result: ETLResult,
    *,
    references: ReferenceData | None = None,
    output_dir: Path = PUBLIC_DATA_DIR,
    merge_existing: bool = False,
) -> tuple[dict[int, dict[str, Any]], dict[str, Any]]:
    refs = references or load_references()
    documentos, indice = build_public_data(result, references=refs)
    indice_path = output_dir / "indice.json"
    if merge_existing and indice_path.is_file():
        existente = json.loads(indice_path.read_text(encoding="utf-8"))
        if isinstance(existente, dict):
            indice = _merge_indice_existente(indice, existente, refs)
    for ano, documento in documentos.items():
        _write_json(output_dir / f"{ano}.json", documento, compact=True)
    _write_json(indice_path, indice, compact=False)
    return documentos, indice
