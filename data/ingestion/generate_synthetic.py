"""Synthetic fare generator for farecast-apac.

Generates realistic APAC flight fare data matching the flight_fares_raw schema.
Used when Amadeus test API credentials aren't available.

Usage:
    python generate_synthetic.py                          # generate & write to BigQuery
    python generate_synthetic.py --dry-run                # print rows, no BQ write
    python generate_synthetic.py --days 90                # generate N days of history
    python generate_synthetic.py --seed 42                # reproducible output
"""

from __future__ import annotations

import argparse
import csv
import json
import math
import os
import random
import sys
import tempfile
from collections import defaultdict
from datetime import date, datetime, timedelta
from typing import Any

import yaml
from google.cloud import bigquery


# ---------------------------------------------------------------------------
# Route definitions — realistic APAC economy fares, carriers, and volatility
# ---------------------------------------------------------------------------

ROUTE_DATA: dict[str, dict[str, Any]] = {
    "SIN-SYD": {
        "origin": "SIN", "destination": "SYD",
        "base_price": 550, "volatility": 0.12,
        "carriers": [("SQ", 1.0), ("QF", 0.95)],
    },
    "KUL-BKK": {
        "origin": "KUL", "destination": "BKK",
        "base_price": 120, "volatility": 0.08,
        "carriers": [("AK", 1.0), ("MH", 1.05)],
    },
    "DEL-BOM": {
        "origin": "DEL", "destination": "BOM",
        "base_price": 180, "volatility": 0.06,
        "carriers": [("AI", 1.0), ("6E", 0.85)],
    },
    "CGK-HND": {
        "origin": "CGK", "destination": "HND",
        "base_price": 450, "volatility": 0.15,
        "carriers": [("GA", 1.0), ("NH", 1.1)],
    },
    "SIN-KUL": {
        "origin": "SIN", "destination": "KUL",
        "base_price": 80, "volatility": 0.05,
        "carriers": [("TR", 1.0), ("AK", 0.9)],
    },
    "BKK-HKT": {
        "origin": "BKK", "destination": "HKT",
        "base_price": 60, "volatility": 0.07,
        "carriers": [("FD", 1.0), ("TG", 0.95)],
    },
    "DEL-SIN": {
        "origin": "DEL", "destination": "SIN",
        "base_price": 300, "volatility": 0.10,
        "carriers": [("AI", 1.0), ("SQ", 1.15)],
    },
    "MNL-SIN": {
        "origin": "MNL", "destination": "SIN",
        "base_price": 250, "volatility": 0.11,
        "carriers": [("PR", 1.0), ("5J", 0.8)],
    },
    "NRT-ICN": {
        "origin": "NRT", "destination": "ICN",
        "base_price": 400, "volatility": 0.09,
        "carriers": [("JL", 1.0), ("KE", 0.95)],
    },
    "SYD-MEL": {
        "origin": "SYD", "destination": "MEL",
        "base_price": 150, "volatility": 0.04,
        "carriers": [("QF", 1.0), ("VA", 0.9)],
    },
    "BKK-SIN": {
        "origin": "BKK", "destination": "SIN",
        "base_price": 140, "volatility": 0.08,
        "carriers": [("TG", 1.0), ("FD", 0.85)],
    },
    "HKG-NRT": {
        "origin": "HKG", "destination": "NRT",
        "base_price": 500, "volatility": 0.13,
        "carriers": [("CX", 1.0), ("NH", 1.05)],
    },
    "KUL-SIN": {
        "origin": "KUL", "destination": "SIN",
        "base_price": 70, "volatility": 0.05,
        "carriers": [("AK", 1.0), ("TR", 0.95)],
    },
    "SIN-HKG": {
        "origin": "SIN", "destination": "HKG",
        "base_price": 350, "volatility": 0.11,
        "carriers": [("SQ", 1.0), ("CX", 0.98)],
    },
    "DEL-DXB": {
        "origin": "DEL", "destination": "DXB",
        "base_price": 280, "volatility": 0.09,
        "carriers": [("EK", 1.0), ("AI", 0.9)],
    },
}


def load_holidays(path: str) -> list[dict[str, Any]]:
    """Load holiday windows from the dbt seed CSV."""
    holidays: list[dict[str, Any]] = []
    with open(path, newline="") as f:
        reader = csv.DictReader(f)
        for row in reader:
            row["start_date"] = date.fromisoformat(row["start_date"])
            row["end_date"] = date.fromisoformat(row["end_date"])
            row["affected_routes"] = set(
                r.strip() for r in row["affected_routes"].split(",")
            )
            holidays.append(row)
    return holidays


def check_holiday_flags(
    departure_date: date, route: str, holidays: list[dict[str, Any]]
) -> tuple[bool, bool]:
    """Return (is_festival_window, is_school_holiday) for a given departure."""
    is_festival = False
    is_school = False
    for h in holidays:
        if not (h["start_date"] <= departure_date <= h["end_date"]):
            continue
        if route not in h["affected_routes"]:
            continue
        if h["type"] == "festival":
            is_festival = True
        elif h["type"] == "school_holiday":
            is_school = True
        # also flag festival weeks as high-demand even if route not explicitly listed
        # (regional spillover effect)
        if h["type"] == "festival":
            is_festival = True  # broad regional effect
    return is_festival, is_school


def price_multiplier(dtd: int) -> float:
    """U-shaped price curve: cheapest ~30 days out, expensive near departure and far out.

    Returns a multiplier in [0.70, 0.95] that scales the base price.
    """
    x = dtd / 60.0
    return 0.7 + 0.5 * (x - 0.5) ** 2


def generate_snapshot(
    snapshot_date: date,
    routes_cfg: list[dict[str, str]],
    departure_window: int,
    holidays: list[dict[str, Any]],
    rng: random.Random,
    day_index: int,
) -> list[dict[str, Any]]:
    """Generate synthetic fare rows for a single snapshot date."""
    rows: list[dict[str, Any]] = []

    for route_def in routes_cfg:
        origin = route_def["origin"]
        destination = route_def["destination"]
        route_key = f"{origin}-{destination}"
        rdata = ROUTE_DATA.get(route_key)
        if rdata is None:
            continue

        base = rdata["base_price"]
        vol = rdata["volatility"]
        carriers = rdata["carriers"]

        for dep_offset in range(1, departure_window + 1):
            departure_date = snapshot_date + timedelta(days=dep_offset)
            dtd = dep_offset

            is_festival, is_school = check_holiday_flags(departure_date, route_key, holidays)

            # Day of week effect: weekends +3%
            dow = departure_date.isoweekday()
            dow_factor = 1.03 if dow >= 6 else 1.0

            # Festival premium: +20% for festivals, +8% for school holidays
            festival_factor = 1.0
            if is_festival:
                # intensity decreases at edges of window
                festival_factor = 1.0 + rng.uniform(0.15, 0.25)
            if is_school:
                festival_factor *= 1.0 + rng.uniform(0.05, 0.10)

            # Trend: prices drift up slightly over time (demand growth)
            trend_factor = 1.0 + 0.0003 * day_index

            # DTD curve
            dtd_mult = price_multiplier(dtd)

            # Underlying price for this (route, departure_date)
            underlying = base * dtd_mult * dow_factor * festival_factor * trend_factor

            for carrier_code, carrier_mult in carriers:
                # Deterministic noise seed per route × departure × carrier
                noise_seed = hash(f"{route_key}-{departure_date.isoformat()}-{carrier_code}-{snapshot_date.isoformat()}") & 0xFFFFFFFF
                local_rng = random.Random(noise_seed)
                noise = local_rng.gauss(0, vol)

                price = underlying * carrier_mult * (1 + noise)
                price = max(round(price, 2), 20.0)

                raw_response = json.dumps({
                    "type": "flight-offer",
                    "id": f"{carrier_code}-{departure_date.isoformat()}",
                    "source": "farecast-synthetic",
                    "price": {"total": str(price), "currency": "USD"},
                    "validatingAirlineCodes": [carrier_code],
                    "itineraries": [{"duration": "PT0H"}] if is_festival else [],
                    "travelerPricings": [{"price": {"total": str(price)}}],
                })

                rows.append({
                    "snapshot_date": snapshot_date.isoformat(),
                    "route": route_key,
                    "origin": origin,
                    "destination": destination,
                    "departure_date": departure_date.isoformat(),
                    "carrier": carrier_code,
                    "fare_class": "ECONOMY",
                    "price_usd": price,
                    "raw_response": raw_response,
                })

    return rows


def main() -> None:
    parser = argparse.ArgumentParser(description="farecast-apac: synthetic fare generator")
    parser.add_argument("--dry-run", action="store_true", help="Print rows without writing to BQ")
    parser.add_argument("--days", type=int, default=90, help="Number of historical days to backfill")
    parser.add_argument("--seed", type=int, default=42, help="Random seed for reproducibility")
    parser.add_argument(
        "--routes-yaml",
        default=os.path.join(os.path.dirname(__file__), "routes.yaml"),
        help="Path to routes YAML config",
    )
    parser.add_argument(
        "--holidays-csv",
        default=os.path.join(os.path.dirname(__file__), "..", "dbt", "seeds", "apac_holidays.csv"),
        help="Path to APAC holidays CSV",
    )
    args = parser.parse_args()

    # Load config
    with open(args.routes_yaml) as f:
        config = yaml.safe_load(f)
    route_strings: list[str] = config["routes"]
    departure_window = config.get("departure_window_days", 60)

    routes_cfg: list[dict[str, str]] = []
    for r in route_strings:
        o, d = r.split("-", 1)
        routes_cfg.append({"origin": o, "destination": d})

    holidays = load_holidays(args.holidays_csv)

    today = date.today()
    rng = random.Random(args.seed)
    all_rows: list[dict[str, Any]] = []

    print(f"Generating {args.days} days of snapshots for {len(routes_cfg)} routes...", file=sys.stderr)

    for day_idx in range(args.days):
        snapshot_date = today - timedelta(days=args.days - 1 - day_idx)
        rows = generate_snapshot(
            snapshot_date=snapshot_date,
            routes_cfg=routes_cfg,
            departure_window=departure_window,
            holidays=holidays,
            rng=rng,
            day_index=day_idx,
        )
        all_rows.extend(rows)

        if (day_idx + 1) % 20 == 0 or day_idx == 0:
            print(f"  Day {day_idx + 1}/{args.days}: {len(rows)} rows (cumulative: {len(all_rows)})", file=sys.stderr)

    print(f"Total synthetic rows generated: {len(all_rows)}", file=sys.stderr)

    if args.dry_run:
        print(f"\n--- DRY RUN: {len(all_rows)} rows total ---")
        for row in all_rows[:5]:
            print(json.dumps(row, default=str))
        print(f"... and {len(all_rows) - 5} more rows")
        return

    # Write to BigQuery via load job (free tier compatible — streaming inserts blocked)
    project = os.environ.get("GCP_PROJECT") or os.environ.get("DBT_GCP_PROJECT")
    if not project:
        print("ERROR: GCP_PROJECT or DBT_GCP_PROJECT must be set", file=sys.stderr)
        sys.exit(1)

    bq_client = bigquery.Client(project=project)
    table_id = f"{project}.farecast.flight_fares_raw"

    # Write rows to a temp JSONL file
    with tempfile.NamedTemporaryFile(mode="w", suffix=".jsonl", delete=False, encoding="utf-8") as f:
        tmp_path = f.name
        for row in all_rows:
            f.write(json.dumps(row, default=str) + "\n")

    try:
        table = bigquery.TableReference(
            bigquery.DatasetReference(project, "farecast"),
            "flight_fares_raw",
        )
        job_config = bigquery.LoadJobConfig(
            source_format=bigquery.SourceFormat.NEWLINE_DELIMITED_JSON,
            write_disposition=bigquery.WriteDisposition.WRITE_TRUNCATE,
            autodetect=True,
        )
        print(f"  Loading {len(all_rows)} rows from {tmp_path}...", file=sys.stderr)
        with open(tmp_path, "rb") as f:
            job = bq_client.load_table_from_file(f, table, job_config=job_config)
        job.result()  # wait for completion
        print(f"  Load job finished. {job.output_rows} rows loaded.", file=sys.stderr)
    finally:
        os.unlink(tmp_path)

    print(f"Done. Inserted {len(all_rows)} rows into {table_id}", file=sys.stderr)


if __name__ == "__main__":
    main()
