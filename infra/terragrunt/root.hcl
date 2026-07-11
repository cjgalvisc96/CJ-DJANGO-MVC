# Root Terragrunt config — included by every unit via find_in_parent_folders.
# Provides remote state, the AWS provider (with org-mandated default tags), and
# common inputs. Per-environment values come from the nearest env.hcl.
#
# When env.hcl sets `aws_endpoint` (the `local` env → floci), the provider is
# retargeted at the local emulator and state is kept on local disk.

locals {
  env_vars     = read_terragrunt_config(find_in_parent_folders("env.hcl"))
  environment  = local.env_vars.locals.environment
  region       = local.env_vars.locals.region
  name_prefix  = local.env_vars.locals.name_prefix
  state_bucket = local.env_vars.locals.state_bucket
  lock_table   = local.env_vars.locals.lock_table

  aws_endpoint = try(local.env_vars.locals.aws_endpoint, "")
  is_local     = local.aws_endpoint != ""

  # floci (local AWS emulator) provider extras — test creds, skipped validations,
  # and every used service endpoint pointed at the emulator.
  local_provider_extra = <<-EOT
      access_key                  = "test"
      secret_key                  = "test"
      skip_credentials_validation = true
      skip_metadata_api_check     = true
      skip_requesting_account_id  = true
      s3_use_path_style           = true
      endpoints {
        apigatewayv2   = "${local.aws_endpoint}"
        cloudwatchlogs = "${local.aws_endpoint}"
        ec2            = "${local.aws_endpoint}"
        ecr            = "${local.aws_endpoint}"
        elasticache    = "${local.aws_endpoint}"
        iam            = "${local.aws_endpoint}"
        lambda         = "${local.aws_endpoint}"
        rds            = "${local.aws_endpoint}"
        s3             = "${local.aws_endpoint}"
        secretsmanager = "${local.aws_endpoint}"
        sts            = "${local.aws_endpoint}"
      }
  EOT

  provider_extra = local.is_local ? local.local_provider_extra : ""
}

remote_state {
  backend = local.is_local ? "local" : "s3"
  generate = {
    path      = "backend.tf"
    if_exists = "overwrite_terragrunt"
  }
  config = local.is_local ? {
    path = "${get_terragrunt_dir()}/terraform.tfstate"
    } : {
    bucket         = local.state_bucket
    key            = "${path_relative_to_include()}/terraform.tfstate"
    region         = local.region
    encrypt        = true
    dynamodb_table = local.lock_table
  }
}

# The org tagging policy requires Service (any) + Environment (Dev/Stage/Prod)
# on every taggable resource; default_tags applies them fleet-wide.
generate "provider" {
  path      = "provider.tf"
  if_exists = "overwrite_terragrunt"
  contents  = <<-EOF
    provider "aws" {
      region = "${local.region}"
      default_tags {
        tags = {
          Service     = "cj-django-mvc"
          Environment = "${local.environment}"
          ManagedBy   = "terragrunt"
        }
      }
${local.provider_extra}
    }
  EOF
}

# Modern retry handling (replaces the deprecated retryable_errors list).
errors {
  retry "transient" {
    retryable_errors   = [".*(?i)(timeout|connection reset|TLS handshake|throttl|rate exceeded).*"]
    max_attempts       = 3
    sleep_interval_sec = 5
  }
}

inputs = {
  name_prefix = local.name_prefix
}
