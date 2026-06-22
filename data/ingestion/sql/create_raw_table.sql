-- Create the raw fare table in BigQuery.
-- Run this via bq query or BQ console after creating the farecast dataset.
-- See BUILD_PROMPT.md Phase 1.1-1.2.

CREATE TABLE IF NOT EXISTS `farecast.flight_fares_raw` (
  snapshot_date   DATE         NOT NULL,
  route           STRING       NOT NULL,
  origin          STRING       NOT NULL,
  destination     STRING       NOT NULL,
  departure_date  DATE         NOT NULL,
  carrier         STRING,
  fare_class      STRING,
  price_usd       NUMERIC,
  raw_response    JSON
)
PARTITION BY snapshot_date
CLUSTER BY route;
