import argparse
from pathlib import Path

parser = argparse.ArgumentParser(description="Передача контекста MiniWiki")
parser.add_argument("--done")
parser.add_argument("--next")
parser.add_argument("--checks")
parser.add_argument("--current", default="Незавершённых изменений нет.")
args = parser.parse_args()
files = Path("docs/ai")
progress = files / "PROGRESS.md"
text = progress.read_text(encoding="utf-8")
project = (files / "PROJECT.md").read_text(encoding="utf-8")
if not project.strip() or len(project.splitlines()) > 100:
    parser.error("Проверь объём PROJECT.md")
for name in ("DECISIONS.md", "GOTCHAS.md"):
    if not (files / name).read_text(encoding="utf-8").strip():
        parser.error(f"Пустой {name}")
if any([args.done, args.next, args.checks]):
    if not all([args.done, args.next, args.checks]):
        parser.error("Укажи вместе --done, --next и --checks")
    template = Path(__file__).parents[1] / "assets/progress-template.md"
    history = text.split("## Сделано\n", 1)[1].split("\n## В работе", 1)[0].strip()
    text = template.read_text(encoding="utf-8").format(history=history, **vars(args))
    progress.write_text(text, encoding="utf-8", newline="\n")
    print("Обновлён docs/ai/PROGRESS.md")
print("Прочитаны PROJECT.md, PROGRESS.md, DECISIONS.md, GOTCHAS.md")
print("Итог:", text.split("## В работе")[0].strip().splitlines()[-1].lstrip("- "))
print(text[text.index("## В работе") :].strip())
