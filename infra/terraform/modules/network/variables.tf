variable "name_prefix" {
  type        = string
  description = "Prefix for resource names, e.g. cj-django-dev."
}

variable "cidr_block" {
  type        = string
  description = "VPC CIDR."
  default     = "10.0.0.0/16"
}

variable "az_count" {
  type        = number
  description = "Number of AZs to spread subnets across."
  default     = 2
}

variable "single_nat_gateway" {
  type        = bool
  description = "Use one shared NAT gateway (cost-optimized). Set false for one-per-AZ HA."
  default     = true
}

variable "kms_key_arn" {
  type        = string
  description = "CMK ARN used to encrypt VPC flow-log group."
}

variable "flow_log_retention_days" {
  type    = number
  default = 14
}
