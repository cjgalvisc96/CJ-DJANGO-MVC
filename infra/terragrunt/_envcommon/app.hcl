# Shared config for the app unit (Lambda + API Gateway). All inter-unit
# dependencies are wired once here; envs override sizing/concurrency.

terraform {
  source = "${get_repo_root()}/infra/terraform/modules/app"
}

dependency "network" {
  config_path = "../network"
  mock_outputs = {
    private_subnet_ids       = ["subnet-mock-1", "subnet-mock-2"]
    lambda_security_group_id = "sg-mock"
  }
  mock_outputs_allowed_terraform_commands = ["validate", "plan", "init"]
}

dependency "database" {
  config_path = "../database"
  mock_outputs = {
    cluster_endpoint       = "mock.cluster.local"
    database_name          = "cj_django"
    master_user_secret_arn = "arn:aws:secretsmanager:us-east-1:000000000000:secret:mock"
  }
  mock_outputs_allowed_terraform_commands = ["validate", "plan", "init"]
}

dependency "cache" {
  config_path = "../cache"
  mock_outputs = {
    endpoint_address = "mock.cache.local"
    endpoint_port    = 6379
  }
  mock_outputs_allowed_terraform_commands = ["validate", "plan", "init"]
}

dependency "secrets" {
  config_path = "../secrets"
  mock_outputs = {
    app_secret_arn = "arn:aws:secretsmanager:us-east-1:000000000000:secret:app-mock"
  }
  mock_outputs_allowed_terraform_commands = ["validate", "plan", "init"]
}

dependency "ecr" {
  config_path = "../ecr"
  mock_outputs = {
    repository_url = "000000000000.dkr.ecr.us-east-1.amazonaws.com/cj-django-api"
  }
  mock_outputs_allowed_terraform_commands = ["validate", "plan", "init"]
}

dependency "kms" {
  config_path = "../kms"
  mock_outputs = {
    key_arn = "arn:aws:kms:us-east-1:000000000000:key/mock"
  }
  mock_outputs_allowed_terraform_commands = ["validate", "plan", "init"]
}

inputs = {
  # ECR tags are IMMUTABLE — deploy a specific tag (the git SHA) by exporting
  # IMAGE_TAG, e.g.: IMAGE_TAG=$(git rev-parse --short HEAD) task terragrunt:apply
  image_uri                = "${dependency.ecr.outputs.repository_url}:${get_env("IMAGE_TAG", "latest")}"
  kms_key_arn              = dependency.kms.outputs.key_arn
  private_subnet_ids       = dependency.network.outputs.private_subnet_ids
  lambda_security_group_id = dependency.network.outputs.lambda_security_group_id
  db_endpoint              = dependency.database.outputs.cluster_endpoint
  db_name                  = dependency.database.outputs.database_name
  db_secret_arn            = dependency.database.outputs.master_user_secret_arn
  app_secret_arn           = dependency.secrets.outputs.app_secret_arn
  cache_address            = dependency.cache.outputs.endpoint_address
  cache_port               = dependency.cache.outputs.endpoint_port
  memory_size              = 512
  timeout                  = 30
}
