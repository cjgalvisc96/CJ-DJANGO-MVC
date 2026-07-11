locals {
  environment = "Local"
  region      = "us-east-1"
  name_prefix = "cj-django-local"
  # Presence of aws_endpoint switches root.hcl to floci + local state.
  # floci is published on 4567 (not 4566) to avoid clashing with other local stacks.
  aws_endpoint = "http://localhost:4567"
  # Unused for the local backend, but referenced by root.hcl.
  state_bucket = "unused-local"
  lock_table   = "unused-local"
}
