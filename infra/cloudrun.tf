# Cloud Run service: FastAPI serving API (always-on, scales to zero)
resource "google_cloud_run_service" "serving_api" {
  depends_on = [google_project_service.cloudrun]

  name     = local.service_names.serving_api
  location = var.region

  template {
    spec {
      service_account_name  = google_service_account.serving_api.email
      container_concurrency = 80
      timeout_seconds       = 60

      containers {
        image = var.serving_api_image

        env {
          name  = "GCP_PROJECT"
          value = var.project_id
        }

        env {
          name  = "BQ_DATASET"
          value = var.bq_dataset_name
        }

        resources {
          limits = {
            cpu    = var.serving_api_cpu
            memory = var.serving_api_memory
          }
        }

        ports {
          container_port = 8080
        }
      }
    }

    metadata {
      annotations = {
        "autoscaling.knative.dev/minScale"        = var.min_instances
        "autoscaling.knative.dev/maxScale"        = var.max_instances
        "run.googleapis.com/cpu-throttling"       = "false"
        "run.googleapis.com/startup-cpu-boost"    = "true"
        "run.googleapis.com/vpc-access-connector" = "null"
        "run.googleapis.com/ingress"              = "all"
        "run.googleapis.com/ingress-status"       = "all"
      }
    }
  }

  traffic {
    percent         = 100
    latest_revision = true
  }

  lifecycle {
    ignore_changes = [
      template[0].metadata[0].annotations["client.knative.dev/user-image"],
      template[0].metadata[0].annotations["run.googleapis.com/client-name"],
      template[0].metadata[0].annotations["run.googleapis.com/client-version"],
      template[0].metadata[0].annotations["run.googleapis.com/operation-id"],
      template[0].metadata[0].annotations["serving.knative.dev/creator"],
      template[0].metadata[0].annotations["serving.knative.dev/lastModifier"],
    ]
  }
}

# Allow unauthenticated HTTP invocations to the serving API
resource "google_cloud_run_service_iam_member" "serving_api_public" {
  location = google_cloud_run_service.serving_api.location
  project  = google_cloud_run_service.serving_api.project
  service  = google_cloud_run_service.serving_api.name
  role     = "roles/run.invoker"
  member   = "allUsers"
}

# Cloud Run job: daily ingestion (ephemeral, no always-on cost)
resource "google_cloud_run_v2_job" "ingestion" {
  depends_on = [google_project_service.cloudrun]

  name     = local.service_names.ingestion
  location = var.region

  template {
    template {
      service_account = google_service_account.ingestion.email
      timeout         = "600s"
      max_retries     = 1

      containers {
        image = var.ingestion_image

        env {
          name  = "GCP_PROJECT"
          value = var.project_id
        }

        env {
          name  = "BQ_DATASET"
          value = var.bq_dataset_name
        }

        env {
          name = "AMADEUS_API_KEY"
          value_source {
            secret_key_ref {
              secret  = google_secret_manager_secret.amadeus_api_key.secret_id
              version = "latest"
            }
          }
        }

        resources {
          limits = {
            cpu    = var.ingestion_job_cpu
            memory = var.ingestion_job_memory
          }
        }
      }
    }
  }

  lifecycle {
    ignore_changes = [
      template[0].template[0].containers[0].image,
    ]
  }
}
