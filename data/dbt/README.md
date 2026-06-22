# dbt Transforms — farecast-apac

Transforms raw fare snapshots into feature-engineered tables for BQML training and API serving.

## Models

| Layer | Model | Description |
|---|---|---|
| Staging | `stg_flight_fares` | Column renaming and type casting from raw |
| Intermediate | `int_flight_fares_windowed` | 7-day lag, 30-day stddev window functions |
| Mart | `flight_fares_processed` | Cleaned table with `price_direction_label` for ML |
| Mart | `route_volatility_30d` | Per-route volatility aggregation for heatmap |
| Mart | `route_price_history` | Daily price series for trend chart |

## Usage

```bash
dbt deps
dbt run
dbt test
```
