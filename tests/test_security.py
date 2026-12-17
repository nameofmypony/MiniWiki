import pytest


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
