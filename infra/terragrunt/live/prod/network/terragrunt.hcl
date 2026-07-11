include "root" {
  path = find_in_parent_folders("root.hcl")
}

include "envcommon" {
  path           = "${dirname(find_in_parent_folders("root.hcl"))}/_envcommon/network.hcl"
  merge_strategy = "deep"
}

# One NAT per AZ for production HA.
inputs = {
  single_nat_gateway = false
}
