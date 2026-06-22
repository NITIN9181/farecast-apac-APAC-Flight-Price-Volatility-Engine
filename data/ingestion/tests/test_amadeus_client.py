"""Tests for the Amadeus client — no network calls."""

from __future__ import annotations

import json
import os
from unittest.mock import ANY, Mock, patch

import httpx
import pytest

from amadeus_client import AmadeusAPIError, AmadeusClient, AmadeusRateLimitError

FIXTURES_DIR = os.path.join(os.path.dirname(__file__), "fixtures")


def _load_fixture(name: str) -> bytes:
    path = os.path.join(FIXTURES_DIR, name)
    with open(path, "rb") as f:
        return f.read()


@pytest.fixture
def client() -> AmadeusClient:
    return AmadeusClient(client_id="test_id", client_secret="test_secret")


def _mock_auth_and_offers(
    monkeypatch: pytest.MonkeyPatch,
    client: AmadeusClient,
    status_code: int = 200,
    fixture_name: str = "amadeus_response_ok.json",
) -> Mock:
    """Patch httpx.Client to return fixture responses without network calls."""
    auth_response = httpx.Response(
        200,
        json={
            "access_token": "fake_token",
            "expires_in": 1799,
            "token_type": "Bearer",
        },
    )

    offers_body = _load_fixture(fixture_name)
    offers_response = httpx.Response(
        status_code,
        content=offers_body,
    )

    mock_send = Mock()
    mock_send.side_effect = [auth_response, offers_response]

    monkeypatch.setattr(client._http, "send", mock_send)
    return mock_send


class TestAuthentication:
    def test_authenticate_success(self, client: AmadeusClient, monkeypatch: pytest.MonkeyPatch):
        mock_send = Mock()
        mock_send.return_value = httpx.Response(
            200,
            json={
                "access_token": "token_abc",
                "expires_in": 1799,
                "token_type": "Bearer",
            },
        )
        monkeypatch.setattr(client._http, "send", mock_send)

        token = client._authenticate()

        assert token == "token_abc"

    def test_authenticate_failure(self, client: AmadeusClient, monkeypatch: pytest.MonkeyPatch):
        mock_send = Mock()
        mock_send.return_value = httpx.Response(401, text="Unauthorized")
        monkeypatch.setattr(client._http, "send", mock_send)

        with pytest.raises(AmadeusAPIError) as excinfo:
            client._authenticate()
        assert excinfo.value.status_code == 401


class TestSearchOffers:
    def test_search_success_returns_offers(
        self, client: AmadeusClient, monkeypatch: pytest.MonkeyPatch
    ):
        _mock_auth_and_offers(monkeypatch, client)
        offers = client.search_offers("SIN", "SYD", "2026-07-15")
        assert len(offers) == 2
        assert offers[0]["validatingAirlineCodes"] == ["SQ"]
        assert offers[1]["validatingAirlineCodes"] == ["QF"]

    def test_rate_limit_raises_typed_error(
        self, client: AmadeusClient, monkeypatch: pytest.MonkeyPatch
    ):
        _mock_auth_and_offers(
            monkeypatch, client, status_code=429, fixture_name="amadeus_response_error_429.json"
        )
        with pytest.raises(AmadeusRateLimitError):
            client.search_offers("SIN", "SYD", "2026-07-15")

    def test_non_200_raises_api_error(
        self, client: AmadeusClient, monkeypatch: pytest.MonkeyPatch
    ):
        mock_send = Mock()
        mock_send.side_effect = [
            httpx.Response(
                200,
                json={"access_token": "t", "expires_in": 1799, "token_type": "Bearer"},
            ),
            httpx.Response(500, text="Internal Server Error"),
        ]
        monkeypatch.setattr(client._http, "send", mock_send)

        with pytest.raises(AmadeusAPIError) as excinfo:
            client.search_offers("SIN", "SYD", "2026-07-15")
        assert excinfo.value.status_code == 500

    def test_no_offers_returns_empty_list(
        self, client: AmadeusClient, monkeypatch: pytest.MonkeyPatch
    ):
        mock_send = Mock()
        mock_send.side_effect = [
            httpx.Response(
                200,
                json={"access_token": "t", "expires_in": 1799, "token_type": "Bearer"},
            ),
            httpx.Response(200, json={"data": [], "meta": {"count": 0}}),
        ]
        monkeypatch.setattr(client._http, "send", mock_send)

        offers = client.search_offers("XYZ", "ABC", "2026-07-15")
        assert offers == []


class TestParseOffers:
    def test_parse_offers_creates_correct_rows(self):
        from loader import parse_offers
        from datetime import date

        fixture = json.loads(_load_fixture("amadeus_response_ok.json"))
        raw_offers = fixture["data"]

        rows = parse_offers(
            raw_offers=raw_offers,
            route="SIN-SYD",
            origin="SIN",
            destination="SYD",
            snapshot_date=date(2026, 6, 22),
            departure_date=date(2026, 7, 15),
        )

        assert len(rows) == 2
        assert rows[0]["route"] == "SIN-SYD"
        assert rows[0]["origin"] == "SIN"
        assert rows[0]["destination"] == "SYD"
        assert rows[0]["carrier"] == "SQ"
        assert rows[0]["fare_class"] == "ECONOMY"
        assert rows[0]["price_usd"] == 412.50
        assert rows[0]["snapshot_date"] == "2026-06-22"
        assert rows[0]["departure_date"] == "2026-07-15"
        assert "raw_response" in rows[0]

    def test_parse_offers_skips_invalid_prices(self):
        from loader import parse_offers
        from datetime import date

        rows = parse_offers(
            raw_offers=[{"validatingAirlineCodes": ["XX"], "travelerPricings": []}],
            route="TEST-XX",
            origin="TEST",
            destination="XX",
            snapshot_date=date(2026, 6, 22),
            departure_date=date(2026, 7, 15),
        )

        assert rows == []
