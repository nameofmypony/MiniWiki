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
