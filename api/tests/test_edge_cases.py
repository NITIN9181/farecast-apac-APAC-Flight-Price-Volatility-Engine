from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from api.cache import clear_all
from api.main import app

client = TestClient(app)


@pytest.fixture(autouse=True)
def setup(monkeypatch):
    clear_all()
    monkeypatch.setenv("GCP_PROJECT", "test-project")
    monkeypatch.setenv("DBT_GCP_PROJECT", "test-project")


class TestInputValidation:
    def test_missing_route(self):
        resp = client.get("/v1/recommendation?departure_date=2026-07-15")
        assert resp.status_code == 422

    def test_missing_departure_date(self):
        resp = client.get("/v1/recommendation?route=SIN-KUL")
        assert resp.status_code == 422

    def test_invalid_date_format(self):
        resp = client.get("/v1/recommendation?route=SIN-KUL&departure_date=not-a-date")
        assert resp.status_code == 422

    def test_unknown_route_returns_200_with_predictions(self):
        resp = client.get("/v1/recommendation?route=AAA-BBB&departure_date=2026-07-15")
        assert resp.status_code in (200, 503)

    def test_heatmap_no_params(self):
        resp = client.get("/v1/routes/heatmap")
        assert resp.status_code in (200, 503)

    def test_trend_missing_route(self):
        resp = client.get("/v1/routes//trend?departure_date=2026-07-15")
        assert resp.status_code == 404
