"""Проверка запущенного Compose на временном томе CI."""

import json
import os
import secrets
from http.cookiejar import CookieJar
from io import BytesIO
from urllib.request import HTTPCookieProcessor, Request, build_opener
from zipfile import ZipFile

client = build_opener(HTTPCookieProcessor(CookieJar()))


def call(method, route, data=None):
    request = Request(
        f"http://127.0.0.1:8000/api/{route}",
        method=method,
        data=json.dumps(data).encode() if data else None,
        headers={"Content-Type": "application/json"},
    )
    with client.open(request, timeout=10) as response:
        return response.read()


login = {"username": "admin", "password": os.environ["ADMIN_PASSWORD"]}
assert json.loads(call("POST", "login", login))["role"] == "admin"
path = "/ci/" + secrets.token_hex(8)
data = {"title": "Проверка", "path": path, "markdown": "**текст**"}
page = json.loads(call("POST", "pages", data))
try:
    with ZipFile(BytesIO(call("GET", "export"))) as archive:
        assert archive.read(path[1:] + ".md").decode() == data["markdown"]
finally:
    call("DELETE", f"pages/{page['id']}")
    call("POST", "logout")
print("OK: login, create, download, verify Markdown, delete, logout")
