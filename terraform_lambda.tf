# =============================================================================
# TERRAFORM - DEPLOY DA LAMBDA FIPE LOADER
# =============================================================================
# Este arquivo Terraform cria:
# - Função Lambda para processamento de dados FIPE
# - IAM Role com permissões necessárias
# - Security Group para acesso ao RDS
# - CloudWatch Log Group
# =============================================================================

# Variáveis
variable "aws_region" {
  description = "Região AWS"
  default     = "us-east-1"
}

variable "lambda_name" {
  description = "Nome da função Lambda"
  default     = "fipe-loader"
}

variable "db_host" {
  description = "Host do banco de dados PostgreSQL"
  type        = string
}

variable "db_port" {
  description = "Porta do banco de dados"
  default     = 5432
}

variable "db_name" {
  description = "Nome do banco de dados"
  default     = "fenix"
}

variable "db_user" {
  description = "Usuário do banco de dados"
  type        = string
}

variable "db_password" {
  description = "Senha do banco de dados"
  type        = string
  sensitive   = true
}

variable "resend_api_key" {
  description = "API Key do Resend"
  type        = string
  sensitive   = true
}

variable "email_from" {
  description = "E-mail remetente"
  type        = string
}

variable "email_to" {
  description = "E-mail destinatário"
  type        = string
}

variable "vpc_id" {
  description = "ID da VPC"
  type        = string
}

variable "subnet_ids" {
  description = "IDs das subnets"
  type        = list(string)
}

variable "rds_security_group_id" {
  description = "ID do Security Group do RDS"
  type        = string
}

# Provider
provider "aws" {
  region = var.aws_region
}

# IAM Role para a Lambda
resource "aws_iam_role" "lambda_role" {
  name = "${var.lambda_name}-role"

  assume_role_policy = jsonencode({
    Version = "2012-10-17"
    Statement = [
      {
        Action = "sts:AssumeRole"
        Effect = "Allow"
        Principal = {
          Service = "lambda.amazonaws.com"
        }
      }
    ]
  })
}

# Política IAM para a Lambda
resource "aws_iam_role_policy" "lambda_policy" {
  name = "${var.lambda_name}-policy"
  role = aws_iam_role.lambda_role.id

  policy = jsonencode({
    Version = "2012-10-17"
    Statement = [
      {
        Effect = "Allow"
        Action = [
          "logs:CreateLogGroup",
          "logs:CreateLogStream",
          "logs:PutLogEvents"
        ]
        Resource = "arn:aws:logs:*:*:*"
      },
      {
        Effect = "Allow"
        Action = [
          "ec2:CreateNetworkInterface",
          "ec2:DescribeNetworkInterfaces",
          "ec2:DeleteNetworkInterface"
        ]
        Resource = "*"
      },
      {
        Effect = "Allow"
        Action = [
          "s3:GetObject",
          "s3:PutObject"
        ]
        Resource = "arn:aws:s3:::fipe-data-bucket/*"
      }
    ]
  })
}

# Security Group para a Lambda
resource "aws_security_group" "lambda_sg" {
  name        = "${var.lambda_name}-sg"
  description = "Security Group para Lambda FIPE Loader"
  vpc_id      = var.vpc_id

  egress {
    from_port   = 0
    to_port     = 0
    protocol    = "-1"
    cidr_blocks = ["0.0.0.0/0"]
  }

  tags = {
    Name = "${var.lambda_name}-sg"
  }
}

# Regra de ingresso do RDS para a Lambda
resource "aws_security_group_rule" "rds_ingress_from_lambda" {
  type                     = "ingress"
  from_port                = var.db_port
  to_port                  = var.db_port
  protocol                 = "tcp"
  source_security_group_id = aws_security_group.lambda_sg.id
  security_group_id        = var.rds_security_group_id
}

# CloudWatch Log Group
resource "aws_cloudwatch_log_group" "lambda_logs" {
  name              = "/aws/lambda/${var.lambda_name}"
  retention_in_days = 30

  tags = {
    Name = var.lambda_name
  }
}

# Função Lambda
resource "aws_lambda_function" "fipe_loader" {
  function_name = var.lambda_name
  role          = aws_iam_role.lambda_role.arn
  handler       = "fipe_loader.lambda_handler"
  runtime       = "python3.11"
  timeout       = 900  # 15 minutos
  memory_size   = 1024 # 1 GB

  filename         = "fipe_loader_lambda.zip"
  source_code_hash = filebase64sha256("fipe_loader_lambda.zip")

  vpc_config {
    subnet_ids         = var.subnet_ids
    security_group_ids = [aws_security_group.lambda_sg.id]
  }

  environment {
    variables = {
      DB_HOST         = var.db_host
      DB_PORT         = var.db_port
      DB_NAME         = var.db_name
      DB_USER         = var.db_user
      DB_PASSWORD     = var.db_password
      RESEND_API_KEY  = var.resend_api_key
      EMAIL_FROM      = var.email_from
      EMAIL_TO        = var.email_to
      BATCH_SIZE      = "1000"
    }
  }

  depends_on = [
    aws_cloudwatch_log_group.lambda_logs,
    aws_iam_role_policy.lambda_policy
  ]

  tags = {
    Name        = var.lambda_name
    Environment = "production"
    Project     = "FIPE"
  }
}

# Output
output "lambda_arn" {
  description = "ARN da função Lambda"
  value       = aws_lambda_function.fipe_loader.arn
}

output "lambda_function_name" {
  description = "Nome da função Lambda"
  value       = aws_lambda_function.fipe_loader.function_name
}
