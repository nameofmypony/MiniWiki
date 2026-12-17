import secrets

import pytest
from fastapi.testclient import TestClient

from app.main import app


@pytest.fixture
def credentials():
    return {"username": "chief", "password": secrets.token_hex(16)}


@pytest.fixture
def guest(tmp_path, monkeypatch, credentials):
    monkeypatch.setenv("DATABASE_PATH", str(tmp_path / "test.db"))
    monkeypatch.setenv("ADMIN_USERNAME", credentials["username"])
    monkeypatch.setenv("ADMIN_PASSWORD", credentials["password"])
    with TestClient(app) as client:
        yield client


@pytest.fixture
def client(guest, credentials):
    assert guest.post("/api/login", json=credentials).status_code == 200
    return guest


@pytest.fixture
def switch(client):
    def login(role):
        data = {"username": role, "password": secrets.token_hex(16)}
        result = client.post("/api/users", json={**data, "role": role})
        assert result.status_code == 201 and "password" not in result.text
        assert client.post("/api/logout").status_code == 204
        assert client.post("/api/login", json=data).json()["role"] == role

    return login


@pytest.fixture
def draft():
    return {"path": "/docs/nlp", "title": "Обработка текста", "markdown": "**Слова**"}
