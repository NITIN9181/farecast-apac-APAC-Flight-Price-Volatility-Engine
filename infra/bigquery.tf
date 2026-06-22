# BigQuery dataset for all farecast data
resource "google_bigquery_dataset" "farecast" {
  dataset_id    = var.bq_dataset_name
  friendly_name = "farecast-apac Flight Data"
  description   = "APAC flight price data, BQML predictions, and aggregated views for the farecast-apac engine"
  location      = var.bq_region

  labels = local.common_labels

  # Free-tier cost control: expire partitions > 90 days
  default_table_expiration_ms = 90 * 24 * 60 * 60 * 1000

  delete_contents_on_destroy = false
}

# Scheduled query: daily ML.PREDICT refresh
resource "google_bigquery_data_transfer_config" "daily_predictions" {
  depends_on = [
    google_project_service.bigquery,
    google_project_service.bigquery_connection,
    google_service_account.bq_scheduler,
  ]

  display_name           = "farecast-daily-predictions"
  location               = var.bq_region
  data_source_id         = "scheduled_query"
  schedule               = var.bq_prediction_schedule
  destination_dataset_id = var.bq_dataset_name

  params = {
    destination_table_name_template = "bqml_predictions"
    write_disposition               = "WRITE_TRUNCATE"
    query                           = replace(replace(file("${path.module}/../ml/predict.sql"), "`farecast.", "`${var.project_id}.${var.bq_dataset_name}."), "`farecast`", "`${var.project_id}.${var.bq_dataset_name}`")
  }

  service_account_name = google_service_account.bq_scheduler.email
}

# Scheduled query: weekly BQML retrain
resource "google_bigquery_data_transfer_config" "weekly_retrain" {
  depends_on = [
    google_project_service.bigquery,
    google_project_service.bigquery_connection,
    google_service_account.bq_scheduler,
  ]

  display_name           = "farecast-weekly-bqml-retrain"
  location               = var.bq_region
  data_source_id         = "scheduled_query"
  schedule               = var.bqml_retrain_schedule
  destination_dataset_id = var.bq_dataset_name

  params = {
    destination_table_name_template = "bqml_training_log"
    write_disposition               = "WRITE_APPEND"
    query                           = replace(replace(file("${path.module}/../ml/train.sql"), "`farecast.", "`${var.project_id}.${var.bq_dataset_name}."), "`farecast`", "`${var.project_id}.${var.bq_dataset_name}`")
  }

  service_account_name = google_service_account.bq_scheduler.email
}
