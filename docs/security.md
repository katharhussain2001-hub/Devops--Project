# Security Architecture & Controls

This project applies defense-in-depth across application code, container images, CI/CD pipelines, networking, and AWS IAM.

## 1. Container & Application Security
- **Non-Root Container Execution**: `docker/Dockerfile` creates a dedicated unprivileged user `appuser` (UID `10001`) with `/usr/sbin/nologin`.
- **Multi-Stage Minimal Image**: Uses `python:3.12-slim` with build tools isolated in the builder stage.
- **No-New-Privileges**: Docker Compose services enable `security_opt: ["no-new-privileges:true"]`.
- **Structured Logging & Request Correlation**: All HTTP requests emit JSON logs with `X-Request-ID` propagation without leaking stack traces to API callers.
- **Environment-Driven Config**: Zero hardcoded secrets, tokens, or passwords in source code.

## 2. Reverse Proxy Hardening (`nginx/conf.d/default.conf`)
- `server_tokens off;` hides Nginx version headers.
- Enforces security response headers:
  - `X-Frame-Options: SAMEORIGIN`
  - `X-Content-Type-Options: nosniff`
  - `Referrer-Policy: strict-origin-when-cross-origin`
  - `Permissions-Policy: geolocation=(), microphone=(), camera=()`
  - `Content-Security-Policy`
- Explicit proxy timeouts (`5s` connect, `30s` send/read) mitigate slowloris/hung connection exhaustion.

## 3. Supply-Chain & Vulnerability Scanning
- **Trivy Image Scanning**: Every CI build runs `aquasecurity/trivy-action` against the built image and fails the pipeline if unfixed `HIGH` or `CRITICAL` vulnerabilities are detected.
- Local scan script: `./scripts/trivy_scan.sh`.

## 4. AWS IAM & Network Least Privilege
- **No SSH Port Exposed by Default**: `enable_ssh = false` keeps TCP port 22 closed in `aws_security_group.app_sg`.
- **AWS Systems Manager (SSM)**: Administrative access and CI/CD deployments run over encrypted outbound HTTPS (`443`) using `AmazonSSMManagedInstanceCore`.
- **IMDSv2 Enforced**: `http_tokens = "required"` and `http_put_response_hop_limit = 1` mitigate SSRF credential theft.
- **Encrypted Root Volume**: EBS `gp3` root volume uses `encrypted = true`.
- **GitHub Actions OIDC**: Short-lived federation tokens scoped strictly to `repo:<owner>/<repo>:ref:refs/heads/main`, eliminating long-lived `AWS_ACCESS_KEY_ID` / `AWS_SECRET_ACCESS_KEY` secrets.
- **Restricted Deploy Policy**: GitHub deploy role is limited to `ssm:SendCommand` on the specific EC2 instance ARN and `AWS-RunShellScript` document.
