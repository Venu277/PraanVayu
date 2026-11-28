"""Test frontend static serving and index route."""
from fastapi.testclient import TestClient
from main.main import app

client = TestClient(app)

def test_serve_index_html():
    res = client.get("/")
    assert res.status_code == 200
    assert "PraanVayu" in res.text
    assert "city-select" in res.text
    assert "chat-window" in res.text

def test_serve_static_files():
    res_css = client.get("/static/styles.css")
    assert res_css.status_code == 200
    assert "--primary" in res_css.text

    res_js = client.get("/static/app.js")
    assert res_js.status_code == 200
    assert "init()" in res_js.text

    res_api = client.get("/static/api.js")
    assert res_api.status_code == 200
    assert "fetchCities" in res_api.text
