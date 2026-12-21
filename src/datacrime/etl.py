"""ETL de São Carlos: normalização, classificação e atribuição H3."""

from __future__ import annotations

import re
import unicodedata
from dataclasses import dataclass
from datetime import date, datetime
from pathlib import Path
from typing import Any
from zoneinfo import ZoneInfo

import polars as pl
from shapely.geometry.base import BaseGeometry

from datacrime.config import (
    DATA_INICIAL_PUBLICA,
    H3_RESOLUTION,
    MUNICIPIO_IBGE,
    TIMEZONE,
)
from datacrime.geo import classify_coordinate, load_sao_carlos_polygon
from datacrime.reference import ReferenceData, load_references

DAY_ZERO = date.fromisoformat(DATA_INICIAL_PUBLICA)
TZ_SAO_PAULO = ZoneInfo(TIMEZONE)

# Mapa explícito de cabeçalhos observados (2022–2026) para campos lógicos.
COLUMN_ALIASES: dict[str, str] = {
    "CD_IBGE": "codigo_ibge",
    "COD IBGE": "codigo_ibge",
    "CIDADE": "municipio_registro",
    "NOME_MUNICIPIO": "municipio_registro",
    "NOME_MUNICIPIO_CIRCUNCRIÇÃO": "municipio_circunscricao",
    "NOME_MUNICIPIO_CIRCUNSCRICAO": "municipio_circunscricao",
    "NOME_DELEGACIA_CIRCUNCRIÇÃO": "delegacia_circunscricao",
    "NOME_DELEGACIA_CIRCUNSCRICAO": "delegacia_circunscricao",
    "NOME_DEPARTAMENTO_CIRCUNCRIÇÃO": "departamento_circunscricao",
    "NOME_DEPARTAMENTO_CIRCUNSCRICAO": "departamento_circunscricao",
    "NOME_SECCIONAL_CIRCUNCRIÇÃO": "seccional_circunscricao",
    "NOME_SECCIONAL_CIRCUNSCRICAO": "seccional_circunscricao",
    "DATA_OCORRENCIA_BO": "data_ocorrencia",
    "DATA_COMUNICACAO_BO": "data_registro",
    "DATA_REGISTRO": "data_registro",
    "DESCR_PERIODO": "periodo_descrito",
    "DESC_PERIODO": "periodo_descrito",
    "DESCR_TIPOLOCAL": "tipo_local",
    "NATUREZA_APURADA": "natureza_apurada",
    "RUBRICA": "rubrica",
    "BAIRRO": "bairro",
    "LATITUDE": "latitude",
    "LONGITUDE": "longitude",
    "ANO_ESTATISTICA": "ano_estatistica",
    "MES_ESTATISTICA": "mes_estatistica",
}

REQUIRED_COLUMNS = (
    "codigo_ibge",
    "municipio_circunscricao",
    "data_ocorrencia",
    "natureza_apurada",
    "rubrica",
    "bairro",
    "latitude",
    "longitude",
)

RECORD_SCHEMA = {
    "data": pl.Date,
    "ano_ocorrencia": pl.Int16,
    "dia_indice": pl.Int32,
    "mes": pl.String,
    "categoria_id": pl.String,
    "sensivel": pl.Boolean,
    "tipo_local_id": pl.String,
    "bairro_id": pl.String,
    "celula_id": pl.String,
    "coordenada_valida": pl.Boolean,
}


class SchemaError(ValueError):
    """Cabeçalho obrigatório ausente ou ambíguo."""


@dataclass
class PreparedYear:
    ano_arquivo: int
    records: pl.DataFrame
    qualidade: dict[str, int]


@dataclass
class ETLResult:
    records: pl.DataFrame
    qualidade_por_arquivo: dict[int, dict[str, int]]
    data_extracao: date


def normalize_columns(frame: pl.DataFrame) -> pl.DataFrame:
    mapping: dict[str, str] = {}
    logical_seen: dict[str, str] = {}
    for column in frame.columns:
        logical = COLUMN_ALIASES.get(column.strip())
        if not logical:
            continue
        if logical in logical_seen:
            raise SchemaError(
                f"colunas ambíguas para {logical}: {logical_seen[logical]!r} e {column!r}"
            )
        logical_seen[logical] = column
        mapping[column] = logical

    missing = [column for column in REQUIRED_COLUMNS if column not in logical_seen]
    if missing:
        raise SchemaError(f"colunas obrigatórias ausentes: {', '.join(missing)}")

    normalized = frame.select([pl.col(raw).alias(logical) for raw, logical in mapping.items()])
    if "tipo_local" not in normalized.columns:
        normalized = normalized.with_columns(pl.lit(None, dtype=pl.String).alias("tipo_local"))
    return normalized


def _text_value(value: object) -> str | None:
    if value is None:
        return None
    text = str(value).strip()
    return text if text else None


def _code_text(value: object) -> str | None:
    text = _text_value(value)
    if text is None:
        return None
    if text.endswith(".0") and text[:-2].isdigit():
        return text[:-2]
    return text


def parse_date(value: object) -> date | None:
    if value is None:
        return None
    if isinstance(value, datetime):
        if value.tzinfo is not None:
            value = value.astimezone(TZ_SAO_PAULO)
        return value.date()
    if isinstance(value, date):
        return value
    if isinstance(value, str):
        text = value.strip()
        if not text or text.upper() == "NULL":
            return None
        try:
            parsed = datetime.fromisoformat(text)
            if parsed.tzinfo is not None:
                parsed = parsed.astimezone(TZ_SAO_PAULO)
            return parsed.date()
        except ValueError:
            pass
        for fmt in ("%d/%m/%Y", "%Y-%m-%d %H:%M:%S"):
            try:
                return datetime.strptime(text, fmt).date()
            except ValueError:
                continue
    return None


def _normalizar_chave_bairro(value: str, normalizacao: dict[str, Any]) -> str:
    text = value.strip().upper()
    text = "".join(
        char for char in unicodedata.normalize("NFKD", text) if not unicodedata.combining(char)
    )
    text = re.sub(r"[^A-Z0-9]+", " ", text)
    expansoes = normalizacao.get("expansoes", {})
    tokens: list[str] = []
    for token in text.split():
        tokens.extend(str(expansoes.get(token, token)).split())
    ignoradas = set(normalizacao.get("palavrasIgnoradas", []))
    return " ".join(token for token in tokens if token not in ignoradas)


def map_bairro(value: object, bairros_data: dict[str, Any]) -> str:
    fallback = bairros_data["fallback"]["id"]
    raw = _text_value(value)
    if raw is None:
        return fallback
    mapping = bairros_data["mapeamentoValoresOriginais"]
    if raw in mapping:
        return mapping[raw]
    if raw.upper() in mapping:
        return mapping[raw.upper()]
    key = _normalizar_chave_bairro(raw, bairros_data["normalizacao"])
    return bairros_data["aliasPorChaveNormalizada"].get(key, fallback)


def _regra_contem_matches(raw: str | None, valor: str) -> bool:
    if raw is None:
        return False
    return valor.casefold() in raw.casefold()


def _classificar_linha(
    *,
    natureza_raw: str | None,
    rubrica_raw: str | None,
    tipo_local_raw: str | None,
    bairro_raw: str | None,
    references: ReferenceData,
) -> tuple[str, bool, str, str, bool, bool]:
    dicionario = references.dicionario
    fallback = dicionario["fallback"]
    mapeamento_naturezas = dicionario["mapeamentoNaturezas"]
    naturezas_por_id = {item["id"]: item for item in dicionario["naturezas"]}
    categorias_sensiveis = references.categorias_sensiveis
    natureza_nao_classificada = True
    natureza_id = fallback["naturezaId"]
    if natureza_raw is not None and natureza_raw in mapeamento_naturezas:
        natureza_id = mapeamento_naturezas[natureza_raw]
        natureza_nao_classificada = natureza_id == fallback["naturezaId"]
    categoria_id = naturezas_por_id[natureza_id]["categoriaId"]
    for regra in dicionario.get("regrasEspeciais", []):
        if regra.get("operador") == "contem" and _regra_contem_matches(rubrica_raw, regra["valor"]):
            categoria_id = regra["categoriaId"]
    sensivel = categoria_id in categorias_sensiveis

    tipo_local_id = fallback["tipoLocalId"]
    if tipo_local_raw is not None:
        tipo_local_id = dicionario["mapeamentoTiposLocal"].get(
            tipo_local_raw, fallback["tipoLocalId"]
        )
    bairro_id = map_bairro(bairro_raw, references.bairros)
    return (
        categoria_id,
        sensivel,
        tipo_local_id,
        bairro_id,
        natureza_nao_classificada,
        bairro_id == references.bairros["fallback"]["id"],
    )


def prepare_frame(
    frame: pl.DataFrame,
    *,
    ano_arquivo: int,
    data_extracao: date,
    references: ReferenceData | None = None,
    polygon: BaseGeometry | None = None,
    h3_resolution: int = H3_RESOLUTION,
) -> PreparedYear:
    refs = references or load_references()
    geom = polygon or load_sao_carlos_polygon()
    normalized = normalize_columns(frame)
    linhas_origem = normalized.height
    normalized = normalized.with_columns(
        pl.col("codigo_ibge")
        .cast(pl.String)
        .str.strip_chars()
        .str.replace(r"\.0$", "")
        .alias("codigo_ibge")
    )
    normalized = normalized.filter(pl.col("codigo_ibge") == MUNICIPIO_IBGE)
    columns = {name: normalized[name].to_list() for name in normalized.columns}

    qualidade = {
        "linhasOrigem": linhas_origem,
        "linhasOutrasCidades": linhas_origem - normalized.height,
        "linhasSaoCarlos": normalized.height,
        "municipioCircunscricaoDivergente": 0,
        "registrosSemData": 0,
        "registrosForaCobertura": 0,
        "registrosComCoordenadaValida": 0,
        "registrosSemCoordenadaValida": 0,
        "coordenadasAusentes": 0,
        "coordenadasNaoNumericas": 0,
        "coordenadasZero": 0,
        "coordenadasForaFaixa": 0,
        "coordenadasForaMunicipio": 0,
        "registrosBairroNaoClassificado": 0,
        "registrosNaturezaNaoClassificada": 0,
    }
    record_rows: dict[str, list[Any]] = {name: [] for name in RECORD_SCHEMA}
    data_inicial = date.fromisoformat(DATA_INICIAL_PUBLICA)
    bairro_fallback = refs.bairros["fallback"]["id"]

    for index in range(len(normalized)):
        municipio_circ = _text_value(columns["municipio_circunscricao"][index])
        if municipio_circ is None or municipio_circ.upper() != "S.CARLOS":
            qualidade["municipioCircunscricaoDivergente"] += 1

        raw_date = columns["data_ocorrencia"][index]
        parsed_date = parse_date(raw_date)
        if parsed_date is None:
            qualidade["registrosSemData"] += 1
            date_status = "sem_data"
        elif parsed_date < data_inicial or parsed_date > data_extracao:
            qualidade["registrosForaCobertura"] += 1
            date_status = "fora_cobertura"
        else:
            date_status = "valida"

        coord = classify_coordinate(
            columns["latitude"][index],
            columns["longitude"][index],
            geom,
            h3_resolution=h3_resolution,
        )
        if coord.status == "valida":
            qualidade["registrosComCoordenadaValida"] += 1
        else:
            qualidade["registrosSemCoordenadaValida"] += 1
            status_key = {
                "ausente": "coordenadasAusentes",
                "nao_numerica": "coordenadasNaoNumericas",
                "zero": "coordenadasZero",
                "fora_faixa": "coordenadasForaFaixa",
                "fora_municipio": "coordenadasForaMunicipio",
            }[coord.status]
            qualidade[status_key] += 1

        natureza_raw = _text_value(columns["natureza_apurada"][index])
        rubrica_raw = _text_value(columns["rubrica"][index])
        tipo_local_raw = _text_value(columns["tipo_local"][index])
        bairro_raw = _text_value(columns["bairro"][index])
        (
            categoria_id,
            sensivel,
            tipo_local_id,
            bairro_id,
            natureza_nc,
            bairro_nc,
        ) = _classificar_linha(
            natureza_raw=natureza_raw,
            rubrica_raw=rubrica_raw,
            tipo_local_raw=tipo_local_raw,
            bairro_raw=bairro_raw,
            references=refs,
        )
        if natureza_nc:
            qualidade["registrosNaturezaNaoClassificada"] += 1
        if bairro_id == bairro_fallback:
            qualidade["registrosBairroNaoClassificado"] += 1

        if date_status != "valida":
            continue
        assert parsed_date is not None
        record_rows["data"].append(parsed_date)
        record_rows["ano_ocorrencia"].append(parsed_date.year)
        record_rows["dia_indice"].append((parsed_date - DAY_ZERO).days)
        record_rows["mes"].append(parsed_date.strftime("%Y-%m"))
        record_rows["categoria_id"].append(categoria_id)
        record_rows["sensivel"].append(sensivel)
        record_rows["tipo_local_id"].append(tipo_local_id)
        record_rows["bairro_id"].append(bairro_id)
        record_rows["celula_id"].append(coord.celula_id)
        record_rows["coordenada_valida"].append(coord.status == "valida")

    records = pl.DataFrame(record_rows, schema=RECORD_SCHEMA)
    return PreparedYear(ano_arquivo=ano_arquivo, records=records, qualidade=qualidade)


def run_etl(
    frames_by_year: dict[int, pl.DataFrame],
    *,
    data_extracao: date,
    references: ReferenceData | None = None,
    polygon: BaseGeometry | None = None,
    h3_resolution: int = H3_RESOLUTION,
) -> ETLResult:
    from datacrime.validations import ensure_schema_or_raise

    for ano in sorted(frames_by_year):
        ensure_schema_or_raise(frames_by_year[ano], ano)

    refs = references or load_references()
    geom = polygon or load_sao_carlos_polygon()
    prepared = [
        prepare_frame(
            frames_by_year[ano],
            ano_arquivo=ano,
            data_extracao=data_extracao,
            references=refs,
            polygon=geom,
            h3_resolution=h3_resolution,
        )
        for ano in sorted(frames_by_year)
    ]
    if prepared:
        records = pl.concat([item.records for item in prepared], how="vertical")
    else:
        records = pl.DataFrame(schema=RECORD_SCHEMA)
    return ETLResult(
        records=records,
        qualidade_por_arquivo={item.ano_arquivo: item.qualidade for item in prepared},
        data_extracao=data_extracao,
    )


def read_ssp_xlsx(path: Path, ano: int) -> pl.DataFrame:
    """Lê as duas abas de dados anuais (JAN-JUN e JUL-DEZ) com Calamine."""
    sheets = [f"JAN-JUN_{ano}", f"JUL-DEZ_{ano}"]
    result = pl.read_excel(path, sheet_name=sheets, engine="calamine")
    if isinstance(result, dict):
        frames = [result[name] for name in sheets]
    else:
        frames = [result]
    return pl.concat(frames, how="vertical_relaxed")
