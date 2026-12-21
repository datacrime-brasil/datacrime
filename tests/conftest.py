"""Fixtures compartilhadas dos testes do pipeline."""

from __future__ import annotations

from pathlib import Path

import polars as pl
import pytest
from shapely.geometry.base import BaseGeometry

from datacrime.geo import load_sao_carlos_polygon
from datacrime.reference import ReferenceData, load_references

FIXTURES_DIR = Path(__file__).parent / "fixtures"


@pytest.fixture(scope="session")
def references() -> ReferenceData:
    return load_references()


@pytest.fixture(scope="session")
def polygon() -> BaseGeometry:
    return load_sao_carlos_polygon()


@pytest.fixture(scope="session")
def frame_2022() -> pl.DataFrame:
    return pl.read_csv(FIXTURES_DIR / "ssp_2022_sintetico.csv", infer_schema_length=0)


@pytest.fixture(scope="session")
def frame_2026() -> pl.DataFrame:
    return pl.read_csv(FIXTURES_DIR / "ssp_2026_sintetico.csv", infer_schema_length=0)
