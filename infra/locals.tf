locals {
  # Common labels for all resources
  common_labels = {
    project = "farecast-apac"
    managed = "terraform"
  }

  # BigQuery table references used in scheduled queries
  bq_tables = {
    raw         = "${var.bq_dataset_name}.flight_fares_raw"
    processed   = "${var.bq_dataset_name}.flight_fares_processed"
    volatility  = "${var.bq_dataset_name}.route_volatility_30d"
    history     = "${var.bq_dataset_name}.route_price_history"
    predictions = "${var.bq_dataset_name}.bqml_predictions"
  }

  # Cloud Run service names
  service_names = {
    ingestion   = "farecast-ingestion"
    serving_api = "farecast-serving-api"
  }

  # Service account display names
  sa_names = {
    ingestion    = "farecast-ingestion-sa"
    serving_api  = "farecast-serving-api-sa"
    scheduler    = "farecast-scheduler-sa"
    bq_scheduler = "farecast-bq-scheduler-sa"
  }
}
