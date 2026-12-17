import pytest
from fastapi.testclient import TestClient

from app.main import app


@pytest.fixture
def client(tmp_path, monkeypatch):
    monkeypatch.setenv("DATABASE_PATH", str(tmp_path / "test.db"))
    with TestClient(app) as client:
        yield client


@pytest.fixture
def draft():
    return {"path": "/docs/nlp", "title": "Обработка текста", "markdown": "**Слова**"}
