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

# ────────────────────────────────────────────
# Networking — ECS / ALB
# ────────────────────────────────────────────

variable "public_subnet_ids" {
  description = "Public subnet IDs for the Application Load Balancer"
  type        = list(string)
}



# ────────────────────────────────────────────
# ACM / Domain
# ────────────────────────────────────────────

variable "api_domain_name" {
  description = "Domain name for the API ACM certificate (e.g. api.test.example.com)"
  type        = string
}

variable "frontend_domain_name" {
  description = "Domain name for the frontend CloudFront distribution (e.g. test.example.com)"
  type        = string
}

variable "route53_zone_id" {
  description = "Route53 hosted zone ID for DNS record management (copy from AWS console → Route53 → Hosted zones)"
  type        = string
}

variable "frontend_s3_bucket_name" {
  description = "Globally unique S3 bucket name for frontend static assets"
  type        = string
}

# ────────────────────────────────────────────
# CloudFront
# ────────────────────────────────────────────

variable "cloudfront_domain_name" {
  description = "CloudFront distribution domain name (e.g. d1234abcd.cloudfront.net)"
  type        = string
}

variable "cloudfront_key_pair_id" {
  description = "CloudFront Key Pair ID used to sign URLs"
  type        = string
}

# ────────────────────────────────────────────
# ECR
# ────────────────────────────────────────────

variable "ecr_image_retention_count" {
  description = "Number of tagged images to retain in ECR"
  type        = number
  default     = 10
}

variable "ecr_image_tag" {
  description = "Docker image tag to deploy"
  type        = string
  default     = "latest"
}

# ────────────────────────────────────────────
# ECS Fargate
# ────────────────────────────────────────────

variable "ecs_desired_count" {
  description = "Desired number of running ECS tasks"
  type        = number
  default     = 1
}

variable "ecs_cpu" {
  description = "ECS task CPU units (256, 512, 1024, 2048, 4096)"
  type        = number
  default     = 512
}

variable "ecs_memory" {
  description = "ECS task memory in MB"
  type        = number
  default     = 1024
}

variable "ecs_log_retention_days" {
  description = "CloudWatch log retention in days for ECS container logs"
  type        = number
  default     = 30
}

# ────────────────────────────────────────────
# App environment — non-sensitive config
# ────────────────────────────────────────────

variable "s3_video_prefix" {
  description = "S3 prefix for uploaded videos"
  type        = string
  default     = "videos"
}

variable "s3_document_prefix" {
  description = "S3 prefix for uploaded documents"
  type        = string
  default     = "documents"
}

variable "s3_output_prefix" {
  description = "S3 prefix for MediaConvert output"
  type        = string
  default     = "processed"
}

variable "s3_thumbnail_prefix" {
  description = "S3 prefix for thumbnails"
  type        = string
  default     = "thumbnails"
}

variable "cors_origins" {
  description = "Comma-separated CORS allowed origins"
  type        = string
}

variable "log_level" {
  description = "Application log level (DEBUG, INFO, WARNING, ERROR)"
  type        = string
  default     = "INFO"
}

variable "jwt_algorithm" {
  description = "JWT signing algorithm"
  type        = string
  default     = "HS256"
}

variable "access_token_expire_minutes" {
  description = "JWT access token expiry in minutes"
  type        = number
  default     = 60
}

variable "max_upload_file_size_gb" {
  description = "Maximum multipart upload file size in GB"
  type        = number
}

variable "multipart_min_part_size_mb" {
  description = "Minimum part size for multipart uploads in MB (S3 minimum is 5)"
  type        = number
  default     = 5
}

variable "multipart_max_parts" {
  description = "Maximum number of parts for multipart uploads (S3 limit is 10000)"
  type        = number
  default     = 10000
}

variable "max_document_file_size_mb" {
  description = "Maximum document upload file size in MB"
  type        = number
}

variable "supported_video_extensions" {
  description = "Comma-separated list of supported video extensions (e.g. mp4,mov,avi)"
  type        = string
}

variable "supported_document_extensions" {
  description = "Comma-separated list of supported document extensions (e.g. pdf,docx,pptx)"
  type        = string
}

variable "s3_bucket_name" {
  description = "Primary S3 bucket name (for IAM policy)"
  type        = string
}

variable "s3_output_bucket_name" {
  description = "S3 output bucket name for MediaConvert (can be same as primary bucket)"
  type        = string
}

variable "mediaconvert_role_arn" {
  description = "IAM role ARN used by MediaConvert to access S3"
  type        = string
}
