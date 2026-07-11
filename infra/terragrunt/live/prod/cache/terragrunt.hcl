include "root" {
  path = find_in_parent_folders("root.hcl")
}

include "envcommon" {
  path           = "${dirname(find_in_parent_folders("root.hcl"))}/_envcommon/cache.hcl"
  merge_strategy = "deep"
}

inputs = {
  max_storage_gb      = 5
  max_ecpu_per_second = 15000
}
