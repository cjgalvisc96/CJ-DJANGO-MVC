# Shared config for the ECR unit (no per-env variation).

terraform {
  source = "${get_repo_root()}/infra/terraform/modules/ecr"
}

dependency "kms" {
  config_path = "../kms"
  mock_outputs = {
    key_arn = "arn:aws:kms:us-east-1:000000000000:key/mock"
  }
  mock_outputs_allowed_terraform_commands = ["validate", "plan", "init"]
}

inputs = {
  kms_key_arn = dependency.kms.outputs.key_arn
}
