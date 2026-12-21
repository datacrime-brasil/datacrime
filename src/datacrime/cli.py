"""CLI mínimo do pipeline.

Os subcomandos de download, ETL e validação serão adicionados nas issues
#10, #11, #13 e #14.
"""

from __future__ import annotations

import argparse
import sys
from datetime import date
from pathlib import Path

from datacrime import __version__
from datacrime.config import (
    BAIRROS_PATH,
    DICIONARIO_PATH,
    ESTADO_PATH,
    POLITICA_PRIVACIDADE_PATH,
    PRIMEIRO_ANO,
    RAW_DATA_DIR,
)
from datacrime.downloader import (
    UrllibHttpClient,
    load_state,
    run_downloads,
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

    download = subparsers.add_parser(
        "download",
        help="Baixa XLSX da SSP-SP apenas para anos novos/alterados.",
    )
    download.add_argument(
        "--anos",
        type=int,
        nargs="+",
        default=None,
        help="Anos específicos a verificar (padrão: ano corrente).",
    )
    download.add_argument(
        "--backfill",
        action="store_true",
        help=f"Verifica todos os anos desde {PRIMEIRO_ANO} até o ano corrente.",
    )
    download.add_argument(
        "--force",
        action="store_true",
        help="Força o redownload de anos já registrados.",
    )
    download.add_argument(
        "--permitir-historico",
        action="store_true",
        help="Permite sobrescrever ano histórico alterado após revisão manual.",
    )
    download.add_argument(
        "--state",
        type=Path,
        default=ESTADO_PATH,
        help="Caminho do arquivo de estado (padrão: data/estado.json).",
    )
    download.add_argument(
        "--cache-dir",
        type=Path,
        default=RAW_DATA_DIR,
        help="Diretório local dos XLSX brutos (padrão: .cache/ssp).",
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


def download_command(args: argparse.Namespace) -> int:
    current_year = date.today().year
    if args.backfill:
        years = list(range(PRIMEIRO_ANO, current_year + 1))
    elif args.anos:
        years = list(args.anos)
    else:
        years = [current_year]

    state = load_state(args.state)
    outcomes = run_downloads(
        years,
        state,
        UrllibHttpClient(),
        state_path=args.state,
        cache_dir=args.cache_dir,
        current_year=current_year,
        force=args.force,
        allow_historical_change=args.permitir_historico,
    )
    requires_review = False
    for outcome in outcomes:
        print(f"{outcome.ano}: {outcome.status} ({outcome.url})")
        if outcome.status == "manual_review":
            requires_review = True
            print(
                f"AVISO: ano histórico {outcome.ano} mudou na SSP; revisão manual "
                "necessária antes de sobrescrever os dados publicados.",
                file=sys.stderr,
            )
    return 2 if requires_review else 0


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)

    if args.command == "check-env":
        return check_env()
    if args.command == "download":
        return download_command(args)

    parser.print_help()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
