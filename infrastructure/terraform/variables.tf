variable "aws_region" {
  description = "AWS region"
  type        = string
  default     = "ap-northeast-3"
}

variable "project_name" {
  description = "Project name used for resource naming"
  type        = string
  default     = "fastapi-tutorial"
}

variable "environment" {
  description = "Environment name (dev, stg, prod)"
  type        = string
  default     = "dev"
}

variable "vpc_id" {
  description = "VPC ID where RDS will be created"
  type        = string
}

variable "private_subnet_ids" {
  description = "Private subnet IDs for DB subnet group"
  type        = list(string)
}

variable "db_name" {
  description = "Initial database name"
  type        = string
  default     = "sss"
}

variable "db_username" {
  description = "RDS master username"
  type        = string
  default     = "admin"
}

variable "db_password" {
  description = "RDS master password"
  type        = string
  sensitive   = true
}

variable "db_instance_class" {
  description = "RDS instance class"
  type        = string
  default     = "db.t3.micro"
}

variable "db_allocated_storage" {
  description = "Initial allocated storage in GB"
  type        = number
  default     = 20
}

variable "db_max_allocated_storage" {
  description = "Autoscaling max allocated storage in GB"
  type        = number
  default     = 100
}

variable "db_backup_retention_period" {
  description = "Backup retention days"
  type        = number
  default     = 7
}

variable "db_multi_az" {
  description = "Enable Multi-AZ deployment"
  type        = bool
  default     = false
}

variable "deletion_protection" {
  description = "Enable deletion protection"
  type        = bool
  default     = true
}

variable "skip_final_snapshot" {
  description = "Skip final snapshot on deletion"
  type        = bool
  default     = false
}

variable "publicly_accessible" {
  description = "Whether DB instance is publicly accessible"
  type        = bool
  default     = false
}

variable "apply_immediately" {
  description = "Apply RDS modifications immediately"
  type        = bool
  default     = false
}

variable "allowed_cidr_blocks" {
  description = "CIDR blocks allowed to connect to RDS on 3306"
  type        = list(string)
  default     = []
}

variable "app_security_group_ids" {
  description = "Application security group IDs allowed to access RDS on 3306"
  type        = list(string)
  default     = []
}

variable "create_db_secret" {
  description = "Create a Secrets Manager secret with DB connection info"
  type        = bool
  default     = true
}
