include "root" {
  path = find_in_parent_folders("root.hcl")
}

include "envcommon" {
  path           = "${dirname(find_in_parent_folders("root.hcl"))}/_envcommon/database.hcl"
  merge_strategy = "deep"
}

inputs = {
  max_capacity        = 8
  deletion_protection = true
}
