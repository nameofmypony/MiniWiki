import ast
import subprocess
import sys
from pathlib import Path

files = sorted(Path("app").rglob("*.py"))
if not files:
    sys.exit("Нет кода приложения")
errors = []
for file in files:
    root = ast.parse(file.read_text(encoding="utf-8"))
    for node in ast.walk(root):
        if not isinstance(node, ast.Call) or not node.args:
            continue
        if getattr(node.func, "attr", "") in {
            "execute",
            "executemany",
            "executescript",
        }:
            if not isinstance(node.args[0], ast.Constant):
                errors.append(f"{file}:{node.lineno}: проверь источник SQL")
if errors:
    sys.exit("\n".join(errors))
print(f"Проверено модулей: {len(files)}. Динамических аргументов SQL нет.", flush=True)
print("Тесты: XSS, права, сеансы, пути архива", flush=True)
sys.exit(subprocess.call([sys.executable, "-m", "pytest", "tests/test_security.py"]))
