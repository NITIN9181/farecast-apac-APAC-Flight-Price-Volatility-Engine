-- farecast/ml/evaluate.sql
-- Evaluate on time-based holdout (data AFTER train_cutoff_date).
-- Run ML.EVALUATE, then per-class confusion matrix, then FLAT baseline.
-- NEVER use a random split — see AI_WORKFLOW.md D-011.
-- Usage:
--   bq query --parameter='eval_start_date:DATE:2026-05-25' < ml/evaluate.sql

-- 1. Overall evaluation metrics
SELECT 'MODEL' as metric_type, *
FROM ML.EVALUATE(
  MODEL `farecast.price_direction_model`,
  (
    SELECT
      days_to_departure, day_of_week, route, carrier, fare_class,
      route_volatility_30d, is_festival_window, is_school_holiday,
      price_direction_label
    FROM `farecast.flight_fares_processed`
    WHERE snapshot_date >= @eval_start_date
      AND price_direction_label IS NOT NULL
  )
);

-- 2. Naive baseline — always predict FLAT
-- Compare this to the model accuracy below.
-- Model must beat this to meet SPEC.md §14 success criteria.
SELECT
  'FLAT_BASELINE' AS metric_type,
  ROUND(COUNTIF(price_direction_label = 'FLAT') / COUNT(*), 4) AS accuracy,
  COUNT(*) AS total_rows
FROM `farecast.flight_fares_processed`
WHERE snapshot_date >= @eval_start_date;

-- 3. Per-class confusion matrix
SELECT *
FROM ML.CONFUSION_MATRIX(
  MODEL `farecast.price_direction_model`,
  (
    SELECT
      days_to_departure, day_of_week, route, carrier, fare_class,
      route_volatility_30d, is_festival_window, is_school_holiday,
      price_direction_label
    FROM `farecast.flight_fares_processed`
    WHERE snapshot_date >= @eval_start_date
  )
);

-- 4. Per-class precision and recall
SELECT
  predicted_label,
  ROUND(SUM(CASE WHEN predicted_label = expected_label THEN 1 ELSE 0 END) / COUNT(*), 4) AS precision,
  ROUND(SAFE_DIVIDE(
    SUM(CASE WHEN predicted_label = expected_label THEN 1 ELSE 0 END),
    SUM(COUNTIF(expected_label = predicted_label)) OVER(PARTITION BY expected_label)
  ), 4) AS recall,
  COUNT(*) AS total_predictions
FROM (
  SELECT
    predicted_price_direction_label AS predicted_label,
    price_direction_label AS expected_label
  FROM ML.PREDICT(
    MODEL `farecast.price_direction_model`,
    (
      SELECT
        days_to_departure, day_of_week, route, carrier, fare_class,
        route_volatility_30d, is_festival_window, is_school_holiday,
        price_direction_label
      FROM `farecast.flight_fares_processed`
      WHERE snapshot_date >= @eval_start_date
    )
  )
)
GROUP BY predicted_label
ORDER BY predicted_label;
