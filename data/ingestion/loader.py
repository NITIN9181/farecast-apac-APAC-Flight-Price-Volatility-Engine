"""Daily ingestion job: reads routes from YAML, calls Amadeus, writes to BigQuery.

Usage:
    python loader.py                          # normal run
    python loader.py --dry-run                # parse & print rows, no BQ write
    python loader.py --routes-yaml path.yaml  # custom route list
"""

from __future__ import annotations

import argparse
import json
import logging
import os
import sys
from datetime import date, datetime, timedelta
from typing import Any

import yaml
from google.cloud import bigquery

from amadeus_client import AmadeusClient, AmadeusError


class _JSONFormatter(logging.Formatter):
    def format(self, record: logging.LogRecord) -> str:
        record.route = getattr(record, "route", "")
        return super().format(record)


_handler = logging.StreamHandler()
_handler.setFormatter(
    _JSONFormatter('{"level": "%(levelname)s", "route": "%(route)s", "error": "%(message)s"}')
)
logger = logging.getLogger("farecast-ingestion")
logger.addHandler(_handler)
logger.setLevel(logging.INFO)
# Suppress httpx request logs
logging.getLogger("httpx").setLevel(logging.WARNING)


def load_routes(path: str) -> tuple[list[dict[str, str]], int]:
    """Load route list and departure window from YAML config.

    Returns:
        (routes, departure_window_days)
        Each route dict: {"origin": "SIN", "destination": "SYD"}
    """
    with open(path) as f:
        config = yaml.safe_load(f)

    routes: list[dict[str, str]] = []
    for r in config["routes"]:
        origin, destination = r.split("-", 1)
        routes.append({"origin": origin, "destination": destination})

    return routes, config.get("departure_window_days", 60)


def parse_offers(
    raw_offers: list[dict[str, Any]],
    route: str,
    origin: str,
    destination: str,
    snapshot_date: date,
    departure_date: date,
) -> list[dict[str, Any]]:
    """Parse raw Amadeus offer objects into rows matching flight_fares_raw schema.

    Each offer can contain multiple itineraries and multiple prices.
    """
    rows: list[dict[str, Any]] = []

    for offer in raw_offers:
        carrier = offer.get("validatingAirlineCodes", [None])[0]
        for itinerary in offer.get("itineraries", []):
            for price in offer.get("travelerPricings", []):
                fare_class = "ECONOMY"  # v1: economy only
                price_usd = None
                try:
                    price_usd = float(price["price"]["total"])
                except (KeyError, TypeError, ValueError):
                    continue

                if price_usd is not None and price_usd > 0:
                    rows.append(
                        {
                            "snapshot_date": snapshot_date.isoformat(),
                            "route": route,
                            "origin": origin,
                            "destination": destination,
                            "departure_date": departure_date.isoformat(),
                            "carrier": carrier,
                            "fare_class": fare_class,
                            "price_usd": price_usd,
                            "raw_response": json.dumps(offer),
                        }
                    )

    return rows


def generate_departure_dates(
    departure_window_days: int, snapshot_date: date | None = None
) -> list[date]:
    """Generate a list of departure dates within the window starting from today."""
    today = snapshot_date or date.today()
    return [today + timedelta(days=i) for i in range(1, departure_window_days + 1)]


def run_ingestion(
    client: AmadeusClient,
    routes: list[dict[str, str]],
    departure_window_days: int,
    bq_client: bigquery.Client | None = None,
    dry_run: bool = False,
) -> int:
    """Run the full ingestion: fetch, parse, and optionally write to BigQuery.

    Returns:
        Total number of rows ingested.
    """
    snapshot_date = date.today()
    departure_dates = generate_departure_dates(departure_window_days, snapshot_date)
    all_rows: list[dict[str, Any]] = []
    total_fetched = 0

    for route_def in routes:
        origin = route_def["origin"]
        destination = route_def["destination"]
        route_name = f"{origin}-{destination}"

        for dep_date in departure_dates:
            try:
                offers = client.search_offers(
                    origin=origin,
                    destination=destination,
                    departure_date=dep_date.isoformat(),
                    max_results=10,
                )
            except AmadeusError as e:
                logger.warning(
                    "Skipping %s on %s: %s", route_name, dep_date, str(e),
                    extra={"route": route_name},
                )
                continue

            rows = parse_offers(
                offers, route_name, origin, destination, snapshot_date, dep_date
            )
            all_rows.extend(rows)
            total_fetched += len(rows)

    logger.info(
        "Parsed %d total rows from %d routes",
        len(all_rows),
        len(routes),
    )

    if dry_run:
        print(f"--- DRY RUN: {len(all_rows)} rows would be written ---")
        for row in all_rows[:5]:
            print(json.dumps(row, default=str))
        if len(all_rows) > 5:
            print(f"... and {len(all_rows) - 5} more rows")
        return len(all_rows)

    if not all_rows:
        logger.warning("No rows to insert into BigQuery")
        return 0

    assert bq_client is not None, "bq_client required when dry_run=False"

    table_id = f"{bq_client.project}.farecast.flight_fares_raw"
    errors = bq_client.insert_rows_json(table_id, all_rows)
    if errors:
        raise RuntimeError(f"BigQuery insert errors: {errors}")

    logger.info("Inserted %d rows into %s", len(all_rows), table_id)
    return len(all_rows)


def main() -> None:
    parser = argparse.ArgumentParser(
        description="farecast-apac: daily Amadeus fare ingestion"
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Parse rows and print them without writing to BigQuery",
    )
    parser.add_argument(
        "--routes-yaml",
        default=os.path.join(os.path.dirname(__file__), "routes.yaml"),
        help="Path to routes YAML config (default: routes.yaml in same directory)",
    )
    args = parser.parse_args()

    routes, departure_window_days = load_routes(args.routes_yaml)

    client_id = os.environ.get("AMADEUS_CLIENT_ID")
    client_secret = os.environ.get("AMADEUS_CLIENT_SECRET")
    if not client_id or not client_secret:
        print("ERROR: AMADEUS_CLIENT_ID and AMADEUS_CLIENT_SECRET must be set")
        sys.exit(1)

    amadeus = AmadeusClient(client_id=client_id, client_secret=client_secret)

    bq_client = None
    if not args.dry_run:
        project = os.environ.get("GCP_PROJECT")
        bq_client = bigquery.Client(project=project)

    run_ingestion(
        client=amadeus,
        routes=routes,
        departure_window_days=departure_window_days,
        bq_client=bq_client,
        dry_run=args.dry_run,
    )


if __name__ == "__main__":
    main()
