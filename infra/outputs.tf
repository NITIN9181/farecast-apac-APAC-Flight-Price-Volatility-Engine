output "serving_api_url" {
  description = "URL of the farecast serving API on Cloud Run"
  value       = google_cloud_run_service.serving_api.status[0].url
}

output "ingestion_job_name" {
  description = "Name of the Cloud Run ingestion job"
  value       = google_cloud_run_v2_job.ingestion.name
}

output "ingestion_scheduler_name" {
  description = "Name of the daily ingestion Cloud Scheduler job"
  value       = google_cloud_scheduler_job.daily_ingestion.name
}

output "bq_dataset" {
  description = "BigQuery dataset name for farecast data"
  value       = google_bigquery_dataset.farecast.dataset_id
}

output "serving_api_service_account" {
  description = "Service account email used by the serving API"
  value       = google_service_account.serving_api.email
}

output "ingestion_service_account" {
  description = "Service account email used by the ingestion job"
  value       = google_service_account.ingestion.email
}
