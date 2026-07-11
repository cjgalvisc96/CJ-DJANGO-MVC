# Shared config for the network unit across all environments (DRY).
# Envs override only what differs (e.g. single_nat_gateway) in their own inputs.

terraform {
  source = "${get_repo_root()}/infra/terraform/modules/network"
}

dependency "kms" {
  config_path = "../kms"
  mock_outputs = {
    key_arn = "arn:aws:kms:us-east-1:000000000000:key/mock"
  }
  mock_outputs_allowed_terraform_commands = ["validate", "plan", "init"]
}

inputs = {
  cidr_block         = "10.0.0.0/16"
  az_count           = 2
  single_nat_gateway = true
  kms_key_arn        = dependency.kms.outputs.key_arn
}
