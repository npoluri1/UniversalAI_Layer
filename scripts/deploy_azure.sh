#!/bin/bash
set -euo pipefail

echo "=== Azure Deployment: UniversalAI Layer ==="
ACR_NAME="${ACR_NAME:-universalailayer}"
RESOURCE_GROUP="${RESOURCE_GROUP:-universal-ai-rg}"
APP_NAME="${APP_NAME:-universal-ai-layer}"
TAG=$(git rev-parse --short HEAD)

az acr login --name "$ACR_NAME"

docker build --target=prod -t "$ACR_NAME.azurecr.io/$APP_NAME:$TAG" .
docker tag "$ACR_NAME.azurecr.io/$APP_NAME:$TAG" "$ACR_NAME.azurecr.io/$APP_NAME:latest"
docker push "$ACR_NAME.azurecr.io/$APP_NAME:$TAG"
docker push "$ACR_NAME.azurecr.io/$APP_NAME:latest"

az webapp config container set \
  --name "$APP_NAME" \
  --resource-group "$RESOURCE_GROUP" \
  --docker-custom-image-name "$ACR_NAME.azurecr.io/$APP_NAME:$TAG" \
  --docker-registry-server-url "https://$ACR_NAME.azurecr.io"

az webapp restart --name "$APP_NAME" --resource-group "$RESOURCE_GROUP"

echo "=== Azure Deploy Complete ==="
