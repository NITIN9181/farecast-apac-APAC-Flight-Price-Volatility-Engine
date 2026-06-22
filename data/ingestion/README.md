# Data Ingestion

Generates synthetic APAC fare data for the `farecast.flight_fares_raw` table in BigQuery.

## Usage

```bash
pip install -r requirements.txt
export GCP_PROJECT=your-project-id
export GOOGLE_APPLICATION_CREDENTIALS=/path/to/sa-key.json
python generate_synthetic.py --backfill
```

## Generator Design

The synthetic generator simulates realistic fare patterns:
- **U-shaped curves** — fares are higher near booking and departure, lowest in the middle
- **Route volatility** — varies by route (e.g., HND-NRT is stable, BKK-DMK swings)
- **Festival spikes** — Songkran, Diwali, Golden Week, Lunar New Year
- **Carrier tiers** — premium vs budget carrier price bands

Run `python generate_synthetic.py --dry-run` to preview rows without writing to BigQuery.

## Route List

Routes are defined in `routes.yaml`. Add or remove routes there — no code changes needed.
