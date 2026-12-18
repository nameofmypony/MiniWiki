import re
import subprocess
import sys
from pathlib import Path

import yaml

from app.main import app

ROOT = Path(__file__).resolve().parents[1]


def test_context_policy():
    memory = ROOT / "docs/ai"
    rules = ROOT / ".gigacode/rules"
    for name in ("stack", "security", "workflow", "definition-of-done"):
        assert (rules / f"{name}.md").read_text(encoding="utf-8").strip()
    workflow = (rules / "workflow.md").read_text(encoding="utf-8")
    for name in ("PROJECT", "PROGRESS", "DECISIONS", "GOTCHAS"):
        text = (memory / f"{name}.md").read_text(encoding="utf-8")
        assert text.strip()
        if name == "PROJECT":
            assert len(text.splitlines()) <= 100
        if name in {"PROJECT", "PROGRESS"}:
            assert f"docs/ai/{name}.md" in workflow


def test_skill_metadata_and_resources():
    skills = list((ROOT / ".gigacode/skills").glob("*/SKILL.md"))
    assert len(skills) >= 3
    for path in skills:
        first, header, body = path.read_text(encoding="utf-8").split("---", 2)
        assert not first and 0 < len(body.splitlines()) <= 500
        meta = yaml.safe_load(header)
        name = meta["name"]
        assert name == path.parent.name
        assert len(name) <= 64 and re.fullmatch(r"[a-z0-9]+(-[a-z0-9]+)*", name)
        assert 0 < len(meta["description"].strip()) <= 1024
        assert (path.parent / "scripts/run.py").is_file()
        for link in re.findall(r"\]\(([^)]+)\)", body):
            assert (path.parent / link).is_file()


def test_resume_session():
    result = subprocess.run(
        [sys.executable, "-X", "utf8", "tools/skill.py", "session-handoff"],
        cwd=ROOT,
        capture_output=True,
        encoding="utf-8",
        check=True,
    )
    assert "PROGRESS.md" in result.stdout
    assert "## Дальше" in result.stdout


def test_api_plan():
    plan = (ROOT / ".gigacode/plans/api-acceptance.plan.md").read_text(encoding="utf-8")
    expected = re.findall(r"\| `(/api/[^`]+)` \| ([A-Z]+) \|", plan)
    paths = app.openapi()["paths"]
    assert sorted(expected) == sorted(
        (path, method.upper())
        for path, methods in paths.items()
        if path.startswith("/api/")
        for method in methods
    )
    pages = paths["/api/pages"]
    params = pages["get"]["parameters"]
    assert {p["name"] for p in params if p["in"] == "query"} == {"q", "tag"}
    assert {"201", "422"} <= pages["post"]["responses"].keys()
