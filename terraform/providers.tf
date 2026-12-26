terraform {
  required_version = ">= 1.6.0"

  # Local state is intentionally used to avoid S3/DynamoDB remote state charges.
  backend "local" {
    path = "terraform.tfstate"
  }

  required_providers {
    aws = {
      source  = "hashicorp/aws"
      version = "~> 5.0"
    }
  }
}

provider "aws" {
  region = var.aws_region

  default_tags {
    tags = {
      Project     = var.project_name
      Environment = var.environment
      ManagedBy   = "Terraform"
      CostControl = "FreeTierProtected"
    }
  }
}
