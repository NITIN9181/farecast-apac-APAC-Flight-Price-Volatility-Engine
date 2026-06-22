-- Seed a few prediction rows for local development
INSERT INTO `farecast.bqml_predictions`
(route, departure_date, predicted_class, confidence, model_version, prediction_date)
VALUES
  ('SIN-KUL', '2026-07-15', 'UP', 0.82, 'v1', CURRENT_DATE()),
  ('HND-NRT', '2026-07-20', 'DOWN', 0.71, 'v1', CURRENT_DATE()),
  ('BKK-DMK', '2026-07-10', 'FLAT', 0.55, 'v1', CURRENT_DATE()),
  ('KUL-PEN', '2026-08-01', 'UP', 0.68, 'v1', CURRENT_DATE()),
  ('CGK-DPS', '2026-07-25', 'WATCH', 0.42, 'v1', CURRENT_DATE());
