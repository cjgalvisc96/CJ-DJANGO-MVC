# Shared config for the KMS unit (one CMK per environment, no dependencies).

terraform {
  source = "${get_repo_root()}/infra/terraform/modules/kms"
}
