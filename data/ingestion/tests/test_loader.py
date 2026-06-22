"""Tests for the ingestion loader."""

from __future__ import annotations

import json
import os
from datetime import date

import pytest

from amadeus_client import AmadeusClient
from loader import generate_departure_dates, load_routes, parse_offers, run_ingestion

FIXTURES_DIR = os.path.join(os.path.dirname(__file__), "fixtures")


class TestLoadRoutes:
    def test_load_routes_returns_route_dicts(self, tmp_path):
        yaml_path = tmp_path / "routes.yaml"
        yaml_path.write_text(
            "routes:\n  - SIN-SYD\n  - KUL-BKK\ndeparture_window_days: 60"
        )

        routes, window = load_routes(str(yaml_path))

        assert len(routes) == 2
        assert routes[0] == {"origin": "SIN", "destination": "SYD"}
        assert routes[1] == {"origin": "KUL", "destination": "BKK"}
        assert window == 60

    def test_load_routes_default_window(self, tmp_path):
        yaml_path = tmp_path / "routes.yaml"
        yaml_path.write_text("routes:\n  - SIN-SYD")

        routes, window = load_routes(str(yaml_path))

        assert len(routes) == 1
        assert window == 60  # default


class TestGenerateDepartureDates:
    def test_generates_correct_number_of_dates(self):
        dates = generate_departure_dates(departure_window_days=60, snapshot_date=date(2026, 6, 22))
        assert len(dates) == 60
        assert dates[0] == date(2026, 6, 23)
        assert dates[-1] == date(2026, 8, 21)

    def test_starts_from_tomorrow(self):
        dates = generate_departure_dates(departure_window_days=3, snapshot_date=date(2026, 6, 22))
        assert dates == [date(2026, 6, 23), date(2026, 6, 24), date(2026, 6, 25)]


class TestRunIngestion:
    def test_dry_run_returns_row_count(self, mock_amadeus_client):
        routes = [{"origin": "SIN", "destination": "SYD"}]
        count = run_ingestion(
            client=mock_amadeus_client,
            routes=routes,
            departure_window_days=1,
            dry_run=True,
        )
        assert count > 0

    def test_dry_run_prints_output(self, mock_amadeus_client, capsys):
        routes = [{"origin": "SIN", "destination": "SYD"}]
        run_ingestion(
            client=mock_amadeus_client,
            routes=routes,
            departure_window_days=1,
            dry_run=True,
        )
        captured = capsys.readouterr()
        assert "DRY RUN" in captured.out
        assert "SIN-SYD" in captured.out
