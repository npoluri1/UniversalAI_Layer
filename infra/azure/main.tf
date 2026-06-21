provider "azurerm" {
  features {}
}

variable "resource_group_name" {
  description = "Azure Resource Group name"
  type        = string
  default     = "universal-ai-rg"
}

variable "location" {
  description = "Azure region"
  type        = string
  default     = "southeastasia"
}

resource "azurerm_resource_group" "main" {
  name     = var.resource_group_name
  location = var.location
}

resource "azurerm_container_registry" "acr" {
  name                = "universalailayer"
  resource_group_name = azurerm_resource_group.main.name
  location            = azurerm_resource_group.main.location
  sku                 = "Standard"
  admin_enabled       = true
}

resource "azurerm_service_plan" "plan" {
  name                = "universal-ai-plan"
  resource_group_name = azurerm_resource_group.main.name
  location            = azurerm_resource_group.main.location
  os_type             = "Linux"
  sku_name            = "P1v3"
}

resource "azurerm_linux_web_app" "app" {
  name                = "universal-ai-layer"
  resource_group_name = azurerm_resource_group.main.name
  location            = azurerm_resource_group.main.location
  service_plan_id     = azurerm_service_plan.plan.id
  https_only          = true

  site_config {
    application_stack {
      docker_image     = "${azurerm_container_registry.acr.login_server}/universal-ai-layer"
      docker_image_tag = "latest"
    }
    health_check_path = "/health"
    always_on         = true
    minimum_tls_version = "1.2"
  }

  app_settings = {
    APP_ENV           = "production"
    PYTHONUNBUFFERED  = "1"
    DOCKER_REGISTRY_SERVER_URL    = "https://${azurerm_container_registry.acr.login_server}"
    DOCKER_REGISTRY_SERVER_USERNAME = azurerm_container_registry.acr.admin_username
    DOCKER_REGISTRY_SERVER_PASSWORD = azurerm_container_registry.acr.admin_password
  }
}

output "app_url" {
  value = "https://${azurerm_linux_web_app.app.default_hostname}"
}
