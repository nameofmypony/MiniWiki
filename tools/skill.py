"""Локальный запуск проверок GigaCode из корня репозитория."""

import argparse
import runpy
import sys
from pathlib import Path

import yaml

root = Path(__file__).resolve().parents[1]
skills = root / ".gigacode" / "skills"
parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument(
    "name", choices=sorted(p.name for p in skills.glob("*/") if p.is_dir())
)
parser.add_argument("args", nargs=argparse.REMAINDER)
args = parser.parse_args()
folder = skills / args.name
_, header, steps = (folder / "SKILL.md").read_text(encoding="utf-8").split("---", 2)
meta = yaml.safe_load(header)
if meta["name"] != args.name or not steps.strip():
    parser.error("Проверь SKILL.md")
print(f"MiniWiki | {meta['name']} | {steps.strip().splitlines()[0].lstrip('# ')}")
script = folder / "scripts/run.py"
print("Запуск:", script.relative_to(root).as_posix(), flush=True)
sys.path.insert(0, str(root))
sys.argv = [str(script), *args.args]
runpy.run_path(str(script), run_name="__main__")
