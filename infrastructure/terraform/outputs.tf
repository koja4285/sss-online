output "rds_instance_identifier" {
  description = "RDS instance identifier"
  value       = aws_db_instance.this.identifier
}

output "rds_endpoint" {
  description = "RDS endpoint"
  value       = aws_db_instance.this.address
}

output "rds_port" {
  description = "RDS port"
  value       = aws_db_instance.this.port
}

output "rds_db_name" {
  description = "Initial DB name"
  value       = aws_db_instance.this.db_name
}

output "rds_security_group_id" {
  description = "RDS security group ID"
  value       = aws_security_group.rds.id
}

output "db_secret_arn" {
  description = "Secrets Manager ARN for DB secret"
  value       = var.create_db_secret ? aws_secretsmanager_secret.db[0].arn : null
}

# ────────────────────────────────────────────
# ECR
# ────────────────────────────────────────────

output "ecr_repository_url" {
  description = "ECR repository URL — use this as the base image URL when pushing"
  value       = aws_ecr_repository.backend.repository_url
}

# ────────────────────────────────────────────
# ALB
# ────────────────────────────────────────────

output "alb_dns_name" {
  description = "ALB DNS name — point your api_domain_name CNAME here"
  value       = aws_lb.this.dns_name
}

output "alb_zone_id" {
  description = "ALB hosted zone ID (for Route 53 alias records)"
  value       = aws_lb.this.zone_id
}

# ────────────────────────────────────────────
# ACM
# ────────────────────────────────────────────

output "acm_certificate_arn" {
  description = "ACM certificate ARN"
  value       = aws_acm_certificate.api.arn
}

output "acm_certificate_validation_records" {
  description = "DNS CNAME records to add for ACM certificate validation"
  value = {
    for dvo in aws_acm_certificate.api.domain_validation_options :
    dvo.domain_name => {
      name  = dvo.resource_record_name
      type  = dvo.resource_record_type
      value = dvo.resource_record_value
    }
  }
}

# ────────────────────────────────────────────
# ECS
# ────────────────────────────────────────────

output "ecs_cluster_name" {
  description = "ECS cluster name"
  value       = aws_ecs_cluster.this.name
}

output "ecs_service_name" {
  description = "ECS service name"
  value       = aws_ecs_service.backend.name
}

output "ecs_task_sg_id" {
  description = "ECS task security group ID — add this to app_security_group_ids in tfvars to allow DB access"
  value       = aws_security_group.ecs_tasks.id
}

output "app_secret_arn" {
  description = "Secrets Manager ARN for app secrets — populate this with secret_key, default_password, s3 bucket names, etc."
  value       = aws_secretsmanager_secret.app.arn
}

# ────────────────────────────────────────────
# CloudFront / Frontend
# ────────────────────────────────────────────

output "cloudfront_distribution_domain" {
  description = "CloudFront distribution domain — for manual DNS verification"
  value       = aws_cloudfront_distribution.frontend.domain_name
}

output "cloudfront_distribution_id" {
  description = "CloudFront distribution ID — use with 'aws cloudfront create-invalidation' in CI/CD"
  value       = aws_cloudfront_distribution.frontend.id
}

output "frontend_s3_bucket_name" {
  description = "S3 bucket name for frontend static assets — use with 'aws s3 sync'"
  value       = aws_s3_bucket.frontend.bucket
}
