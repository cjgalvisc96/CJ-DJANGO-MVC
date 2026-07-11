terraform {
  required_version = ">= 1.9"
  required_providers {
    aws = { source = "hashicorp/aws", version = ">= 5.60" }
  }
}

data "aws_region" "current" {}

# AWS-managed RDS secret ({username,password}) injected into the function env at
# deploy so the app's env-driven settings work unchanged.
data "aws_secretsmanager_secret_version" "db" {
  secret_id = var.db_secret_arn
}

data "aws_secretsmanager_secret_version" "app" {
  secret_id = var.app_secret_arn
}

locals {
  db_creds   = jsondecode(data.aws_secretsmanager_secret_version.db.secret_string)
  app_config = jsondecode(data.aws_secretsmanager_secret_version.app.secret_string)
  redis_url  = "redis://${var.cache_address}:${var.cache_port}/0"

  # Shared by the API and migration Lambdas (same image, same env).
  lambda_env = {
    DJANGO_SETTINGS_MODULE = "config.settings.production"
    DEBUG                  = "false"
    ALLOWED_HOSTS          = "*"
    # Admin enabled in all envs (static served by WhiteNoise from the image;
    # sessions live in Postgres). Set "false" to run a stateless API only.
    ADMIN_ENABLED = "true"
    DB_HOST                = var.db_endpoint
    DB_NAME                = var.db_name
    DB_USER                = local.db_creds.username
    DB_PASSWORD            = local.db_creds.password
    DB_PORT                = "5432"
    REDIS_URL              = local.redis_url
    DJANGO_SECRET_KEY      = local.app_config.DJANGO_SECRET_KEY
    KEYCLOAK_SERVER_URL    = local.app_config.KEYCLOAK_SERVER_URL
    KEYCLOAK_REALM         = local.app_config.KEYCLOAK_REALM
    KEYCLOAK_CLIENT_ID     = local.app_config.KEYCLOAK_CLIENT_ID
    SECURE_SSL_REDIRECT    = "false"
  }
}

# --- IAM -------------------------------------------------------------------- #
data "aws_iam_policy_document" "assume" {
  statement {
    actions = ["sts:AssumeRole"]
    principals {
      type        = "Service"
      identifiers = ["lambda.amazonaws.com"]
    }
  }
}

resource "aws_iam_role" "lambda" {
  name               = "${var.name_prefix}-lambda"
  assume_role_policy = data.aws_iam_policy_document.assume.json
}

# VPC ENI management for an in-VPC Lambda.
resource "aws_iam_role_policy_attachment" "vpc" {
  role       = aws_iam_role.lambda.name
  policy_arn = "arn:aws:iam::aws:policy/service-role/AWSLambdaVPCAccessExecutionRole"
}

# X-Ray write access for active tracing.
resource "aws_iam_role_policy_attachment" "xray" {
  role       = aws_iam_role.lambda.name
  policy_arn = "arn:aws:iam::aws:policy/AWSXRayDaemonWriteAccess"
}

data "aws_iam_policy_document" "secrets" {
  statement {
    actions   = ["secretsmanager:GetSecretValue"]
    resources = [var.db_secret_arn, var.app_secret_arn]
  }
}

resource "aws_iam_role_policy" "secrets" {
  name   = "${var.name_prefix}-secrets-read"
  role   = aws_iam_role.lambda.id
  policy = data.aws_iam_policy_document.secrets.json
}

# --- Logs (CMK-encrypted) --------------------------------------------------- #
resource "aws_cloudwatch_log_group" "lambda" {
  name              = "/aws/lambda/${var.name_prefix}-api"
  retention_in_days = var.log_retention_days
  kms_key_id        = var.kms_key_arn
}

resource "aws_cloudwatch_log_group" "apigw" {
  name              = "/aws/apigw/${var.name_prefix}-http"
  retention_in_days = var.log_retention_days
  kms_key_id        = var.kms_key_arn
}

# --- Lambda: API (container image, Django ASGI via Mangum) ------------------ #
resource "aws_lambda_function" "api" {
  function_name = "${var.name_prefix}-api"
  role          = aws_iam_role.lambda.arn
  package_type  = "Image"
  image_uri     = var.image_uri
  memory_size   = var.memory_size
  timeout       = var.timeout

  reserved_concurrent_executions = var.reserved_concurrency

  # Mangum ASGI handler (baked into the image; selects the API entrypoint).
  image_config {
    command = ["config.awslambda.api"]
  }

  tracing_config {
    mode = "Active" # X-Ray end-to-end tracing
  }

  vpc_config {
    subnet_ids         = var.private_subnet_ids
    security_group_ids = [var.lambda_security_group_id]
  }

  environment {
    variables = local.lambda_env
  }

  depends_on = [aws_cloudwatch_log_group.lambda]
}

# --- Lambda: migrations (one-off `manage.py migrate`) ----------------------- #
resource "aws_cloudwatch_log_group" "migrate" {
  name              = "/aws/lambda/${var.name_prefix}-migrate"
  retention_in_days = var.log_retention_days
  kms_key_id        = var.kms_key_arn
}

resource "aws_lambda_function" "migrate" {
  function_name = "${var.name_prefix}-migrate"
  role          = aws_iam_role.lambda.arn
  package_type  = "Image"
  image_uri     = var.image_uri
  memory_size   = 512
  timeout       = var.migrate_timeout

  # Same image, different handler: runs Django migrations then returns.
  image_config {
    command = ["config.awslambda.migrate"]
  }

  vpc_config {
    subnet_ids         = var.private_subnet_ids
    security_group_ids = [var.lambda_security_group_id]
  }

  environment {
    variables = local.lambda_env
  }

  depends_on = [aws_cloudwatch_log_group.migrate]
}

# --- API Gateway HTTP API (cheaper than REST API) --------------------------- #
resource "aws_apigatewayv2_api" "this" {
  name          = "${var.name_prefix}-http"
  protocol_type = "HTTP"
}

resource "aws_apigatewayv2_integration" "lambda" {
  api_id                 = aws_apigatewayv2_api.this.id
  integration_type       = "AWS_PROXY"
  integration_uri        = aws_lambda_function.api.invoke_arn
  payload_format_version = "2.0"
}

resource "aws_apigatewayv2_route" "default" {
  api_id    = aws_apigatewayv2_api.this.id
  route_key = "$default"
  target    = "integrations/${aws_apigatewayv2_integration.lambda.id}"
}

resource "aws_apigatewayv2_stage" "default" {
  api_id      = aws_apigatewayv2_api.this.id
  name        = "$default"
  auto_deploy = true

  access_log_settings {
    destination_arn = aws_cloudwatch_log_group.apigw.arn
    format = jsonencode({
      requestId      = "$context.requestId"
      ip             = "$context.identity.sourceIp"
      requestTime    = "$context.requestTime"
      httpMethod     = "$context.httpMethod"
      routeKey       = "$context.routeKey"
      status         = "$context.status"
      protocol       = "$context.protocol"
      responseLength = "$context.responseLength"
    })
  }
}

resource "aws_lambda_permission" "apigw" {
  statement_id  = "AllowAPIGatewayInvoke"
  action        = "lambda:InvokeFunction"
  function_name = aws_lambda_function.api.function_name
  principal     = "apigateway.amazonaws.com"
  source_arn    = "${aws_apigatewayv2_api.this.execution_arn}/*/*"
}

output "api_endpoint" {
  value = aws_apigatewayv2_stage.default.invoke_url
}

output "lambda_function_name" {
  value = aws_lambda_function.api.function_name
}

output "migrate_function_name" {
  value = aws_lambda_function.migrate.function_name
}

output "migrate_invoke_command" {
  description = "Run the one-off migration Lambda and print its output."
  value       = "aws lambda invoke --function-name ${aws_lambda_function.migrate.function_name} --region ${data.aws_region.current.region} /dev/stdout"
}
