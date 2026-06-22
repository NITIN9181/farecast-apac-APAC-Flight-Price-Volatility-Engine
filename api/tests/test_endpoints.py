from __future__ import annotations

from datetime import date
from unittest.mock import MagicMock, patch

import pytest
from fastapi.testclient import TestClient

from api.cache import clear_all
from api.main import app

client = TestClient(app)


@pytest.fixture(autouse=True)
def clear_cache_and_env(monkeypatch):
    clear_all()
    monkeypatch.setenv("GCP_PROJECT", "test-project")
    monkeypatch.setenv("DBT_GCP_PROJECT", "test-project")


def _make_mock_bq(return_data: dict | None = None):
    """Create a mock BQ client that returns configurable data."""
    mock = MagicMock()

    def _rows(rows_list):
        """Return a mock query result whose .result() yields the given rows."""
        result = MagicMock()
        result.result.return_value = rows_list
        return result

    def query_side_effect(sql: str, **kwargs):
        if "MAX(prediction_date)" in sql:
            return _rows([MagicMock(latest=date(2026, 6, 22))])
        elif "route_volatility_30d" in sql and "WHERE" in sql:
            if return_data and return_data.get("volatility"):
                return _rows([MagicMock(volatility_30d=return_data["volatility"])])
            else:
                return _rows([])
        elif "route_volatility_30d" in sql:
            if return_data and return_data.get("heatmap"):
                return _rows([
                    MagicMock(route="SIN-SYD", volatility_30d=12.5),
                    MagicMock(route="KUL-BKK", volatility_30d=8.3),
                ])
            else:
                return _rows([])
        elif "bqml_predictions" in sql and "ORDER BY confidence DESC" in sql:
            if return_data and return_data.get("prediction"):
                p = return_data["prediction"]
                return _rows([
                    MagicMock(
                        predicted_class=p.get("predicted_class", "UP"),
                        confidence=p.get("confidence", 0.7),
                        model_version=p.get("model_version", "v1"),
                        prediction_date=p.get("prediction_date", date(2026, 6, 22)),
                    )
                ])
            else:
                return _rows([])
        elif "route_price_history" in sql:
            if return_data and return_data.get("history"):
                return _rows([
                    MagicMock(date=date(2026, 6, 1), price_usd=400.0),
                    MagicMock(date=date(2026, 6, 2), price_usd=410.0),
                ])
            else:
                return _rows([])
        elif "bqml_predictions" in sql and "ORDER BY departure_date" in sql:
            if return_data and return_data.get("predictions_list"):
                return _rows([
                    MagicMock(departure_date=date(2026, 6, 23), predicted_class="UP", confidence=0.7),
                    MagicMock(departure_date=date(2026, 6, 24), predicted_class="DOWN", confidence=0.6),
                ])
            else:
                return _rows([])
        else:
            return _rows([])

    mock.query.side_effect = query_side_effect
    return mock


class TestHealthEndpoint:
    def test_health_ok(self):
        mock_bq = _make_mock_bq()
        with patch("api.main._bq", return_value=mock_bq):
            resp = client.get("/health")
        assert resp.status_code == 200
        data = resp.json()
        assert data["status"] == "ok"
        assert data["predictions_freshness"] == "2026-06-22"

    def test_health_no_predictions(self):
        mock_bq = MagicMock()
        result = MagicMock()
        result.result.return_value = [MagicMock(latest=None)]
        mock_bq.query.return_value = result
        with patch("api.main._bq", return_value=mock_bq):
            resp = client.get("/health")
        assert resp.status_code == 200
        assert resp.json()["status"] == "degraded"


class TestRecommendationEndpoint:
    def test_buy_now(self):
        mock_bq = _make_mock_bq(
            {"prediction": {"predicted_class": "UP", "confidence": 0.8, "model_version": "v1"}, "volatility": 0.1}
        )
        with patch("api.main._bq", return_value=mock_bq):
            resp = client.get("/v1/recommendation?origin=SIN&destination=SYD&departure_date=2026-07-15")
        assert resp.status_code == 200
        data = resp.json()
        assert data["route"] == "SIN-SYD"
        assert data["recommendation"] == "BUY_NOW"
        assert data["confidence"] == 0.8
        assert "cfar_fee_estimate" in data
        assert "model_version" in data

    def test_wait(self):
        mock_bq = _make_mock_bq(
            {"prediction": {"predicted_class": "DOWN", "confidence": 0.7, "model_version": "v1"}, "volatility": 0.12}
        )
        with patch("api.main._bq", return_value=mock_bq):
            resp = client.get("/v1/recommendation?origin=SIN&destination=SYD&departure_date=2026-07-15")
        assert resp.status_code == 200
        assert resp.json()["recommendation"] == "WAIT"
        assert resp.json()["expected_saving_pct"] > 0

    def test_watch(self):
        mock_bq = _make_mock_bq(
            {"prediction": {"predicted_class": "UP", "confidence": 0.5, "model_version": "v1"}, "volatility": 0.1}
        )
        with patch("api.main._bq", return_value=mock_bq):
            resp = client.get("/v1/recommendation?origin=SIN&destination=SYD&departure_date=2026-07-15")
        assert resp.status_code == 200
        assert resp.json()["recommendation"] == "WATCH"

    def test_route_not_found(self):
        mock_bq = _make_mock_bq()
        with patch("api.main._bq", return_value=mock_bq):
            resp = client.get("/v1/recommendation?origin=XYZ&destination=ABC&departure_date=2026-07-15")
        assert resp.status_code == 404
        data = resp.json()
        assert "detail" in data
        assert "error" in data["detail"]
        assert data["detail"]["error"]["code"] == "ROUTE_NOT_FOUND"

    def test_invalid_date(self):
        resp = client.get("/v1/recommendation?origin=SIN&destination=SYD&departure_date=not-a-date")
        assert resp.status_code == 422

    def test_with_current_fare(self):
        mock_bq = _make_mock_bq(
            {"prediction": {"predicted_class": "UP", "confidence": 0.8, "model_version": "v1"}, "volatility": 0.1}
        )
        with patch("api.main._bq", return_value=mock_bq):
            resp = client.get("/v1/recommendation?origin=SIN&destination=SYD&departure_date=2026-07-15&current_fare=500")
        assert resp.status_code == 200
        data = resp.json()
        assert data["cfar_fee_estimate"] == 25  # 500 * 0.05 (high+near)

    def test_stale_predictions(self):
        mock_bq = MagicMock()
        result = MagicMock()
        result.result.return_value = [MagicMock(latest=None)]
        mock_bq.query.return_value = result
        with patch("api.main._bq", return_value=mock_bq):
            resp = client.get("/v1/recommendation?origin=SIN&destination=SYD&departure_date=2026-07-15")
        assert resp.status_code == 503


class TestHeatmapEndpoint:
    def test_returns_routes(self):
        mock_bq = _make_mock_bq({"heatmap": True})
        with patch("api.main._bq", return_value=mock_bq):
            resp = client.get("/v1/routes/heatmap")
        assert resp.status_code == 200
        data = resp.json()
        assert "routes" in data
        assert len(data["routes"]) > 0
        assert data["routes"][0]["route"] == "SIN-SYD"

    def test_empty(self):
        mock_bq = _make_mock_bq()
        with patch("api.main._bq", return_value=mock_bq):
            resp = client.get("/v1/routes/heatmap")
        assert resp.status_code == 200
        assert resp.json()["routes"] == []


class TestTrendEndpoint:
    def test_returns_trend(self):
        mock_bq = _make_mock_bq(
            {"history": True, "volatility": 0.1, "predictions_list": True}
        )
        with patch("api.main._bq", return_value=mock_bq):
            resp = client.get("/v1/routes/SIN-SYD/trend")
        assert resp.status_code == 200
        data = resp.json()
        assert data["route"] == "SIN-SYD"
        assert len(data["historical"]) == 2
        assert len(data["predicted_range"]) == 2

    def test_route_not_found(self):
        mock_bq = _make_mock_bq()
        with patch("api.main._bq", return_value=mock_bq):
            resp = client.get("/v1/routes/UNKNOWN/trend")
        assert resp.status_code == 404
        data = resp.json()
        assert "detail" in data
        assert "error" in data["detail"]
