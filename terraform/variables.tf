variable "aws_region" {
  description = "AWS region for deployment"
  type        = string
  default     = "ap-south-1"
}

variable "project_name" {
  description = "Project identifier used for resource naming and tags"
  type        = string
  default     = "devops-cicd-app"
}

variable "environment" {
  description = "Deployment environment label"
  type        = string
  default     = "production"
}

variable "instance_type" {
  description = "EC2 instance type (restricted to low-cost/Free-Tier-eligible micro types)"
  type        = string
  default     = "t3.micro"

  validation {
    condition     = contains(["t3.micro", "t2.micro", "t4g.micro"], var.instance_type)
    error_message = "Cost protection guardrail: only t3.micro, t2.micro, or t4g.micro are permitted."
  }
}

variable "root_volume_size" {
  description = "Root EBS gp3 volume size in GiB (minimum required, capped at 30 GiB)"
  type        = number
  default     = 12

  validation {
    condition     = var.root_volume_size >= 8 && var.root_volume_size <= 30
    error_message = "Cost protection guardrail: root_volume_size must be between 8 and 30 GiB."
  }
}

variable "allowed_http_cidr" {
  description = "CIDR allowed to access HTTP port 80 on the EC2 instance"
  type        = string
  default     = "0.0.0.0/0"
}

variable "enable_ssh" {
  description = "Whether to open SSH port 22 (disabled by default; AWS SSM is preferred)"
  type        = bool
  default     = false
}

variable "ssh_cidr" {
  description = "Your static IP /32 CIDR if enable_ssh is true (never use 0.0.0.0/0)"
  type        = string
  default     = ""
}

variable "enable_github_oidc" {
  description = "Optional: create GitHub OIDC provider and restricted deploy role for GitHub Actions"
  type        = bool
  default     = false
}

variable "github_repo" {
  description = "GitHub repository in owner/repo format for OIDC trust policy (required if enable_github_oidc = true)"
  type        = string
  default     = ""
}
