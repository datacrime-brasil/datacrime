"""CLI mínimo do pipeline.

Os subcomandos de download, ETL e validação serão adicionados nas issues
#10, #11, #13 e #14.
"""

from __future__ import annotations

import argparse
import sys

from datacrime import __version__
from datacrime.config import (
    BAIRROS_PATH,
    DICIONARIO_PATH,
    POLITICA_PRIVACIDADE_PATH,
    PRIMEIRO_ANO,
)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="datacrime",
        description="Pipeline de dados do DataCrime (São Carlos).",
    )
    parser.add_argument("--version", action="version", version=f"datacrime {__version__}")
    subparsers = parser.add_subparsers(dest="command")

    subparsers.add_parser(
        "check-env",
        help="Verifica dependências e arquivos de referência da Fase 0.",
    )
    return parser


def check_env() -> int:
    import fastexcel  # noqa: F401
    import h3
    import polars as pl
    import shapely

    required = {
        "dicionário": DICIONARIO_PATH,
        "bairros": BAIRROS_PATH,
        "política de privacidade": POLITICA_PRIVACIDADE_PATH,
    }
    missing = [f"{label}: {path}" for label, path in required.items() if not path.is_file()]

    print(f"Python: {sys.version.split()[0]}")
    print(f"Polars: {pl.__version__}")
    print(f"h3: {h3.__version__}")
    print(f"Shapely: {shapely.__version__}")
    print(f"Primeiro ano configurado: {PRIMEIRO_ANO}")

    if missing:
        print("Arquivos ausentes:", file=sys.stderr)
        for item in missing:
            print(f"- {item}", file=sys.stderr)
        return 1

    print("Ambiente OK.")
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)

    if args.command == "check-env":
        return check_env()

    parser.print_help()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
