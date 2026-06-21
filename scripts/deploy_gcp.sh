#!/bin/bash
set -euo pipefail

echo "=== GCP Deployment: UniversalAI Layer ==="
PROJECT_ID="${PROJECT_ID:-universal-ai-layer}"
REGION="${REGION:-asia-southeast1}"
SERVICE_NAME="universal-ai-layer"
TAG=$(git rev-parse --short HEAD)

gcloud builds submit --tag "gcr.io/$PROJECT_ID/$SERVICE_NAME:$TAG" --project "$PROJECT_ID"
gcloud builds submit --tag "gcr.io/$PROJECT_ID/$SERVICE_NAME:latest" --project "$PROJECT_ID"

gcloud run deploy "$SERVICE_NAME" \
  --image "gcr.io/$PROJECT_ID/$SERVICE_NAME:$TAG" \
  --platform managed \
  --region "$REGION" \
  --allow-unauthenticated \
  --memory 2Gi \
  --cpu 2 \
  --min-instances 1 \
  --max-instances 10 \
  --concurrency 80 \
  --timeout 300 \
  --set-env-vars "PYTHONUNBUFFERED=1,APP_ENV=production" \
  --project "$PROJECT_ID"

echo "=== GCP Deploy Complete ==="
