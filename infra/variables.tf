variable "project_id" {
  description = "GCP project ID to deploy into"
  type        = string
  default     = "farecast-apac-demo"
}

variable "region" {
  description = "GCP region for Cloud Run and other regional resources"
  type        = string
  default     = "us-central1"
}

variable "ingestion_image" {
  description = "Container image for the daily ingestion job (Cloud Run)"
  type        = string
  default     = "gcr.io/farecast-apac-demo/ingestion:latest"
}

variable "serving_api_image" {
  description = "Container image for the FastAPI serving layer (Cloud Run)"
  type        = string
  default     = "gcr.io/farecast-apac-demo/serving-api:latest"
}

variable "ingestion_schedule" {
  description = "Cron schedule for daily ingestion (UTC)"
  type        = string
  default     = "0 4 * * *"
}

variable "bq_dataset_name" {
  description = "BigQuery dataset name for fare data"
  type        = string
  default     = "farecast"
}

variable "bq_region" {
  description = "BigQuery dataset location"
  type        = string
  default     = "US"
}

variable "scheduler_timezone" {
  description = "Timezone for Cloud Scheduler"
  type        = string
  default     = "Etc/UTC"
}

variable "bqml_retrain_schedule" {
  description = "Cron schedule for weekly BQML retrain (Sunday 5am UTC)"
  type        = string
  default     = "0 5 * * 0"
}

variable "bq_prediction_schedule" {
  description = "Cron schedule for daily BQML predictions (daily 6am UTC)"
  type        = string
  default     = "0 6 * * *"
}

variable "serving_api_cpu" {
  description = "CPU allocation for serving API Cloud Run service"
  type        = string
  default     = "1"
}

variable "serving_api_memory" {
  description = "Memory allocation for serving API Cloud Run service"
  type        = string
  default     = "256Mi"
}

variable "ingestion_job_cpu" {
  description = "CPU allocation for ingestion job Cloud Run service"
  type        = string
  default     = "1"
}

variable "ingestion_job_memory" {
  description = "Memory allocation for ingestion job Cloud Run service"
  type        = string
  default     = "512Mi"
}

variable "min_instances" {
  description = "Minimum number of Cloud Run instances for the serving API (0 to scale to zero)"
  type        = number
  default     = 0
}

variable "max_instances" {
  description = "Maximum number of Cloud Run instances for the serving API"
  type        = number
  default     = 2
}
