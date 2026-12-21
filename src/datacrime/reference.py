"""Carregamento dos dicionários e da política de privacidade da Fase 0."""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from datacrime.config import (
    BAIRROS_PATH,
    DICIONARIO_PATH,
    POLITICA_PRIVACIDADE_PATH,
)


@dataclass(frozen=True)
class ReferenceData:
    dicionario: dict[str, Any]
    bairros: dict[str, Any]
    politica: dict[str, Any]

    @property
    def categorias_sensiveis(self) -> frozenset[str]:
        return frozenset(self.politica["categoriasSensiveis"])

    @property
    def categorias_por_id(self) -> dict[str, dict[str, Any]]:
        return {categoria["id"]: categoria for categoria in self.dicionario["categorias"]}

    @property
    def tipos_local_por_id(self) -> dict[str, dict[str, Any]]:
        return {tipo["id"]: tipo for tipo in self.dicionario["tiposLocal"]}

    @property
    def bairros_por_id(self) -> dict[str, dict[str, Any]]:
        return {bairro["id"]: bairro for bairro in self.bairros["bairros"]}

    def validar_consistencia(self) -> None:
        """Falha se dicionário e política estiverem dessincronizados."""
        sensitive_dict = {
            categoria["id"] for categoria in self.dicionario["categorias"] if categoria["sensivel"]
        }
        if sensitive_dict != set(self.politica["categoriasSensiveis"]):
            raise ValueError("Categorias sensíveis divergem entre dicionário e política")
        categorias_ids = set(self.categorias_por_id)
        for categoria_id in self.categorias_sensiveis:
            if categoria_id not in categorias_ids:
                raise ValueError(f"Categoria sensível desconhecida: {categoria_id}")
        for natureza in self.dicionario["naturezas"]:
            if natureza["categoriaId"] not in categorias_ids:
                raise ValueError(f"Natureza com categoria inexistente: {natureza['id']}")
        fallback = self.dicionario["fallback"]
        if fallback["categoriaId"] not in self.politica["categoriasSensiveis"]:
            raise ValueError("Fallback de natureza deve ser sensível")
        if fallback["tipoLocalId"] not in self.tipos_local_por_id:
            raise ValueError("Fallback de tipo de local inexistente")
        if self.bairros["fallback"]["id"] in self.bairros_por_id:
            raise ValueError("Fallback de bairro não deve estar na lista canônica")


def _load_json(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))


def load_references(
    *,
    dicionario_path: Path = DICIONARIO_PATH,
    bairros_path: Path = BAIRROS_PATH,
    politica_path: Path = POLITICA_PRIVACIDADE_PATH,
) -> ReferenceData:
    references = ReferenceData(
        dicionario=_load_json(dicionario_path),
        bairros=_load_json(bairros_path),
        politica=_load_json(politica_path),
    )
    references.validar_consistencia()
    return references
