"""Validações de esquema e anomalias do pipeline (#14).

As mensagens e métricas geradas aqui são agregadas e nunca incluem microdados,
coordenadas exatas, endereços ou identificadores de boletins.
"""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from datetime import date
from pathlib import Path
from typing import Any

import polars as pl

from datacrime.etl import (
    COLUMN_ALIASES,
    ETLResult,
    SchemaError,
    normalize_columns,
    parse_date,
)
from datacrime.geo import parse_number

# Cabeçalhos conhecidos nos XLSX 2022–2026 (inclui colunas não usadas no ETL).
KNOWN_COLUMNS = frozenset(COLUMN_ALIASES) | frozenset(
    {
        "NOME_DEPARTAMENTO",
        "NOME_SECCIONAL",
        "NOME_DELEGACIA",
        "NUM_BO",
        "ANO_BO",
        "HORA_OCORRENCIA_BO",
        "DESCR_SUBTIPOLOCAL",
        "LOGRADOURO",
        "NUMERO_LOGRADOURO",
        "DESCR_CONDUTA",
        "MES_ESTATISTICA",
        "ANO_ESTATISTICA",
        "CMD",
        "BTL",
        "CIA",
    }
)


class SchemaValidationError(ValueError):
    """Erro crítico de esquema detectado antes do processamento."""

    def __init__(self, anomalias: list[Anomaly]) -> None:
        self.anomalias = anomalias
        super().__init__("; ".join(a.mensagem for a in anomalias))


@dataclass(frozen=True)
class Anomaly:
    codigo: str
    severidade: str  # "critica" | "aviso"
    mensagem: str
    metricas: dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        return {
            "codigo": self.codigo,
            "severidade": self.severidade,
            "mensagem": self.mensagem,
            "metricas": self.metricas,
        }


@dataclass
class ValidationReport:
    anomalias: list[Anomaly] = field(default_factory=list)

    @property
    def criticas(self) -> list[Anomaly]:
        return [anomalia for anomalia in self.anomalias if anomalia.severidade == "critica"]

    @property
    def avisos(self) -> list[Anomaly]:
        return [anomalia for anomalia in self.anomalias if anomalia.severidade == "aviso"]

    @property
    def bloqueado(self) -> bool:
        return bool(self.criticas)

    def to_dict(self) -> dict[str, Any]:
        return {
            "bloqueado": self.bloqueado,
            "totalAnomalias": len(self.anomalias),
            "totalCriticas": len(self.criticas),
            "totalAvisos": len(self.avisos),
            "anomalias": [anomalia.to_dict() for anomalia in self.anomalias],
        }

    def resumo(self) -> str:
        linhas = [
            f"Validação: {len(self.criticas)} crítica(s), {len(self.avisos)} aviso(s); "
            f"bloqueado={self.bloqueado}"
        ]
        for anomalia in self.anomalias:
            linhas.append(f"- [{anomalia.severidade}] {anomalia.codigo}: {anomalia.mensagem}")
        return "\n".join(linhas)


def _texto(value: object) -> str | None:
    if value is None:
        return None
    text = str(value).strip()
    return text if text else None


def validate_raw_schema(frame: pl.DataFrame, ano: int) -> list[Anomaly]:
    """Valida colunas e tipos mínimos antes de processar um ano."""
    anomalias: list[Anomaly] = []
    desconhecidas = sorted(
        coluna for coluna in frame.columns if coluna.strip() not in KNOWN_COLUMNS
    )
    if desconhecidas:
        anomalias.append(
            Anomaly(
                codigo="colunas_desconhecidas",
                severidade="aviso",
                mensagem=f"Colunas não previstas no arquivo de {ano}: {', '.join(desconhecidas)}",
                metricas={"ano": ano, "quantidade": len(desconhecidas)},
            )
        )
    try:
        normalized = normalize_columns(frame)
    except SchemaError as exc:
        anomalias.append(
            Anomaly(
                codigo="esquema_colunas",
                severidade="critica",
                mensagem=f"Esquema inválido no arquivo de {ano}: {exc}",
                metricas={"ano": ano},
            )
        )
        return anomalias

    tamanho = normalized.height
    for campo in ("codigo_ibge", "municipio_circunscricao", "natureza_apurada"):
        valores = normalized[campo]
        totalmente_vazia = valores.null_count() == tamanho
        if not totalmente_vazia:
            amostra = [_texto(v) for v in valores.drop_nulls().head(1000).to_list()]
            totalmente_vazia = not any(amostra)
        if totalmente_vazia:
            anomalias.append(
                Anomaly(
                    codigo="valores_obrigatorios_ausentes",
                    severidade="critica",
                    mensagem=f"Coluna obrigatória {campo} está totalmente vazia em {ano}",
                    metricas={"ano": ano, "campo": campo},
                )
            )

    amostra_datas = normalized["data_ocorrencia"].drop_nulls().head(5000).to_list()
    nao_vazias = [valor for valor in amostra_datas if _texto(valor) is not None]
    parseaveis = sum(1 for valor in amostra_datas if parse_date(valor) is not None)
    if nao_vazias and parseaveis == 0:
        anomalias.append(
            Anomaly(
                codigo="esquema_tipo_data",
                severidade="critica",
                mensagem=f"Nenhuma data de ocorrência parseável no arquivo de {ano}",
                metricas={
                    "ano": ano,
                    "valoresAmostrados": len(nao_vazias),
                    "datasParseaveis": 0,
                },
            )
        )

    for campo in ("latitude", "longitude"):
        amostra = normalized[campo].drop_nulls().head(5000).to_list()
        nao_vazios = [valor for valor in amostra if _texto(valor) is not None]
        numericos = 0
        for valor in amostra:
            numero, nao_numerico = parse_number(valor)
            if not nao_numerico and numero is not None:
                numericos += 1
        if nao_vazios and numericos == 0:
            anomalias.append(
                Anomaly(
                    codigo="esquema_tipo_coordenada",
                    severidade="critica",
                    mensagem=f"Nenhum valor numérico em {campo} no arquivo de {ano}",
                    metricas={
                        "ano": ano,
                        "campo": campo,
                        "valoresAmostrados": len(nao_vazios),
                        "valoresNumericos": 0,
                    },
                )
            )
    return anomalias


def ensure_schema_or_raise(frame: pl.DataFrame, ano: int) -> list[Anomaly]:
    anomalias = validate_raw_schema(frame, ano)
    criticas = [anomalia for anomalia in anomalias if anomalia.severidade == "critica"]
    if criticas:
        raise SchemaValidationError(criticas)
    return anomalias


def extract_historical_reviews(state: dict[str, Any] | None) -> list[int]:
    if not state:
        return []
    revisoes = state.get("revisoesPendentes") or {}
    anos: list[int] = []
    for chave in revisoes:
        try:
            anos.append(int(chave))
        except TypeError, ValueError:
            continue
    return sorted(anos)


def load_baseline(path: Path | None) -> dict[str, Any] | None:
    if path is None or not path.is_file():
        return None
    data = json.loads(path.read_text(encoding="utf-8"))
    return data if isinstance(data, dict) else None


def _parse_iso_date(value: object) -> date | None:
    if not isinstance(value, str) or not value:
        return None
    try:
        return date.fromisoformat(value[:10])
    except ValueError:
        return None


def detect_anomalies(
    result: ETLResult,
    *,
    data_extracao: date,
    baseline: dict[str, Any] | None = None,
    revisoes_historicas: list[int] | None = None,
    limiar_variacao_registros: float = 0.30,
    limiar_aumento_coordenadas_invalidas: float = 0.10,
    dias_sem_avanco: int = 7,
    dias_defasagem_maxima: int = 90,
) -> list[Anomaly]:
    """Detecta anomalias críticas/avisos comparando com metadados anteriores."""
    anomalias: list[Anomaly] = []
    for ano in sorted(set(revisoes_historicas or [])):
        anomalias.append(
            Anomaly(
                codigo="ano_historico_alterado",
                severidade="critica",
                mensagem=(
                    f"Arquivo do ano histórico {ano} mudou na SSP e está pendente "
                    "de revisão manual antes de publicar"
                ),
                metricas={"ano": ano},
            )
        )

    qualidade_atual = result.qualidade_por_arquivo
    qualidade_anterior = (baseline or {}).get("qualidadePorArquivo") or {}
    for ano, atual in sorted(qualidade_atual.items()):
        anterior = qualidade_anterior.get(str(ano))
        if not isinstance(anterior, dict):
            continue
        linhas_antigas = int(anterior.get("linhasSaoCarlos", 0))
        linhas_atuais = int(atual.get("linhasSaoCarlos", 0))
        if linhas_antigas > 0:
            variacao = (linhas_atuais - linhas_antigas) / linhas_antigas
            if abs(variacao) > limiar_variacao_registros:
                anomalias.append(
                    Anomaly(
                        codigo="variacao_brusca_registros",
                        severidade="critica",
                        mensagem=(
                            f"Variação brusca de registros de São Carlos em {ano}: "
                            f"{linhas_antigas} -> {linhas_atuais} "
                            f"({variacao:+.1%})"
                        ),
                        metricas={
                            "ano": ano,
                            "linhasAnteriores": linhas_antigas,
                            "linhasAtuais": linhas_atuais,
                            "variacaoRelativa": round(variacao, 4),
                        },
                    )
                )
            invalidas_antigas = int(anterior.get("registrosSemCoordenadaValida", 0))
            invalidas_atuais = int(atual.get("registrosSemCoordenadaValida", 0))
            taxa_antiga = invalidas_antigas / linhas_antigas
            taxa_atual = invalidas_atuais / linhas_atuais if linhas_atuais > 0 else 0.0
            if taxa_atual - taxa_antiga > limiar_aumento_coordenadas_invalidas:
                anomalias.append(
                    Anomaly(
                        codigo="aumento_coordenadas_invalidas",
                        severidade="critica",
                        mensagem=(
                            f"Aumento anormal de coordenadas inválidas em {ano}: "
                            f"{taxa_antiga:.1%} -> {taxa_atual:.1%}"
                        ),
                        metricas={
                            "ano": ano,
                            "taxaAnterior": round(taxa_antiga, 4),
                            "taxaAtual": round(taxa_atual, 4),
                            "aumento": round(taxa_atual - taxa_antiga, 4),
                        },
                    )
                )

    ultima_data_atual = (
        max(result.records["data"].to_list()) if not result.records.is_empty() else None
    )
    baseline_fim = _parse_iso_date(((baseline or {}).get("cobertura") or {}).get("fim"))
    baseline_extracao = _parse_iso_date((baseline or {}).get("dataExtracao"))
    if ultima_data_atual is not None and baseline_fim is not None:
        if ultima_data_atual <= baseline_fim:
            dias_desde_anterior = (
                (data_extracao - baseline_extracao).days if baseline_extracao is not None else None
            )
            if dias_desde_anterior is None or dias_desde_anterior >= dias_sem_avanco:
                anomalias.append(
                    Anomaly(
                        codigo="sem_avanco_data_maxima",
                        severidade="critica",
                        mensagem=(
                            "A data máxima coberta não avançou em relação à extração "
                            f"anterior ({baseline_fim.isoformat()})"
                        ),
                        metricas={
                            "ultimaDataAnterior": baseline_fim.isoformat(),
                            "ultimaDataAtual": ultima_data_atual.isoformat(),
                            "diasDesdeExtracaoAnterior": dias_desde_anterior,
                        },
                    )
                )
    elif ultima_data_atual is not None:
        defasagem = (data_extracao - ultima_data_atual).days
        if defasagem > dias_defasagem_maxima:
            anomalias.append(
                Anomaly(
                    codigo="defasagem_data_maxima",
                    severidade="aviso",
                    mensagem=(
                        f"Última data coberta ({ultima_data_atual.isoformat()}) está "
                        f"há {defasagem} dias da extração"
                    ),
                    metricas={"ultimaData": ultima_data_atual.isoformat(), "dias": defasagem},
                )
            )
    return anomalias


def build_report(
    result: ETLResult,
    *,
    data_extracao: date,
    baseline: dict[str, Any] | None = None,
    revisoes_historicas: list[int] | None = None,
    schema_anomalies: list[Anomaly] | None = None,
    **kwargs: Any,
) -> ValidationReport:
    anomalias = list(schema_anomalies or [])
    anomalias.extend(
        detect_anomalies(
            result,
            data_extracao=data_extracao,
            baseline=baseline,
            revisoes_historicas=revisoes_historicas,
            **kwargs,
        )
    )
    return ValidationReport(anomalias=anomalias)
