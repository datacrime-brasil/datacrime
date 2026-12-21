"""Testes mínimos de instalação, dependências e execução do CLI."""

from __future__ import annotations

import subprocess
import sys

import h3
import polars as pl
import pytest
import shapely

from datacrime import __version__
from datacrime.cli import check_env, main
from datacrime.config import BAIRROS_PATH, DICIONARIO_PATH, POLITICA_PRIVACIDADE_PATH


def test_dependencias_principais_importam() -> None:
    assert pl.__version__
    assert h3.__version__
    assert shapely.__version__


def test_h3_resolucao_9_funciona() -> None:
    cell = h3.latlng_to_cell(-22.0174, -47.8908, 9)
    assert h3.get_resolution(cell) == 9


def test_arquivos_de_referencia_existem() -> None:
    assert DICIONARIO_PATH.is_file()
    assert BAIRROS_PATH.is_file()
    assert POLITICA_PRIVACIDADE_PATH.is_file()


def test_check_env() -> None:
    assert check_env() == 0


def test_cli_version(capsys) -> None:  # type: ignore[no-untyped-def]
    with pytest.raises(SystemExit) as exc_info:
        main(["--version"])
    assert exc_info.value.code == 0
    captured = capsys.readouterr()
    assert __version__ in captured.out


def test_cli_executa_como_modulo() -> None:
    result = subprocess.run(
        [sys.executable, "-m", "datacrime", "--version"],
        check=False,
        capture_output=True,
        text=True,
    )
    assert result.returncode == 0
    assert __version__ in result.stdout
