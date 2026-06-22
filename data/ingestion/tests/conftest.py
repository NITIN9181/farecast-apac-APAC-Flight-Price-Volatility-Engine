"""Shared fixtures for ingestion tests."""

from __future__ import annotations

import json
import os
from unittest.mock import Mock

import httpx
import pytest

from amadeus_client import AmadeusClient

FIXTURES_DIR = os.path.join(os.path.dirname(__file__), "fixtures")


def load_fixture(name: str) -> bytes:
    path = os.path.join(FIXTURES_DIR, name)
    with open(path, "rb") as f:
        return f.read()


@pytest.fixture
def mock_amadeus_client(monkeypatch: pytest.MonkeyPatch) -> Mock:
    """Create an AmadeusClient with mocked HTTP that returns fixture data."""
    client = AmadeusClient(client_id="test", client_secret="test")

    auth_resp = httpx.Response(
        200,
        json={"access_token": "fake_token", "expires_in": 1799, "token_type": "Bearer"},
    )
    offers_body = load_fixture("amadeus_response_ok.json")
    offers_resp = httpx.Response(200, content=offers_body)

    mock_send = Mock()
    mock_send.side_effect = [auth_resp, offers_resp]
    monkeypatch.setattr(client._http, "send", mock_send)
    return client
