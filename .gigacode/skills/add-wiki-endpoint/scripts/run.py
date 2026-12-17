import argparse

from app.main import app

parser = argparse.ArgumentParser(description="Проверить операцию OpenAPI")
parser.add_argument("method", type=str.lower)
parser.add_argument("path")
args = parser.parse_args()
operation = app.openapi()["paths"].get(args.path, {}).get(args.method)
if not operation:
    parser.error("Метод или путь не найден в OpenAPI")
for key in ("summary", "operationId", "responses", "tags"):
    if not operation.get(key):
        parser.error(f"Нет поля {key}")
success = [s for s in operation["responses"] if s.startswith("2")]
if not success:
    parser.error("Нет успешного ответа")
print(args.method.upper(), args.path, ":", operation["summary"])
print("operationId:", operation["operationId"])
for status in success:
    formats = operation["responses"][status].get("content", {})
    if status != "204" and not formats:
        parser.error("Не указан формат ответа")
    print("Ответ:", status, ", ".join(formats) or "без тела")
print("OpenAPI: контракт найден")
