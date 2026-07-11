terraform {
  required_version = ">= 1.9"
  required_providers {
    aws = { source = "hashicorp/aws", version = ">= 5.60" }
  }
}

variable "name_prefix" {
  type = string
}

variable "private_subnet_ids" {
  type = list(string)
}

variable "security_group_id" {
  type = string
}

variable "max_storage_gb" {
  type        = number
  description = "Upper bound on cache data storage (caps usage-based cost)."
  default     = 2
}

variable "max_ecpu_per_second" {
  type    = number
  default = 5000
}

# ElastiCache Serverless (Valkey/Redis): pay-per-use with no fixed node cost;
# caps bound the usage-based spend.
resource "aws_elasticache_serverless_cache" "this" {
  engine               = "valkey"
  name                 = "${var.name_prefix}-cache"
  subnet_ids           = var.private_subnet_ids
  security_group_ids   = [var.security_group_id]
  major_engine_version = "8"

  cache_usage_limits {
    data_storage {
      maximum = var.max_storage_gb
      unit    = "GB"
    }
    ecpu_per_second {
      maximum = var.max_ecpu_per_second
    }
  }
}

output "endpoint_address" {
  value = aws_elasticache_serverless_cache.this.endpoint[0].address
}

output "endpoint_port" {
  value = aws_elasticache_serverless_cache.this.endpoint[0].port
}
