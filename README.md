# farecast-apac — Flight Price Volatility Engine

**Predict whether APAC flight fares will rise, fall, or hold — then estimate a CFAR insurance price from the same signal.**

APAC flight prices can swing 30%+ between booking and departure, leaving travelers guessing whether to buy now or wait. This system answers that question with an ML-powered verdict — BUY NOW / WAIT / WATCH — backed by a transparent confidence score. The same prediction signal drives a Cancel-for-Any-Reason (CFAR) fee estimate, connecting price-forecast infrastructure to insurance pricing.

The pipeline runs entirely within the GCP free tier: synthetic fare data → BigQuery ML boosted tree → FastAPI serving layer → React dashboard. Designed for v1 demonstration; ready for production data from Amadeus, Duffel, or any fare API.

---

## Architecture

```
┌─────────────────────────────────────────────────────────────┐
│  data/ingestion/                                            │
│  generate_synthetic.py       ───►  BigQuery (flight_fares_raw)│
│  (replaces Amadeus API)             │ partitioned by date    │
└─────────────────────────────────────┤ clustered by route     │
                                      ▼                        │
┌─────────────────────────────────────────────────────────────┐
│  data/dbt/                                                   │
│  stg_flight_fares        ───►  flight_fares_processed       │
│  int_flight_fares_windowed     route_volatility_30d          │
│  flight_fares_processed        route_price_history           │
│  route_volatility_30d                                        │
│  route_price_history                                         │
└─────────────────────────────────────┤                        │
                                      ▼                        │
┌─────────────────────────────────────────────────────────────┐
│  ml/                                                         │
│  train.sql     ───►  BQML boosted tree classifier           │
│  evaluate.sql  ───►  ML.EVALUATE + confusion matrix         │
│  predict.sql   ───►  bqml_predictions table (daily)         │
└─────────────────────────────────────┤                        │
                                      ▼                        │
┌─────────────────────────────────────────────────────────────┐
│  api/ (FastAPI)                       ┌────────────────────┐ │
│  /v1/recommendation    ────►  BUY NOW / WAIT / WATCH       │ │
│  /v1/routes/heatmap    ────►  volatility grid              │ │
│  /v1/routes/{route}/trend ──►  historical + predicted band │ │
│  /health               ────►  prediction freshness check   │ │
└─────────────────────────────────────┤                        │
                                      ▼                        │
┌─────────────────────────────────────────────────────────────┐
│  dashboard/ (React + TypeScript + Recharts)                  │
│  RouteSearchBar  →  VerdictCard  →  PriceTrendChart         │
│  APACHeatmap     →  CFARFeeCalculator                        │
└─────────────────────────────────────────────────────────────┘
```

Data flows one direction: ingestion → transforms → ML → API → dashboard. Changes to upstream schemas must propagate downstream; see `AI_WORKFLOW.md` for cross-layer change protocol.

---

## How It Works

**1. Fare Data** — A synthetic generator simulates daily fare snapshots for 15+ APAC routes (SIN-KUL, HND-NRT, BKK-DMK, KUL-PEN, etc.) with realistic patterns: carrier price tiers, day-of-week effects, and volatility clusters around holidays. Each row is a `(route, departure_date, snapshot_date, price_usd, carrier)` observation written to BigQuery.

**2. Feature Engineering (dbt)** — Raw observations are transformed into features the model can learn from: `days_to_departure`, 7-day price lag, 30-day rolling volatility, and `price_direction_label` (`UP` if price rose >+3%, `DOWN` if it fell >-3%, `FLAT` between those thresholds).

**3. ML Model (BigQuery ML)** — A gradient-boosted tree classifier is trained on historical features to predict one of three classes: UP, DOWN, or FLAT. The model achieves ~52% accuracy across all classes, beating the dominant-class baseline (always-FLAT at ~19%) by roughly 2.7×. A daily scheduled query writes predictions to the serving table.

**4. Recommendation (FastAPI)** — The serving layer maps `predicted_class + confidence` to a verdict:

- **BUY NOW** — high-confidence (≥65%) UP prediction: fares are likely to rise, lock in the current price.
- **WAIT** — high-confidence (≥65%) DOWN prediction: fares are likely to drop, hold off.
- **WATCH** — low-confidence prediction or FLAT: not enough signal, check back tomorrow.

  Confidence below 65% defers to WATCH — the system is honest about uncertainty rather than guessing.

**5. CFAR Fee Estimate** — Prediction confidence is fed through a risk-multiplier lookup table to produce a CFAR insurance fee estimate. Higher confidence in a price increase → higher multiplier → higher insurance cost. This connects ML prediction infrastructure directly to insurance pricing without requiring actuarial claims data (a v1 simplification; replaceable with a trained model in v2).

**6. Dashboard (React)** — Five components: route search, verdict card with flip-reveal animation, price trend chart with predicted band, APAC heatmap of route volatility, and CFAR fee calculator. Recharts renders the trend line; Tailwind CSS references design tokens from a single source of truth.

---

## Quick Start

### Prerequisites

- Python 3.12+
- Node.js 20+
- GCP project with BigQuery enabled
- Service account key with BigQuery read/write permissions

### 1. Data Ingestion

```bash
# Set up Python
cd data/ingestion
pip install -r requirements.txt

# Generate synthetic fare data (replaces decommissioned Amadeus test API)
export GCP_PROJECT=your-project-id
export GOOGLE_APPLICATION_CREDENTIALS=/path/to/sa-key.json
python generate_synthetic.py --backfill
```

The generator creates realistic APAC fare patterns: U-shaped price curves, festival spikes (Songkran, Diwali, Golden Week), and route-specific volatility. See `data/ingestion/README.md` for details.

### 2. dbt Transforms

```bash
cd data/dbt
dbt deps
dbt run
```

This builds `flight_fares_processed`, `route_volatility_30d`, and `route_price_history` from the raw data. The staging layer casts columns; the intermediate layer adds window features (7-day lag, 30-day stddev); the mart layer produces the final cleaned table with `price_direction_label`.

### 3. ML Model

Run these BigQuery queries in order. Each query takes ~30 seconds on free-tier slot capacity.

```bash
bq query --use_legacy_sql=false --parameter='train_cutoff_date:DATE:2026-05-01' "$(cat ml/train.sql)"
bq query --use_legacy_sql=false --parameter='eval_start_date:DATE:2026-05-01' "$(cat ml/evaluate.sql)"
bq query --use_legacy_sql=false "$(cat ml/predict.sql)"
```

### 4. API Server

```bash
cd api
pip install -r requirements.txt
uvicorn main:app --reload
```

Available at `http://localhost:8000`. Try:

```bash
curl http://localhost:8000/v1/recommendation?route=SIN-KUL&departure_date=2026-07-15
curl http://localhost:8000/v1/routes/heatmap
curl http://localhost:8000/v1/routes/SIN-KUL/trend?departure_date=2026-07-15
```

### 5. Dashboard

```bash
cd dashboard
npm install
npm run dev
```

Opens at `http://localhost:5173`. Select a route, see the verdict with confidence score, explore the trend chart and heatmap, and calculate CFAR fee estimates.

---

## Environment Variables

| Variable | Required | Default | Description |
|---|---|---|---|
| `GCP_PROJECT` | Yes | — | GCP project ID for BigQuery |
| `GOOGLE_APPLICATION_CREDENTIALS` | For local dev | — | Path to service account JSON key |
| `API_HOST` | Dashboard only | `http://localhost:8000` | Base URL for the FastAPI serving layer |

---

## Testing

### API (31 tests, all passing)

```bash
cd api
pytest -v
```

Tests cover: CFAR multiplier boundary conditions, recommendation mapping at confidence thresholds, endpoint HTTP codes and error envelopes, health freshness check, and heatmap/trend response shapes. All API tests mock BigQuery calls.

### Dashboard

```bash
cd dashboard
npm test
```

### dbt

```bash
cd data/dbt
dbt test
```

Validates column assertions: not-null checks on `price_usd`, accepted values for `price_direction_label` (`UP` / `DOWN` / `FLAT`), and referential integrity.

---

## v1 Simplifications

This project is honest about its v1 scope. The following are documented simplifications that would be productionized in v2:

| Area | v1 Approach | v2 Target |
|---|---|---|
| **Data source** | Synthetic fare generator (realistic patterns but not live) | Amadeus Self-Service API or Duffel |
| **CFAR multiplier** | Static lookup table keyed by confidence + days-to-departure | Trained model on booking-outcome data |
| **Fare classes** | Economy only | Business, first class |
| **Currency** | USD only | Local currencies (SGD, JPY, THB, IDR, MYR) |
| **Route list** | Static YAML config (15 routes) | Auto-discovery from fare API coverage |
| **Model retraining** | Weekly full retrain (`CREATE OR REPLACE MODEL`) | Incremental training with data drift detection |
| **Caching** | Single-instance in-memory, TTL 1 hour | Distributed cache (Redis / Cloud Memorystore) |

---

## Why CFAR?

Cancel-for-Any-Reason insurance pricing depends on the probability of a claim being filed. When a traveler buys CFAR coverage, the insurer is on the hook if the trip is cancelled for any unlisted reason — and the largest driver of cancellation is a price drop after booking.

This project demonstrates that price-prediction confidence is a natural input to CFAR pricing: the more confident the model is that fares will rise (BUY NOW), the lower the cancellation risk, and the cheaper the insurance. Conversely, a predicted price drop (WAIT) signals higher cancellation risk and a higher premium.

The current CFAR estimate uses a static multiplier lookup table keyed by confidence and days-to-departure — a v1 simplification that will be replaced by a trained model once booking-outcome data is available.

---

## License

MIT. Not intended for production use.
