resource "aws_acm_certificate" "api" {
  domain_name               = var.api_domain_name
  subject_alternative_names = ["*.${var.api_domain_name}"]
  validation_method         = "DNS"

  lifecycle {
    create_before_destroy = true
  }

  tags = {
    Name = "${local.name_prefix}-api-cert"
  }
}

# CloudFront requires ACM cert in us-east-1 (AWS platform requirement).
resource "aws_acm_certificate" "frontend" {
  provider          = aws.us_east_1
  domain_name       = var.frontend_domain_name
  validation_method = "DNS"

  lifecycle {
    create_before_destroy = true
  }

  tags = {
    Name = "${local.name_prefix}-frontend-cert"
  }
}
