variable "name_prefix" {
  type = string
}

variable "image_uri" {
  type        = string
  description = "ECR image URI (repo:tag) for the Django ASGI Lambda container."
}

variable "private_subnet_ids" {
  type = list(string)
}

variable "lambda_security_group_id" {
  type = string
}

variable "db_endpoint" {
  type = string
}

variable "db_name" {
  type = string
}

variable "db_secret_arn" {
  type = string
}

variable "app_secret_arn" {
  type = string
}

variable "kms_key_arn" {
  type        = string
  description = "CMK ARN for encrypting CloudWatch log groups."
}

variable "cache_address" {
  type = string
}

variable "cache_port" {
  type = number
}

variable "memory_size" {
  type    = number
  default = 512
}

variable "timeout" {
  type    = number
  default = 30
}

variable "migrate_timeout" {
  type        = number
  description = "Timeout for the one-off migration Lambda (migrations can be slow)."
  default     = 300
}

variable "log_retention_days" {
  type    = number
  default = 14
}

variable "reserved_concurrency" {
  type        = number
  description = "-1 for unreserved; set a cap to bound concurrent Aurora connections."
  default     = -1
}
