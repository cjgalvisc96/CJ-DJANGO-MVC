locals {
  environment  = "Prod"
  region       = "us-east-1"
  name_prefix  = "cj-django-prod"
  state_bucket = "cj-django-mvc-tfstate-prod"
  lock_table   = "cj-django-mvc-tflock"
}
