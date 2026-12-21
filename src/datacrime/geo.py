"""Malha municipal e agregação geográfica com H3."""

from __future__ import annotations

import json
import math
from dataclasses import dataclass
from pathlib import Path

import h3
import shapely
from shapely.geometry import Point, shape
from shapely.geometry.base import BaseGeometry

from datacrime.config import H3_RESOLUTION, MALHA_SAO_CARLOS_PATH


def load_sao_carlos_polygon(path: Path = MALHA_SAO_CARLOS_PATH) -> BaseGeometry:
    data = json.loads(path.read_text(encoding="utf-8"))
    features = data.get("features") or []
    if len(features) != 1:
        raise ValueError(f"malha municipal deve ter exatamente 1 feição: {path}")
    geometry = shape(features[0]["geometry"])
    if not geometry.is_valid:
        geometry = geometry.buffer(0)
    shapely.prepare(geometry)
    return geometry


@dataclass(frozen=True)
class CoordinateResult:
    status: str
    celula_id: str | None


def classify_coordinate(
    latitude: object,
    longitude: object,
    polygon: BaseGeometry,
    *,
    h3_resolution: int = H3_RESOLUTION,
) -> CoordinateResult:
    """Classifica coordenada e retorna célula H3 apenas quando válida.

    Status possíveis: ``valida``, ``ausente``, ``nao_numerica``, ``zero``,
    ``fora_faixa`` e ``fora_municipio``.
    """
    lat, lat_nonnumeric = _parse_number(latitude)
    lon, lon_nonnumeric = _parse_number(longitude)
    if lat_nonnumeric or lon_nonnumeric:
        return CoordinateResult("nao_numerica", None)
    if lat is None or lon is None:
        return CoordinateResult("ausente", None)
    if lat == 0 and lon == 0:
        return CoordinateResult("zero", None)
    if not (-90 <= lat <= 90 and -180 <= lon <= 180):
        return CoordinateResult("fora_faixa", None)
    if not shapely.covers(polygon, Point(lon, lat)):
        return CoordinateResult("fora_municipio", None)
    cell = h3.latlng_to_cell(lat, lon, h3_resolution)
    return CoordinateResult("valida", cell)


def _parse_number(value: object) -> tuple[float | None, bool]:
    """Retorna (valor, nao_numerico). Nulos/vazios não são não-numéricos."""
    if value is None:
        return None, False
    if isinstance(value, bool):
        return None, True
    if isinstance(value, (int, float)):
        number = float(value)
        if not math.isfinite(number):
            return None, True
        return number, False
    if isinstance(value, str):
        text = value.strip()
        if not text or text.upper() == "NULL":
            return None, False
        try:
            number = float(text.replace(",", "."))
        except ValueError:
            return None, True
        if not math.isfinite(number):
            return None, True
        return number, False
    return None, True
