terraform {
  required_version = ">= 1.9"
  required_providers {
    aws    = { source = "hashicorp/aws", version = ">= 5.60" }
    random = { source = "hashicorp/random", version = ">= 3.6" }
  }
}

variable "name_prefix" {
  type = string
}

variable "keycloak_server_url" {
  type    = string
  default = ""
}

variable "keycloak_realm" {
  type    = string
  default = "cj-realm"
}

variable "keycloak_client_id" {
  type    = string
  default = "cj-django-api"
}

resource "random_password" "django_secret_key" {
  length  = 64
  special = false
}

# App config secret (Django SECRET_KEY + Keycloak settings). DB credentials are
# managed separately by RDS (manage_master_user_password) in the database module.
resource "aws_secretsmanager_secret" "app" {
  name                    = "${var.name_prefix}-app"
  recovery_window_in_days = 7
}

resource "aws_secretsmanager_secret_version" "app" {
  secret_id = aws_secretsmanager_secret.app.id
  secret_string = jsonencode({
    DJANGO_SECRET_KEY   = random_password.django_secret_key.result
    KEYCLOAK_SERVER_URL = var.keycloak_server_url
    KEYCLOAK_REALM      = var.keycloak_realm
    KEYCLOAK_CLIENT_ID  = var.keycloak_client_id
  })
}

output "app_secret_arn" {
  value = aws_secretsmanager_secret.app.arn
}
