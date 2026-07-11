locals {
  environment = "Local"
  region      = "us-east-1"
  name_prefix = "cj-django-local"
  # Presence of aws_endpoint switches root.hcl to floci + local state.
  aws_endpoint = "http://localhost:4566"
  # Unused for the local backend, but referenced by root.hcl.
  state_bucket = "unused-local"
  lock_table   = "unused-local"
}
