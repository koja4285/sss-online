resource "aws_cloudwatch_log_group" "ecs" {
  name              = "/ecs/${local.name_prefix}"
  retention_in_days = var.ecs_log_retention_days

  tags = {
    Name = "/ecs/${local.name_prefix}"
  }
}

# App secrets — stores non-DB sensitive config (secret_key, etc.)
# Populate values manually after creation or via CI/CD pipeline.
resource "aws_secretsmanager_secret" "app" {
  name        = "${local.name_prefix}/app"
  description = "Application secrets for ${local.name_prefix}"

  tags = {
    Name = "${local.name_prefix}/app"
  }
}

resource "aws_ecs_cluster" "this" {
  name = "${local.name_prefix}-cluster"

  setting {
    name  = "containerInsights"
    value = "enabled"
  }

  tags = {
    Name = "${local.name_prefix}-cluster"
  }
}

resource "aws_ecs_cluster_capacity_providers" "this" {
  cluster_name       = aws_ecs_cluster.this.name
  capacity_providers = ["FARGATE", "FARGATE_SPOT"]

  default_capacity_provider_strategy {
    base              = 1
    weight            = 100
    capacity_provider = "FARGATE"
  }
}

resource "aws_ecs_task_definition" "backend" {
  family                   = "${local.name_prefix}-backend"
  requires_compatibilities = ["FARGATE"]
  network_mode             = "awsvpc"
  cpu                      = var.ecs_cpu
  memory                   = var.ecs_memory
  execution_role_arn       = aws_iam_role.ecs_task_execution.arn
  task_role_arn            = aws_iam_role.ecs_task.arn

  container_definitions = jsonencode([
    {
      name      = "backend"
      image     = "${aws_ecr_repository.backend.repository_url}:${var.ecr_image_tag}"
      essential = true

      portMappings = [
        {
          containerPort = 8000
          protocol      = "tcp"
        }
      ]

      # Non-sensitive configuration passed as plain environment variables
      environment = [
        { name = "AWS_REGION", value = var.aws_region },
        { name = "AWS_DEFAULT_REGION", value = var.aws_region },
        { name = "S3_VIDEO_PREFIX", value = var.s3_video_prefix },
        { name = "S3_DOCUMENT_PREFIX", value = var.s3_document_prefix },
        { name = "S3_OUTPUT_PREFIX", value = var.s3_output_prefix },
        { name = "S3_THUMBNAIL_PREFIX", value = var.s3_thumbnail_prefix },
        { name = "CORS_ORIGINS", value = var.cors_origins },
        { name = "LOG_LEVEL", value = var.log_level },
        { name = "ALGORITHM", value = var.jwt_algorithm },
        { name = "ACCESS_TOKEN_EXPIRE_MINUTES", value = tostring(var.access_token_expire_minutes) },
        { name = "MAX_UPLOAD_FILE_SIZE_GB", value = tostring(var.max_upload_file_size_gb) },
        { name = "MULTIPART_MIN_PART_SIZE_MB", value = tostring(var.multipart_min_part_size_mb) },
        { name = "MULTIPART_MAX_PARTS", value = tostring(var.multipart_max_parts) },
        { name = "MAX_DOCUMENT_FILE_SIZE_MB", value = tostring(var.max_document_file_size_mb) },
        { name = "SUPPORTED_VIDEO_EXTENSIONS", value = var.supported_video_extensions },
        { name = "SUPPORTED_DOCUMENT_EXTENSIONS", value = var.supported_document_extensions },
        { name = "CLOUDFRONT_DOMAIN_NAME", value = var.cloudfront_domain_name },
        { name = "CLOUDFRONT_KEY_PAIR_ID", value = var.cloudfront_key_pair_id },
      ]

      # Sensitive configuration injected from Secrets Manager at startup
      secrets = [
        {
          name      = "DATABASE_URL"
          valueFrom = "${aws_secretsmanager_secret.db[0].arn}:database_url::"
        },
        {
          name      = "DB_HOST"
          valueFrom = "${aws_secretsmanager_secret.db[0].arn}:host::"
        },
        {
          name      = "DB_PORT"
          valueFrom = "${aws_secretsmanager_secret.db[0].arn}:port::"
        },
        {
          name      = "SECRET_KEY"
          valueFrom = "${aws_secretsmanager_secret.app.arn}:secret_key::"
        },
        {
          name      = "DEFAULT_PASSWORD"
          valueFrom = "${aws_secretsmanager_secret.app.arn}:default_password::"
        },
        {
          name      = "AWS_S3_BUCKET_NAME"
          valueFrom = "${aws_secretsmanager_secret.app.arn}:aws_s3_bucket_name::"
        },
        {
          name      = "S3_OUTPUT_BUCKET"
          valueFrom = "${aws_secretsmanager_secret.app.arn}:s3_output_bucket::"
        },
        {
          name      = "MEDIACONVERT_ROLE_ARN"
          valueFrom = "${aws_secretsmanager_secret.app.arn}:mediaconvert_role_arn::"
        },
        {
          name      = "MEDIACONVERT_QUEUE_ARN"
          valueFrom = "${aws_secretsmanager_secret.app.arn}:mediaconvert_queue_arn::"
        },
        {
          name      = "CLOUDFRONT_PRIVATE_KEY"
          valueFrom = "${aws_secretsmanager_secret.app.arn}:cloudfront_private_key::"
        },
      ]

      logConfiguration = {
        logDriver = "awslogs"
        options = {
          "awslogs-group"         = aws_cloudwatch_log_group.ecs.name
          "awslogs-region"        = var.aws_region
          "awslogs-stream-prefix" = "backend"
        }
      }

      healthCheck = {
        command     = ["CMD-SHELL", "curl -f http://localhost:8000/health || exit 1"]
        interval    = 30
        timeout     = 5
        retries     = 3
        startPeriod = 60
      }
    }
  ])

  tags = {
    Name = "${local.name_prefix}-backend"
  }
}

resource "aws_ecs_service" "backend" {
  name                              = "${local.name_prefix}-backend"
  cluster                           = aws_ecs_cluster.this.id
  task_definition                   = aws_ecs_task_definition.backend.arn
  desired_count                     = var.ecs_desired_count
  launch_type                       = "FARGATE"
  health_check_grace_period_seconds = 120
  enable_execute_command            = true

  network_configuration {
    subnets          = var.private_subnet_ids
    security_groups  = [aws_security_group.ecs_tasks.id]
    assign_public_ip = false
  }

  load_balancer {
    target_group_arn = aws_lb_target_group.backend.arn
    container_name   = "backend"
    container_port   = 8000
  }

  deployment_minimum_healthy_percent = 100
  deployment_maximum_percent         = 200

  deployment_circuit_breaker {
    enable   = true
    rollback = true
  }

  depends_on = [
    aws_lb_listener.https,
    aws_iam_role_policy_attachment.ecs_task_execution_managed,
  ]

  tags = {
    Name = "${local.name_prefix}-backend"
  }
}
