-- farecast/ml/train.sql
-- Train the price direction classifier.
-- IMPORTANT: This uses a time-based split — see AI_WORKFLOW.md D-011.
-- The WHERE clause must always filter to rows BEFORE the evaluation cutoff.
-- Usage:
--   bq query --parameter='train_cutoff_date:DATE:2026-05-25' < ml/train.sql

CREATE OR REPLACE MODEL `farecast.price_direction_model`
OPTIONS (
  model_type              = 'boosted_tree_classifier',
  input_label_cols        = ['price_direction_label'],
  max_iterations          = 50,
  data_split_method       = 'NO_SPLIT',  -- we do our own time-based split below
  -- tree config
  learn_rate              = 0.1,
  l1_reg                  = 0.01,
  l2_reg                  = 0.01,
  min_tree_child_weight   = 5,
  max_tree_depth           = 6
) AS
SELECT
  days_to_departure,
  day_of_week,
  route,
  carrier,
  fare_class,
  route_volatility_30d,
  is_festival_window,
  is_school_holiday,
  price_direction_label
FROM `farecast.flight_fares_processed`
WHERE snapshot_date < @train_cutoff_date
  AND price_direction_label IS NOT NULL;
