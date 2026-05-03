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
