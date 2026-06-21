provider "google" {
  project = var.project_id
  region  = var.region
}

variable "project_id" {
  description = "GCP Project ID"
  type        = string
  default     = "universal-ai-layer"
}

variable "region" {
  description = "GCP Region"
  type        = string
  default     = "asia-southeast1"
}

resource "google_cloud_run_service" "universal_ai" {
  name     = "universal-ai-layer"
  location = var.region

  template {
    spec {
      containers {
        image = "gcr.io/${var.project_id}/universal-ai-layer:latest"
        ports {
          container_port = 8080
        }
        resources {
          limits = {
            cpu    = "2"
            memory = "2Gi"
          }
        }
        env {
          name  = "APP_ENV"
          value = "production"
        }
      }
      container_concurrency = 80
      timeout_seconds       = 300
    }
  }

  traffic {
    percent         = 100
    latest_revision = true
  }
}

data "google_iam_policy" "noauth" {
  binding {
    role = "roles/run.invoker"
    members = ["allUsers"]
  }
}

resource "google_cloud_run_service_iam_policy" "public" {
  location    = google_cloud_run_service.universal_ai.location
  project     = google_cloud_run_service.universal_ai.project
  service     = google_cloud_run_service.universal_ai.name
  policy_data = data.google_iam_policy.noauth.policy_data
}

resource "google_artifact_registry_repository" "main" {
  location      = var.region
  repository_id = "universal-ai-layer"
  description   = "UniversalAI Layer container images"
  format        = "DOCKER"
}

output "service_url" {
  value = google_cloud_run_service.universal_ai.status[0].url
}
