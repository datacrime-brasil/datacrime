"""Salvaguardas de repositório: nenhum dado bruto ou LFS versionado."""

from __future__ import annotations

import subprocess

from datacrime.config import ROOT_DIR


def test_nenhum_xlsx_ou_lfs_versionado() -> None:
    result = subprocess.run(
        ["git", "ls-files"],
        cwd=ROOT_DIR,
        check=True,
        capture_output=True,
        text=True,
    )
    arquivos = result.stdout.splitlines()
    assert not [a for a in arquivos if a.lower().endswith((".xlsx", ".xls"))]
    assert not [a for a in arquivos if a.lower().endswith(".xlsb")]
    if ".gitattributes" in arquivos:
        conteudo = (ROOT_DIR / ".gitattributes").read_text(encoding="utf-8").lower()
        assert "filter=lfs" not in conteudo
