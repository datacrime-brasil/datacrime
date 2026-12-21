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
    HEARTBEAT_PATH,
    INDICE_PATH,
    POLITICA_PRIVACIDADE_PATH,
    PRIMEIRO_ANO,
    PUBLIC_DATA_DIR,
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
    download.add_argument(
        "--reportar-issue",
        action="store_true",
        help="Em revisão manual de ano histórico, abrir issue no GitHub.",
    )

    heartbeat = subparsers.add_parser(
        "heartbeat",
        help="Grava public/data/heartbeat.json com a última execução bem-sucedida.",
    )
    heartbeat.add_argument(
        "--index",
        type=Path,
        default=INDICE_PATH,
        help="Caminho alternativo do indice.json.",
    )
    heartbeat.add_argument(
        "--output",
        type=Path,
        default=HEARTBEAT_PATH,
        help="Caminho de saída do heartbeat.json.",
    )

    etl = subparsers.add_parser(
        "etl",
        help="Gera JSONs anuais públicos e indice.json a partir dos XLSX em cache.",
    )
    etl.add_argument(
        "--xlsx-dir",
        type=Path,
        default=RAW_DATA_DIR,
        help="Diretório com os XLSX SPDadosCriminais_AAAA.xlsx (padrão: .cache/ssp).",
    )
    etl.add_argument(
        "--output-dir",
        type=Path,
        default=PUBLIC_DATA_DIR,
        help="Diretório de saída dos JSONs públicos (padrão: public/data).",
    )
    etl.add_argument(
        "--anos",
        type=int,
        nargs="+",
        default=None,
        help="Anos específicos a processar (padrão: todos os XLSX encontrados).",
    )
    etl.add_argument(
        "--data-extracao",
        default=None,
        help="Data de extração ISO (AAAA-MM-DD) usada como limite de cobertura.",
    )
    etl.add_argument(
        "--reportar-issue",
        action="store_true",
        help="Em anomalia crítica, abrir issue no GitHub via GH_TOKEN/GITHUB_TOKEN.",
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
    review_outcomes = []
    for outcome in outcomes:
        print(f"{outcome.ano}: {outcome.status} ({outcome.url})")
        if outcome.status == "manual_review":
            requires_review = True
            review_outcomes.append(outcome)
            print(
                f"AVISO: ano histórico {outcome.ano} mudou na SSP; revisão manual "
                "necessária antes de sobrescrever os dados publicados.",
                file=sys.stderr,
            )
    if requires_review:
        from datacrime.validations import Anomaly, ValidationReport

        report = ValidationReport(
            anomalias=[
                Anomaly(
                    codigo="ano_historico_alterado",
                    severidade="critica",
                    mensagem=(
                        f"Arquivo do ano histórico {outcome.ano} mudou na SSP e está "
                        "pendente de revisão manual antes de publicar"
                    ),
                    metricas={
                        "ano": outcome.ano,
                        "etag": outcome.etag,
                        "lastModified": outcome.last_modified,
                        "tamanho": outcome.tamanho,
                    },
                )
                for outcome in review_outcomes
            ]
        )
        _report_critical(report, args, date.today())
    return 2 if requires_review else 0


def _workflow_url() -> str | None:
    import os

    server = os.environ.get("GITHUB_SERVER_URL")
    repo = os.environ.get("GITHUB_REPOSITORY")
    run_id = os.environ.get("GITHUB_RUN_ID")
    if server and repo and run_id:
        return f"{server}/{repo}/actions/runs/{run_id}"
    return None


def _report_critical(report, args: argparse.Namespace, data_extracao: date) -> None:
    print(report.resumo(), file=sys.stderr)
    if not getattr(args, "reportar_issue", False):
        return
    from datacrime.notifications import (
        GitHubIssueClient,
        ensure_anomaly_issue,
        token_from_environment,
    )

    token = token_from_environment()
    if not token:
        print(
            "AVISO: --reportar-issue solicitado, mas GH_TOKEN/GITHUB_TOKEN não está definido.",
            file=sys.stderr,
        )
        return
    try:
        resultado = ensure_anomaly_issue(
            report,
            GitHubIssueClient(token),
            data_extracao=data_extracao.isoformat(),
            workflow_url=_workflow_url(),
        )
        print(f"Issue de anomalia: {resultado}", file=sys.stderr)
    except Exception as exc:  # noqa: BLE001
        print(f"AVISO: falha ao abrir issue de anomalia: {exc}", file=sys.stderr)


def etl_command(args: argparse.Namespace) -> int:
    import re

    import polars as pl

    from datacrime.etl import ETLResult, prepare_frame, read_ssp_xlsx
    from datacrime.export_json import write_public_data
    from datacrime.geo import load_sao_carlos_polygon
    from datacrime.reference import load_references
    from datacrime.validations import (
        SchemaValidationError,
        ValidationReport,
        build_report,
        ensure_schema_or_raise,
        extract_historical_reviews,
        load_baseline,
    )

    pattern = re.compile(r"SPDadosCriminais_(\d{4})\.xlsx$")
    paths: dict[int, Path] = {}
    for path in sorted(args.xlsx_dir.glob("SPDadosCriminais_*.xlsx")):
        match = pattern.fullmatch(path.name)
        if match:
            paths[int(match.group(1))] = path
    if args.anos:
        paths = {ano: path for ano, path in paths.items() if ano in set(args.anos)}
    if not paths:
        print(f"Nenhum XLSX encontrado em {args.xlsx_dir}", file=sys.stderr)
        return 1

    data_extracao = date.fromisoformat(args.data_extracao) if args.data_extracao else date.today()
    references = load_references()
    polygon = load_sao_carlos_polygon()
    prepared_records = []
    qualidade_por_arquivo = {}
    for ano, path in sorted(paths.items()):
        frame = read_ssp_xlsx(path, ano)
        try:
            ensure_schema_or_raise(frame, ano)
            preparado = prepare_frame(
                frame,
                ano_arquivo=ano,
                data_extracao=data_extracao,
                references=references,
                polygon=polygon,
            )
        except SchemaValidationError as exc:
            _report_critical(ValidationReport(anomalias=exc.anomalias), args, data_extracao)
            return 3
        finally:
            del frame
        prepared_records.append(preparado.records)
        qualidade_por_arquivo[ano] = preparado.qualidade
    records = pl.concat(prepared_records, how="vertical") if prepared_records else pl.DataFrame()
    result = ETLResult(
        records=records,
        qualidade_por_arquivo=qualidade_por_arquivo,
        data_extracao=data_extracao,
    )

    baseline = load_baseline(args.output_dir / "indice.json")
    revisoes = extract_historical_reviews(load_state(ESTADO_PATH))
    report = build_report(
        result,
        data_extracao=data_extracao,
        baseline=baseline,
        revisoes_historicas=revisoes,
    )
    if report.bloqueado:
        _report_critical(report, args, data_extracao)
        return 3
    if report.anomalias:
        print(report.resumo())

    documentos, indice = write_public_data(
        result,
        references=references,
        output_dir=args.output_dir,
        merge_existing=True,
    )
    print(
        f"ETL concluído: {len(documentos)} ano(s) gerado(s) "
        f"({', '.join(str(ano) for ano in sorted(documentos))}); "
        f"cobertura até {indice['cobertura']['fim']}; saída em {args.output_dir}"
    )
    return 0


def heartbeat_command(args: argparse.Namespace) -> int:
    from datacrime.heartbeat import write_heartbeat

    heartbeat = write_heartbeat(index_path=args.index, output_path=args.output)
    print(
        f"Heartbeat gravado em {args.output} "
        f"(status={heartbeat['status']}, ultimoDia={heartbeat['ultimoDiaDisponivel']})"
    )
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)

    if args.command == "check-env":
        return check_env()
    if args.command == "download":
        return download_command(args)
    if args.command == "etl":
        return etl_command(args)
    if args.command == "heartbeat":
        return heartbeat_command(args)

    parser.print_help()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
