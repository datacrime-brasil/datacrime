"""Verificações estruturais do workflow de dados/deploy."""

from __future__ import annotations

import yaml

from datacrime.config import ROOT_DIR

WORKFLOW = ROOT_DIR / ".github" / "workflows" / "pipeline.yml"


def _load_workflow() -> dict:
    return yaml.safe_load(WORKFLOW.read_text(encoding="utf-8"))


def test_workflow_triggers_e_permissoes() -> None:
    data = _load_workflow()
    triggers = data.get("on", data.get(True))
    assert "push" in triggers
    assert "workflow_dispatch" in triggers
    assert triggers["schedule"][0]["cron"] == "17 12 * * 1"
    assert "backfill" in triggers["workflow_dispatch"]["inputs"]

    permissions = data["permissions"]
    assert permissions["contents"] == "write"
    assert permissions["pages"] == "write"
    assert permissions["id-token"] == "write"
    assert permissions["issues"] == "write"


def test_workflow_etapas_principais() -> None:
    data = _load_workflow()
    steps = data["jobs"]["pipeline"]["steps"]
    texto = "\n".join(str(step.get("run", "")) + " " + str(step.get("uses", "")) for step in steps)
    for esperado in (
        "actions/checkout@v4",
        "astral-sh/setup-uv@v5",
        "uv sync --frozen",
        "uv run ruff check .",
        "uv run pytest",
        "datacrime download",
        "--backfill --force",
        "--reportar-issue",
        "datacrime etl",
        "datacrime heartbeat",
        "public/data/indice.json",
        "politicaPrivacidadeVersao",
        "web/dist/data/indice.json",
        "actions/upload-pages-artifact@v3",
        "actions/deploy-pages@v4",
        "npm ci",
        "npm run build",
        "web/dist",
        "git commit",
        "git push",
    ):
        assert esperado in texto
    for proibido in ("cloudflare", "aws ", "git lfs"):
        assert proibido not in texto.lower()
