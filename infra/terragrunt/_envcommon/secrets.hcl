# Shared config for the Secrets Manager unit. Envs may override the Keycloak URL.

terraform {
  source = "${get_repo_root()}/infra/terraform/modules/secrets"
}

inputs = {
  keycloak_server_url = ""
  keycloak_realm      = "cj-realm"
  keycloak_client_id  = "cj-django-api"
}
