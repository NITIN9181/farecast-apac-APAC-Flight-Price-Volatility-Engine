# Cloud Scheduler: daily trigger for the ingestion Cloud Run job
resource "google_cloud_scheduler_job" "daily_ingestion" {
  depends_on = [google_project_service.cloudscheduler]

  name             = "farecast-daily-ingestion"
  description      = "Triggers the farecast ingestion Cloud Run job daily at 4am UTC"
  schedule         = var.ingestion_schedule
  time_zone        = var.scheduler_timezone
  attempt_deadline = "600s"

  retry_config {
    retry_count          = 2
    min_backoff_duration = "30s"
    max_backoff_duration = "300s"
    max_doublings        = 3
  }

  http_target {
    http_method = "POST"
    uri         = "https://${var.region}-run.googleapis.com/apis/run.googleapis.com/v1/namespaces/${var.project_id}/jobs/${google_cloud_run_v2_job.ingestion.name}:run"

    oauth_token {
      service_account_email = google_service_account.scheduler.email
    }
  }
}
