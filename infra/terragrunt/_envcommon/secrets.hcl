# Shared config for the Secrets Manager unit. Envs may override the Keycloak URL.

terraform {
  source = "${get_repo_root()}/infra/terraform/modules/secrets"
}

dependency "kms" {
  config_path = "../kms"
  mock_outputs = {
    key_arn = "arn:aws:kms:us-east-1:000000000000:key/mock"
  }
  mock_outputs_allowed_terraform_commands = ["validate", "plan", "init"]
}

inputs = {
  keycloak_server_url = ""
  keycloak_realm      = "cj-realm"
  keycloak_client_id  = "cj-django-api"
  kms_key_arn         = dependency.kms.outputs.key_arn
}
