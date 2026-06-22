# Secret Manager: Amadeus API key (value set via gcloud, never in Terraform state as plaintext)
resource "google_secret_manager_secret" "amadeus_api_key" {
  depends_on = [google_project_service.secretmanager]

  secret_id = "amadeus-api-key"
  labels    = local.common_labels

  replication {
    auto {}
  }
}

# Note: The secret version is NOT managed here — the actual API key value
# must be added manually after `terraform apply`:
#   echo -n 'your-amadeus-key' | \
#     gcloud secrets versions add amadeus-api-key --data-file=-
#
# This avoids committing the key to Terraform state.
