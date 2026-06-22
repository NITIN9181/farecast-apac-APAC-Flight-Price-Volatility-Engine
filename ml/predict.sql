-- farecast/ml/predict.sql
-- Refresh daily prediction table. Run after ingestion job completes.
-- Usage:
--   bq query < ml/predict.sql

CREATE OR REPLACE TABLE `farecast.bqml_predictions` AS
SELECT
  p.route,
  p.departure_date,
  p.predicted_price_direction_label       AS predicted_class,
  p.predicted_price_direction_label_probs AS class_probabilities,
  -- Extract max probability as confidence score
  (SELECT MAX(prob.prob)
   FROM UNNEST(p.predicted_price_direction_label_probs) AS prob) AS confidence,
  'price_direction_model_v1'              AS model_version,
  CURRENT_DATE()                          AS prediction_date
FROM ML.PREDICT(
  MODEL `farecast.price_direction_model`,
  (
    SELECT
      days_to_departure, day_of_week, route, carrier, fare_class,
      route_volatility_30d, is_festival_window, is_school_holiday,
      departure_date
    FROM `farecast.flight_fares_processed`
    WHERE snapshot_date = CURRENT_DATE()  -- predict only on today's snapshot
  )
) AS p;
