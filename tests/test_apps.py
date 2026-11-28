from fastapi.testclient import TestClient

from magic_api.backend.app import app as backend
from magic_api.ui.app import app as ui


def test_backend_health_and_docs(db):
    client = TestClient(backend)
    assert client.get("/health").json() == {"status": "ok", "version": "0.1.0", "cards": 5}
    assert client.get("/docs").status_code == 200
    paths = client.get("/openapi.json").json()["paths"]
    assert {"/health", "/ask", "/cards/search", "/cards/{card_id}"} <= set(paths)


def test_ask_end_to_end(db):
    client = TestClient(backend)
    r = client.post("/ask", json={"question": "blue creature with flying mana value 2"}).json()
    assert r["total"] == 1 and r["cards"][0]["name"] == "Storm Crow"
    assert r["interpretation"] == ["mana value = 2", "blue", "type: creature", "text contains 'flying'"]
    assert r["cards"][0]["commander_legal"] is True


def test_search_and_get_card(db):
    client = TestClient(backend)
    r = client.get("/cards/search", params={"colors": "W", "cmc_min": 5}).json()
    assert [c["id"] for c in r["cards"]] == ["3"]
    assert client.get("/cards/1").json()["name"] == "Sol Ring"
    assert client.get("/cards/nope").status_code == 404


def test_ask_validation(db):
    assert TestClient(backend).post("/ask", json={"question": ""}).status_code == 422


def test_ui_serves_page_script_and_config():
    client = TestClient(ui)
    page = client.get("/")
    assert page.status_code == 200 and "Magic API" in page.text
    assert client.get("/app.js").status_code == 200
    assert client.get("/config.json").json() == {"backend_url": "http://127.0.0.1:8001"}
