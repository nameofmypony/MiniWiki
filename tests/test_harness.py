from pathlib import Path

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
