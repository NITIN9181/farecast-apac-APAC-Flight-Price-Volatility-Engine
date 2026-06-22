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
