import secrets
from io import BytesIO
from zipfile import ZipFile

import pytest
from fastapi.testclient import TestClient

from app.db import connection
from app.main import app


def test_xss(client, draft):
    text = "<script>alert(1)</script>\n\n<img src=x onerror=alert(1)>\n\n[x](javascript:alert(1))"
    preview = client.post("/api/preview", json={"markdown": text}).json()["html"]
    assert "<script" not in preview and "<img" not in preview
    assert 'href="javascript:' not in preview
    draft["markdown"] = text
    page = client.post("/api/pages", json=draft).json()
    assert client.get(f"/api/pages/{page['id']}").json()["html"] == preview


@pytest.mark.parametrize("path", ["/", "/a//b", "/a/..", "/a\\b", "abc", "/NUL", "/a/"])
def test_unsafe_path(client, draft, path):
    draft["path"] = path
    assert client.post("/api/pages", json=draft).status_code == 422


def test_guest_and_invalid_credentials(guest, credentials, draft):
    assert guest.get("/api/export").status_code == 401
    assert guest.get("/api/pages").status_code == 401
    assert guest.post("/api/pages", json=draft).status_code == 401
    credentials["password"] = secrets.token_hex(16)
    assert guest.post("/api/login", json=credentials).status_code == 401
    credentials["password"] = secrets.token_hex(4)
    response = guest.post("/api/login", json=credentials)
    assert response.status_code == 422 and credentials["password"] not in response.text


def test_bootstrap_persists(guest, credentials, monkeypatch):
    with connection() as db:
        stored = db.execute("SELECT password_hash FROM users").fetchone()[0]
        assert stored.startswith("$argon2id$") and credentials["password"] not in stored
    monkeypatch.setenv("ADMIN_PASSWORD", secrets.token_hex(16))
    with TestClient(app) as restarted:
        response = restarted.post("/api/login", json=credentials)
        assert response.json() == {"username": "chief", "role": "admin"}
        assert "httponly" in response.headers["set-cookie"].lower()
        assert "samesite=strict" in response.headers["set-cookie"].lower()
        assert restarted.get("/api/me").json() == response.json()
        token = restarted.cookies["session"]
        assert restarted.post("/api/logout").status_code == 204
        restarted.cookies.set("session", token)
        assert restarted.get("/api/me").status_code == 401


def test_reader_sees_only_exact_public(client, switch, draft):
    draft.update(path="/docs", title="Секрет", markdown="Скрыто", tags=["nonpublic"])
    hidden = client.post("/api/pages", json=draft).json()
    draft.update(path="/docs/nlp", title="Курс", markdown="Введение", tags=["PUBLIC"])
    visible = client.post("/api/pages", json=draft).json()
    switch("reader")
    assert client.get(f"/api/pages/{hidden['id']}").status_code == 404
    url = f"/api/pages/{visible['id']}"
    assert client.get(url).json()["title"] == "Курс"
    for query in ("?q=Секрет", "?q=Скрыто", "?tag=nonpublic"):
        assert client.get("/api/pages" + query).json() == []
    assert [p["title"] for p in client.get("/api/pages").json()] == ["Курс"]
    assert client.post("/api/pages", json=draft).status_code == 403
    assert client.put(url, json=draft).status_code == 403
    assert client.delete(url).status_code == 403
    assert client.post("/api/preview", json={"markdown": ""}).status_code == 403


def test_editor_crud_but_no_accounts(client, switch, draft, credentials):
    switch("editor")
    response = client.post("/api/users", json={**credentials, "role": "reader"})
    assert response.status_code == 403
    created = client.post("/api/pages", json=draft)
    assert created.status_code == 201
    url = f"/api/pages/{created.json()['id']}"
    assert client.get(url).status_code == 200
    assert client.put(url, json=draft).status_code == 200
    assert client.delete(url).status_code == 204


def test_admin_user_validation(client, credentials):
    assert (
        client.post("/api/users", json={**credentials, "role": "admin"}).status_code
        == 422
    )
    assert (
        client.post("/api/users", json={**credentials, "role": "editor"}).status_code
        == 409
    )


@pytest.mark.parametrize("role", ["reader", "editor"])
def test_export_forbidden(client, switch, role):
    switch(role)
    assert client.get("/api/export").status_code == 403


def test_admin_export(client, draft):
    with ZipFile(BytesIO(client.get("/api/export").content)) as archive:
        assert not archive.namelist()
    for path in ["/docs", "/docs/nlp", "/docs/nlp/слова"]:
        draft.update(
            path=path,
            markdown=f"## {path}\n",
            tags=["public"] if path == "/docs" else [],
        )
        assert client.post("/api/pages", json=draft).status_code == 201
    response = client.get("/api/export")
    assert response.headers["content-type"] == "application/zip"
    assert "miniwiki.zip" in response.headers["content-disposition"]
    with ZipFile(BytesIO(response.content)) as archive:
        assert archive.namelist() == ["docs.md", "docs/nlp.md", "docs/nlp/слова.md"]
        for name in archive.namelist():
            assert archive.read(name).decode() == f"## /{name[:-3]}\n"


def test_export_rechecks_database_paths(client):
    with connection() as db:
        db.execute(
            "INSERT INTO pages(path, title, markdown) VALUES (?, ?, ?)",
            ("/../private", "Страница", ""),
        )
    assert client.get("/api/export").status_code == 409
