"""Thin wrapper around the Amadeus Flight Offers Search v2 API."""

from __future__ import annotations

import time
from typing import Any

import httpx


class AmadeusError(Exception):
    """Base exception for Amadeus API errors."""


class AmadeusRateLimitError(AmadeusError):
    """Raised on HTTP 429 rate-limit responses."""


class AmadeusAPIError(AmadeusError):
    """Raised on non-200, non-429 API responses."""

    def __init__(self, status_code: int, body: Any = None) -> None:
        self.status_code = status_code
        self.body = body
        super().__init__(f"Amadeus API error {status_code}: {body}")


class AmadeusClient:
    """Thin HTTPX-based client for Amadeus Flight Offers Search v2.

    Args:
        client_id: Amadeus API client ID.
        client_secret: Amadeus API client secret.
        base_url: API base URL (default: test environment).
    """

    AUTH_URL = "https://test.api.amadeus.com/v1/security/oauth2/token"
    OFFERS_URL = "https://test.api.amadeus.com/v2/shopping/flight-offers"

    def __init__(
        self,
        client_id: str,
        client_secret: str,
        base_url: str | None = None,
    ) -> None:
        self._client_id = client_id
        self._client_secret = client_secret
        self._base_url = base_url
        self._token: str | None = None
        self._token_expires_at: float = 0.0
        self._http = httpx.Client(timeout=30.0)

    def _authenticate(self) -> str:
        """Obtain or refresh the OAuth2 access token."""
        if self._token and time.monotonic() < self._token_expires_at:
            return self._token

        resp = self._http.post(
            self.AUTH_URL,
            data={
                "grant_type": "client_credentials",
                "client_id": self._client_id,
                "client_secret": self._client_secret,
            },
            headers={"Content-Type": "application/x-www-form-urlencoded"},
        )
        if resp.status_code != 200:
            raise AmadeusAPIError(resp.status_code, resp.text)

        data = resp.json()
        self._token = data["access_token"]
        self._token_expires_at = time.monotonic() + float(data.get("expires_in", 1799))
        return self._token

    def search_offers(
        self,
        origin: str,
        destination: str,
        departure_date: str,
        max_results: int = 10,
    ) -> list[dict[str, Any]]:
        """Search flight offers for a given route and departure date.

        Args:
            origin: IATA origin code (e.g. 'SIN').
            destination: IATA destination code (e.g. 'SYD').
            departure_date: Date string in YYYY-MM-DD format.
            max_results: Maximum number of offers to return.

        Returns:
            Raw list of Amadeus offer objects from the API response.

        Raises:
            AmadeusRateLimitError: On HTTP 429.
            AmadeusAPIError: On other non-200 responses.
        """
        token = self._authenticate()

        params = {
            "originLocationCode": origin,
            "destinationLocationCode": destination,
            "departureDate": departure_date,
            "maxResults": max_results,
            "currencyCode": "USD",
        }

        resp = self._http.get(
            self.OFFERS_URL,
            headers={"Authorization": f"Bearer {token}"},
            params=params,
        )

        if resp.status_code == 429:
            raise AmadeusRateLimitError(
                f"Rate limited on {origin}-{destination} {departure_date}"
            )
        if resp.status_code != 200:
            raise AmadeusAPIError(resp.status_code, resp.text)

        data = resp.json()
        return data.get("data", [])
