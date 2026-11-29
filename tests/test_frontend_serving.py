"""Test frontend static serving, landing page, and dashboard route."""

from fastapi.testclient import TestClient

from main.main import app

client = TestClient(app)


def test_serve_index_html():
    res = client.get("/")
    assert res.status_code == 200
    assert "PraanVayu" in res.text
    assert "Plan your family safety" in res.text
    assert "How it works" in res.text


def test_serve_dashboard_html():
    res = client.get("/dashboard")
    assert res.status_code == 200
    assert "PraanVayu" in res.text


def test_serve_static_files():
    res_css = client.get("/css/tokens.css")
    assert res_css.status_code == 200
    assert "--bg-canvas" in res_css.text

    res_api = client.get("/js/api.js")
    assert res_api.status_code == 200
    assert "fetchCities" in res_api.text
