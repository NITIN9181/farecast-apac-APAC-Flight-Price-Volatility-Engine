# Service accounts
resource "google_service_account" "ingestion" {
  account_id   = local.sa_names.ingestion
  display_name = "farecast-apac Ingestion Job Service Account"
  description  = "Used by the daily Cloud Run ingestion job to write to BigQuery and read secrets"
}

resource "google_service_account" "serving_api" {
  account_id   = local.sa_names.serving_api
  display_name = "farecast-apac Serving API Service Account"
  description  = "Used by the FastAPI serving layer to read BigQuery predictions and route data"
}

resource "google_service_account" "scheduler" {
  account_id   = local.sa_names.scheduler
  display_name = "farecast-apac Scheduler Service Account"
  description  = "Used by Cloud Scheduler to invoke the ingestion Cloud Run job"
}

resource "google_service_account" "bq_scheduler" {
  account_id   = local.sa_names.bq_scheduler
  display_name = "farecast-apac BQ Scheduled Query Service Account"
  description  = "Used by BigQuery scheduled queries for transforms and model retraining"
}

# IAM roles for ingestion service account
resource "google_project_iam_member" "ingestion_bigquery_job_user" {
  project = var.project_id
  role    = "roles/bigquery.jobUser"
  member  = "serviceAccount:${google_service_account.ingestion.email}"
}

resource "google_project_iam_member" "ingestion_bigquery_data_editor" {
  project = var.project_id
  role    = "roles/bigquery.dataEditor"
  member  = "serviceAccount:${google_service_account.ingestion.email}"
}

resource "google_project_iam_member" "ingestion_secret_accessor" {
  project = var.project_id
  role    = "roles/secretmanager.secretAccessor"
  member  = "serviceAccount:${google_service_account.ingestion.email}"
}

# IAM roles for serving API service account
resource "google_project_iam_member" "serving_api_bigquery_job_user" {
  project = var.project_id
  role    = "roles/bigquery.jobUser"
  member  = "serviceAccount:${google_service_account.serving_api.email}"
}

resource "google_project_iam_member" "serving_api_bigquery_data_viewer" {
  project = var.project_id
  role    = "roles/bigquery.dataViewer"
  member  = "serviceAccount:${google_service_account.serving_api.email}"
}

# IAM roles for scheduler service account
resource "google_project_iam_member" "scheduler_cloudrun_invoker" {
  project = var.project_id
  role    = "roles/run.invoker"
  member  = "serviceAccount:${google_service_account.scheduler.email}"
}

# IAM roles for BQ scheduler service account
resource "google_project_iam_member" "bq_scheduler_bigquery_job_user" {
  project = var.project_id
  role    = "roles/bigquery.jobUser"
  member  = "serviceAccount:${google_service_account.bq_scheduler.email}"
}

resource "google_project_iam_member" "bq_scheduler_bigquery_data_editor" {
  project = var.project_id
  role    = "roles/bigquery.dataEditor"
  member  = "serviceAccount:${google_service_account.bq_scheduler.email}"
}

resource "google_project_iam_member" "bq_scheduler_bigquery_data_viewer" {
  project = var.project_id
  role    = "roles/bigquery.dataViewer"
  member  = "serviceAccount:${google_service_account.bq_scheduler.email}"
}

resource "google_project_iam_member" "bq_scheduler_bqml_editor" {
  project = var.project_id
  role    = "roles/bigquery.mlAdmin"
  member  = "serviceAccount:${google_service_account.bq_scheduler.email}"
}
