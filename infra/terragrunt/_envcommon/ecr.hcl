# Shared config for the ECR unit (no per-env variation).

terraform {
  source = "${get_repo_root()}/infra/terraform/modules/ecr"
}
