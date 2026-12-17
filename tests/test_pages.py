def test_crud(client, draft):
    assert "MiniWiki" in client.get("/").text
    created = client.post("/api/pages", json=draft)
    assert created.status_code == 201
    url = f"/api/pages/{created.json()['id']}"
    assert "<strong>Слова</strong>" in client.get(url).json()["html"]
    assert client.get("/api/pages").json()[0]["path"] == draft["path"]
    draft.update(path="/Тексты/слова", title="Токены")
    edited = client.put(url, json=draft).json()
    assert edited["title"] == "Токены" and edited["path"] == "/тексты/слова"
    assert client.delete(url).status_code == 204
    assert client.get(url).status_code == 404
    assert client.put(url, json=draft).status_code == 404
    assert client.delete(url).status_code == 404


def test_collision_and_validation(client, draft):
    assert client.post("/api/pages", json=draft).status_code == 201
    draft["path"] = "/Docs/NLP"
    assert client.post("/api/pages", json=draft).status_code == 409
    draft["title"] = " "
    assert client.post("/api/pages", json=draft).status_code == 422


def test_search_and_tags(client, draft):
    draft.update(tags=[" NLP ", "nlp", "Текст"])
    first = client.post("/api/pages", json=draft).json()
    assert first["tags"] == ["nlp", "текст"]
    draft.update(
        path="/docs/nlp/части", title="Токены", markdown="Сегментация", tags=[]
    )
    client.post("/api/pages", json=draft)
    for term in ("ток", "СЕГМЕНТ"):
        items = client.get("/api/pages", params={"q": term}).json()
        assert [p["title"] for p in items] == ["Токены"]
    assert client.get("/api/pages?q=%25").json() == []
    assert client.get("/api/pages?tag=nl").json() == []
    assert client.get("/api/pages?tag=NLP&q=ток").json() == []
    assert len(client.get("/api/pages?tag=NLP").json()) == 1
    client.delete(f"/api/pages/{first['id']}")
    assert client.get("/api/pages?tag=nlp").json() == []
    assert client.get("/api/pages").json()[0]["path"] == draft["path"]


def test_tags_replace_and_rollback(client, draft):
    first = client.post("/api/pages", json=draft).json()
    url = f"/api/pages/{first['id']}"
    draft["tags"] = ["public"]
    assert client.put(url, json=draft).json()["tags"] == ["public"]
    draft.update(path="/other", tags=[])
    client.post("/api/pages", json=draft)
    assert client.put(url, json=draft).status_code == 409
    assert client.get(url).json()["tags"] == ["public"]
    assert (
        client.put("/api/pages/999", json={**draft, "tags": ["x"]}).status_code == 404
    )
