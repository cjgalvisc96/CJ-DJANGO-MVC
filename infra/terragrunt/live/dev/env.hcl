locals {
  environment  = "Dev" # must be one of Dev/Stage/Prod per the org tagging policy
  region       = "us-east-1"
  name_prefix  = "cj-django-dev"
  state_bucket = "cj-django-mvc-tfstate-dev"
  lock_table   = "cj-django-mvc-tflock"
}
