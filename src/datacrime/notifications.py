"""Abertura idempotente de issue de anomalia crítica (#14).

O corpo da issue contém apenas resumo agregado das validações — nunca
microdados, coordenadas, endereços ou identificadores de boletins.
"""

from __future__ import annotations

import json
import os
import urllib.error
import urllib.request
from typing import Any, Protocol

from datacrime.validations import ValidationReport

ANOMALY_MARKER = "[ANOMALIA-DADOS]"
DEFAULT_REPO = "datacrime-brasil/datacrime"
API_URL = "https://api.github.com"


class IssueClient(Protocol):
    def find_open_issue(self, marker: str) -> dict[str, Any] | None: ...

    def create_issue(self, title: str, body: str) -> dict[str, Any]: ...


class GitHubIssueClient:
    """Cliente mínimo da API REST do GitHub para issues."""

    def __init__(self, token: str, repo: str = DEFAULT_REPO) -> None:
        if not token:
            raise ValueError("token do GitHub não informado")
        self.repo = repo
        self.headers = {
            "Accept": "application/vnd.github+json",
            "Authorization": f"Bearer {token}",
            "X-GitHub-Api-Version": "2022-11-28",
            "User-Agent": "datacrime-pipeline",
        }

    def _request(
        self,
        method: str,
        url: str,
        payload: dict[str, Any] | None = None,
    ) -> Any:
        data = json.dumps(payload).encode("utf-8") if payload is not None else None
        request = urllib.request.Request(url, data=data, headers=self.headers, method=method)
        try:
            with urllib.request.urlopen(request, timeout=30) as response:
                body = response.read().decode("utf-8")
                return json.loads(body) if body else {}
        except urllib.error.HTTPError as exc:
            detail = exc.read().decode("utf-8", "replace")[:300]
            raise RuntimeError(f"GitHub API {method} {url}: HTTP {exc.code} {detail}") from exc

    def find_open_issue(self, marker: str) -> dict[str, Any] | None:
        url = f"{API_URL}/repos/{self.repo}/issues?state=open&per_page=100"
        issues = self._request("GET", url)
        for issue in issues:
            if marker in (issue.get("title") or "") or marker in (issue.get("body") or ""):
                return issue
        return None

    def create_issue(self, title: str, body: str) -> dict[str, Any]:
        url = f"{API_URL}/repos/{self.repo}/issues"
        return self._request("POST", url, {"title": title, "body": body})


def build_anomaly_issue(
    report: ValidationReport,
    *,
    data_extracao: str | None = None,
    workflow_url: str | None = None,
) -> tuple[str, str]:
    """Monta título e corpo agregados da issue de anomalia crítica."""
    titulo = f"{ANOMALY_MARKER} Anomalia crítica no pipeline de dados"
    linhas = [
        "O pipeline de dados detectou anomalia(s) crítica(s) e **bloqueou a publicação**.",
        "",
        "Este resumo contém apenas métricas agregadas, sem microdados, coordenadas "
        "ou qualquer coluna bruta.",
        "",
    ]
    if data_extracao:
        linhas.append(f"- **Data de extração:** {data_extracao}")
    if workflow_url:
        linhas.append(f"- **Execução:** {workflow_url}")
    linhas.append("")
    linhas.append("## Anomalias")
    for anomalia in report.criticas:
        linhas.append(f"- `{anomalia.codigo}`: {anomalia.mensagem}")
        if anomalia.metricas:
            metricas = json.dumps(anomalia.metricas, ensure_ascii=False, sort_keys=True)
            linhas.append(f"  - métricas: `{metricas}`")
    linhas.extend(
        [
            "",
            "## Próximos passos",
            "1. Revisar o arquivo/execução indicados e confirmar a causa.",
            "2. Para ano histórico alterado, validar manualmente e usar "
            "`--permitir-historico` somente após aprovação.",
            "3. Reexecutar o pipeline e fechar esta issue após a publicação validada.",
        ]
    )
    return titulo, "\n".join(linhas) + "\n"


def ensure_anomaly_issue(
    report: ValidationReport,
    client: IssueClient,
    *,
    data_extracao: str | None = None,
    workflow_url: str | None = None,
) -> dict[str, Any]:
    """Garante uma única issue aberta para anomalias críticas."""
    if not report.bloqueado:
        return {"status": "sem_anomalia_critica"}
    existente = client.find_open_issue(ANOMALY_MARKER)
    if existente is not None:
        return {
            "status": "existente",
            "numero": existente.get("number"),
            "url": existente.get("html_url"),
        }
    titulo, corpo = build_anomaly_issue(
        report, data_extracao=data_extracao, workflow_url=workflow_url
    )
    criada = client.create_issue(titulo, corpo)
    return {
        "status": "criada",
        "numero": criada.get("number"),
        "url": criada.get("html_url"),
    }


def token_from_environment() -> str | None:
    """Obtém token de GH_TOKEN ou GITHUB_TOKEN sem imprimir o valor."""
    return os.environ.get("GH_TOKEN") or os.environ.get("GITHUB_TOKEN")
