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

variable "database_name" {
  type    = string
  default = "cj_django"
}

variable "master_username" {
  type    = string
  default = "cj_django"
}

variable "engine_version" {
  type        = string
  description = "Aurora PostgreSQL version. Scale-to-zero needs 15.7+/16.3+."
  default     = "16.6"
}

variable "min_capacity" {
  type        = number
  description = "Aurora Serverless v2 minimum ACU. 0 enables scale-to-zero (auto-pause when idle)."
  default     = 0
}

variable "max_capacity" {
  type    = number
  default = 4
}

variable "seconds_until_auto_pause" {
  type        = number
  description = "Idle seconds before pausing to 0 ACU (only used when min_capacity = 0)."
  default     = 300
}

variable "deletion_protection" {
  type    = bool
  default = true
}

variable "backup_retention_period" {
  type    = number
  default = 7
}

variable "kms_key_arn" {
  type        = string
  description = "CMK ARN for cluster storage encryption."
}

resource "aws_db_subnet_group" "this" {
  name       = "${var.name_prefix}-db"
  subnet_ids = var.private_subnet_ids
}

# Aurora Serverless v2 (PostgreSQL): scales ACUs with load. With min_capacity = 0
# the cluster auto-pauses when idle (true scale-to-zero; resume adds ~15s to the
# first request). Credentials are AWS-managed in Secrets Manager (no plaintext
# password in state).
resource "aws_rds_cluster" "this" {
  cluster_identifier          = "${var.name_prefix}-aurora"
  engine                      = "aurora-postgresql"
  engine_mode                 = "provisioned"
  engine_version              = var.engine_version
  database_name               = var.database_name
  master_username             = var.master_username
  manage_master_user_password = true
  db_subnet_group_name        = aws_db_subnet_group.this.name
  vpc_security_group_ids      = [var.security_group_id]
  storage_encrypted           = true
  kms_key_id                  = var.kms_key_arn
  backup_retention_period     = var.backup_retention_period
  deletion_protection         = var.deletion_protection
  skip_final_snapshot         = true

  serverlessv2_scaling_configuration {
    min_capacity             = var.min_capacity
    max_capacity             = var.max_capacity
    seconds_until_auto_pause = var.min_capacity == 0 ? var.seconds_until_auto_pause : null
  }
}

resource "aws_rds_cluster_instance" "this" {
  identifier                      = "${var.name_prefix}-aurora-1"
  cluster_identifier              = aws_rds_cluster.this.id
  instance_class                  = "db.serverless"
  engine                          = aws_rds_cluster.this.engine
  engine_version                  = aws_rds_cluster.this.engine_version
  publicly_accessible             = false
  performance_insights_enabled    = true
  performance_insights_kms_key_id = var.kms_key_arn
}

output "cluster_endpoint" {
  value = aws_rds_cluster.this.endpoint
}

output "database_name" {
  value = var.database_name
}

output "master_user_secret_arn" {
  value = aws_rds_cluster.this.master_user_secret[0].secret_arn
}
