output "instance_id" {
  description = "EC2 instance ID (use with AWS SSM deployment)"
  value       = aws_instance.app.id
}

output "public_ip" {
  description = "Public IPv4 address of the EC2 instance"
  value       = aws_instance.app.public_ip
}

output "public_dns" {
  description = "Public DNS hostname of the EC2 instance"
  value       = aws_instance.app.public_dns
}

output "application_url" {
  description = "Public HTTP URL of the deployed application"
  value       = "http://${aws_instance.app.public_ip}"
}

output "ssm_session_command" {
  description = "AWS SSM command to open a shell without SSH"
  value       = "aws ssm start-session --target ${aws_instance.app.id} --region ${var.aws_region}"
}

output "ec2_iam_role_arn" {
  description = "IAM role attached to the EC2 instance"
  value       = aws_iam_role.ec2_ssm_role.arn
}

output "github_deploy_role_arn" {
  description = "GitHub OIDC deploy role ARN (if enable_github_oidc = true)"
  value       = var.enable_github_oidc ? aws_iam_role.github_deploy[0].arn : "not-created (enable_github_oidc=false)"
}
