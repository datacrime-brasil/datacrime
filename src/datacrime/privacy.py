"""Validação fail-closed dos arquivos públicos contra a política de privacidade."""

from __future__ import annotations

import json
import re

import h3

from datacrime.reference import ReferenceData

MES_RE = re.compile(r"^\d{4}-(0[1-9]|1[0-2])$")
TAMANHOS_ESQUEMA = {
    "totaisMunicipio": 3,
    "celulas": 5,
    "bairros": 4,
    "recortesAmplos": 3,
}


class PrivacyViolation(ValueError):
    """Conteúdo público viola a política de privacidade."""


def _falhar(mensagem: str) -> None:
    raise PrivacyViolation(mensagem)


def _chaves_proibidas_no_conteudo(documento: dict, references: ReferenceData) -> None:
    texto = json.dumps(documento, ensure_ascii=False)
    for proibida in references.politica.get("colunasBrutasProibidas", []):
        padrao = rf"(?<![A-Za-z0-9_]){re.escape(proibida)}(?![A-Za-z0-9_])"
        if re.search(padrao, texto):
            _falhar(f"coluna bruta proibida encontrada no JSON público: {proibida}")


def validate_public_year(documento: dict, references: ReferenceData) -> None:
    """Valida um JSON anual público; lança PrivacyViolation se violar a política."""
    politica = references.politica
    permitidas = set(politica["chavesTopoPermitidas"])
    chaves = set(documento)
    if chaves - permitidas:
        _falhar(f"chaves de topo não permitidas: {sorted(chaves - permitidas)}")
    if chaves != permitidas:
        _falhar(f"chaves de topo ausentes: {sorted(permitidas - chaves)}")
    _chaves_proibidas_no_conteudo(documento, references)

    categorias = references.categorias_por_id
    sensiveis = references.categorias_sensiveis
    tipos = references.tipos_local_por_id
    bairros = references.bairros_por_id
    bairro_fallback = references.bairros["fallback"]["id"]
    limiares = politica["limiares"]

    for cubo, tamanho in TAMANHOS_ESQUEMA.items():
        entradas = documento.get(cubo, [])
        if not isinstance(entradas, list):
            _falhar(f"cubo {cubo} deve ser uma lista")
        for entrada in entradas:
            if not isinstance(entrada, list) or len(entrada) != tamanho:
                _falhar(f"entrada com tamanho inválido em {cubo}: {entrada!r}")
            if any(valor is None for valor in entrada):
                _falhar(f"entrada contém null em {cubo}: {entrada!r}")

    for dia, categoria_id, total in documento["totaisMunicipio"]:
        _validar_dia(dia)
        if categoria_id not in categorias:
            _falhar(f"categoriaId inexistente em totaisMunicipio: {categoria_id}")
        _validar_total(total, "totaisMunicipio")
        if categoria_id in sensiveis and total < limiares["categoriaSensivel"]:
            _falhar(f"total sensível abaixo do limiar em totaisMunicipio: {categoria_id}={total}")

    for dia, celula_id, categoria_id, tipo_local_id, total in documento["celulas"]:
        _validar_dia(dia)
        _validar_texto_id(celula_id, "celulaId")
        if not isinstance(celula_id, str):
            _falhar("celulaId deve ser string")
        try:
            resolucao = h3.get_resolution(celula_id)
        except Exception as exc:  # noqa: BLE001
            raise PrivacyViolation(f"celulaId H3 inválido: {celula_id}") from exc
        if resolucao < politica["cubosPublicos"]["celulas"]["resolucaoH3Minima"]:
            _falhar(f"célula H3 abaixo da resolução mínima: {celula_id}")
        if categoria_id not in categorias:
            _falhar(f"categoriaId inexistente em celulas: {categoria_id}")
        if categoria_id in sensiveis:
            _falhar(f"categoria sensível em celulas: {categoria_id}")
        if tipo_local_id not in tipos:
            _falhar(f"tipoLocalId inexistente em celulas: {tipo_local_id}")
        _validar_total(total, "celulas")
        if total < limiares["celula"]:
            _falhar(f"célula abaixo do limiar em celulas: {celula_id}={total}")

    for dia, bairro_id, categoria_id, total in documento["bairros"]:
        _validar_dia(dia)
        _validar_texto_id(bairro_id, "bairroId")
        if bairro_id == bairro_fallback or bairro_id not in bairros:
            _falhar(f"bairroId inválido ou fallback em bairros: {bairro_id}")
        if categoria_id not in categorias:
            _falhar(f"categoriaId inexistente em bairros: {categoria_id}")
        if categoria_id in sensiveis:
            _falhar(f"categoria sensível em bairros: {categoria_id}")
        _validar_total(total, "bairros")
        if total < limiares["bairro"]:
            _falhar(f"bairro abaixo do limiar em bairros: {bairro_id}={total}")

    for mes, categoria_id, total in documento["recortesAmplos"]:
        if not isinstance(mes, str) or not MES_RE.match(mes):
            _falhar(f"mês inválido em recortesAmplos: {mes!r}")
        if categoria_id not in categorias:
            _falhar(f"categoriaId inexistente em recortesAmplos: {categoria_id}")
        if categoria_id not in sensiveis:
            _falhar(f"categoria não sensível em recortesAmplos: {categoria_id}")
        _validar_total(total, "recortesAmplos")
        if total < limiares["categoriaSensivel"]:
            _falhar(f"total sensível abaixo do limiar em recortesAmplos: {categoria_id}")

    if documento["ano"] != int(documento["ano"]) or documento["ano"] < 2000:
        _falhar(f"ano inválido: {documento['ano']!r}")


def validate_index(documento: dict, references: ReferenceData) -> None:
    """Validação mínima do índice contra dados brutos proibidos."""
    _chaves_proibidas_no_conteudo(documento, references)
    if not isinstance(documento.get("anos"), dict) or not documento["anos"]:
        _falhar("indice.json sem anos disponíveis")


def _validar_dia(valor: object) -> None:
    if not isinstance(valor, int) or isinstance(valor, bool) or valor < 0:
        _falhar(f"diaDoAno inválido: {valor!r}")


def _validar_total(valor: object, cubo: str) -> None:
    if not isinstance(valor, int) or isinstance(valor, bool) or valor <= 0:
        _falhar(f"total inválido em {cubo}: {valor!r}")


def _validar_texto_id(valor: object, campo: str) -> None:
    if not isinstance(valor, str) or not valor:
        _falhar(f"{campo} inválido: {valor!r}")
