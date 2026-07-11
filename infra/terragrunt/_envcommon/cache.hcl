# Shared config for the ElastiCache Serverless unit.

terraform {
  source = "${get_repo_root()}/infra/terraform/modules/cache"
}

dependency "network" {
  config_path = "../network"
  mock_outputs = {
    private_subnet_ids      = ["subnet-mock-1", "subnet-mock-2"]
    cache_security_group_id = "sg-mock"
  }
  mock_outputs_allowed_terraform_commands = ["validate", "plan", "init"]
}

inputs = {
  private_subnet_ids  = dependency.network.outputs.private_subnet_ids
  security_group_id   = dependency.network.outputs.cache_security_group_id
  max_storage_gb      = 1
  max_ecpu_per_second = 3000
}
