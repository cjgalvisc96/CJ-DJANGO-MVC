# Shared config for the Aurora Serverless v2 unit. The network dependency and
# baseline sizing live here; envs override capacity / protection.

terraform {
  source = "${get_repo_root()}/infra/terraform/modules/database"
}

dependency "network" {
  config_path = "../network"
  mock_outputs = {
    private_subnet_ids         = ["subnet-mock-1", "subnet-mock-2"]
    database_security_group_id = "sg-mock"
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
  private_subnet_ids = dependency.network.outputs.private_subnet_ids
  security_group_id  = dependency.network.outputs.database_security_group_id
  kms_key_arn        = dependency.kms.outputs.key_arn
  min_capacity       = 0.5
  max_capacity       = 2
}
