# Shared config for the network unit across all environments (DRY).
# Envs override only what differs (e.g. single_nat_gateway) in their own inputs.

terraform {
  source = "${get_repo_root()}/infra/terraform/modules/network"
}

inputs = {
  cidr_block         = "10.0.0.0/16"
  az_count           = 2
  single_nat_gateway = true
}
