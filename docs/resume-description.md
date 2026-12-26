# Resume-Ready Project Description & Interview Guide

## Resume Project Entry

**End-to-End CI/CD Automation & Cost-Protected AWS Cloud Deployment**  
*Tech Stack: Python (Flask), Docker, Docker Compose, Nginx, GitHub Actions, Trivy, Terraform, AWS (EC2, IAM, VPC, SSM), Prometheus, Grafana, Bash*

- Engineered a containerized Python Flask microservice with structured JSON logging, `/health` and `/api/info` diagnostics, Prometheus `/metrics` instrumentation, and automated Pytest unit/integration test suites.
- Built multi-stage, non-root Docker images (`python:3.12-slim`) fronted by a hardened Nginx reverse proxy with security headers, request timeouts, and container health checks.
- Implemented an automated GitHub Actions CI/CD pipeline executing Pytest, Trivy container vulnerability scanning (`HIGH`/`CRITICAL` gating), GHCR image publishing, and keyless AWS OIDC + Systems Manager (SSM) deployments without exposing SSH.
- Provisioned minimal, cost-guarded AWS infrastructure in `ap-south-1` using Terraform (single `t3.micro`, default VPC, least-privilege IAM/SSM, IMDSv2, encrypted `gp3` EBS) and built a local Prometheus + Grafana observability stack with alerting rules.

---

## Key Interview Talking Points

1. **Why did you use AWS SSM + GitHub OIDC instead of SSH + static IAM keys?**
   - Eliminates long-lived `AWS_ACCESS_KEY_ID` secrets in GitHub and avoids opening port `22` to the internet; deployments authenticate with short-lived OIDC JWT tokens scoped to `refs/heads/main`.
2. **How did you protect AWS Free Tier credits while demonstrating full observability?**
   - Separated production runtime (lightweight `app` + `nginx` containers on one `t3.micro` with 1 GiB swap) from monitoring (Prometheus + Grafana running locally via Docker Compose), avoiding NAT Gateways, ALBs, EKS, RDS, and extra EC2 instances.
3. **How do you ensure container security?**
   - Non-root UID `10001`, multi-stage build reducing attack surface, `no-new-privileges:true`, Nginx security headers, and automated Trivy scanning in CI prior to GHCR push.
