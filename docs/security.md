# Security Architecture & Controls

This document details the security controls implemented across the application, container image, reverse proxy, CI/CD pipeline, and planned AWS infrastructure — plus remaining items to review before production deployment.

---

## 1. Trivy Security Scanning

- **Where:** `.github/workflows/ci-cd.yml` (`build-and-scan` job) and local helper `scripts/trivy_scan.sh`.
- **Action & Version:** `aquasecurity/trivy-action@v0.36.0` running Trivy `v0.77.0`.
- **Policy:**
  - `exit-code: "1"` — fails the pipeline when matching vulnerabilities are found.
  - `ignore-unfixed: true` — blocks **fixable** vulnerabilities; ignores ones without an upstream fix.
  - `vuln-type: os,library`
  - `severity: CRITICAL,HIGH`
- **No suppressions:** No `.trivyignore` file is used.
- **How `CVE-2025-47273` (`setuptools 70.3.0`) was permanently resolved:** Trivy `v0.70.0` reported a phantom `setuptools 70.3.0` finding from `pip`'s bundled vendor SBOM (`pip/_vendor/bom.cdx.json`) inside `python:3.12-slim`. Commit `943297e` removed `pip`, `setuptools`, `wheel`, and `ensurepip` from the final runtime image and upgraded Trivy to `v0.77.0`. GitHub Actions Run #10 passed cleanly.
- **Minor typo noted:** `scripts/trivy_scan.sh` line 15 prints `"no unfixed ${SEVERITY} vulnerabilities"` even though `--ignore-unfixed` checks for **fixable** vulnerabilities.

---

## 2. Container Security (`docker/Dockerfile` & Compose)

- **Multi-stage build:** Build environment isolated in `builder` stage; only `/opt/venv` and `app/` copied into `runtime`.
- **Minimal runtime attack surface:** Runs `apt-get upgrade -y --no-install-recommends`, clears apt lists, and removes `pip`, `setuptools`, `wheel`, and `ensurepip` from the final image.
- **Non-root execution:** Runs Gunicorn as `appuser` (UID `10001`, group `appgroup` GID `10001`, shell `/usr/sbin/nologin`).
- **Privilege escalation blocked:** Both `docker-compose.yml` and `docker/docker-compose.ec2.yml` set `security_opt: ["no-new-privileges:true"]`.
- **Graceful shutdown & health checks:** `STOPSIGNAL SIGTERM` and built-in `HEALTHCHECK` polling `http://127.0.0.1:5000/health`.
- **Structured logging:** JSON logs with `X-Request-ID` propagation; JSON error handlers avoid exposing stack traces to callers.

---

## 3. Reverse Proxy Hardening (`nginx/`)

- `server_tokens off;` hides the Nginx version string.
- Security response headers configured in `nginx/conf.d/default.conf`:
  - `X-Frame-Options: SAMEORIGIN`
  - `X-Content-Type-Options: nosniff`
  - `Referrer-Policy: strict-origin-when-cross-origin`
  - `Permissions-Policy: geolocation=(), microphone=(), camera=()`
  - `Content-Security-Policy: default-src 'self'; style-src 'self'; script-src 'self'; img-src 'self' data:;`
- Explicit timeouts: `proxy_connect_timeout 5s`, `proxy_send_timeout 30s`, `proxy_read_timeout 30s`, `send_timeout 30s`.

---

## 4. Secret Management & GitHub Permissions

- **Zero hardcoded credentials:** No AWS keys, tokens, or passwords in source code.
- **`.gitignore` protections:** Excludes `.env`, `*.pem`, `*.key`, `terraform.tfvars`, and `*.tfstate*`.
- **Least-privilege GitHub Actions permissions:**
  - Workflow default: `contents: read`.
  - `publish` job: adds `packages: write` only for pushing to GHCR via `GITHUB_TOKEN`.
  - `deploy` job: uses `id-token: write` for short-lived AWS OIDC federation instead of static `AWS_ACCESS_KEY_ID` / `AWS_SECRET_ACCESS_KEY`.
- **EC2 GHCR credentials:** `scripts/deploy.sh` reads optional private-registry credentials from a local file on EC2 (`/opt/devops-app/.ghcr_creds`) rather than passing tokens on SSM command lines.

---

## 5. Planned AWS IAM & Network Controls (`terraform/`)

- **SSH disabled by default:** `enable_ssh = false` keeps TCP port `22` closed. If enabled, requires a specific `/32` `ssh_cidr`.
- **AWS Systems Manager (SSM):** Management and deployment run over outbound HTTPS (`443`) using `AmazonSSMManagedInstanceCore`.
- **IMDSv2 enforced:** `http_tokens = "required"`, `http_put_response_hop_limit = 1`.
- **Encrypted storage:** Root EBS `gp3` volume sets `encrypted = true`.
- **GitHub OIDC trust policy (`terraform/security.tf`):** Scoped to `environment:production` (supporting both classic and post-July-2026 immutable-ID `sub` formats) and restricted to `ssm:SendCommand` (specific EC2 ARN + `AWS-RunShellScript`) and `ssm:GetCommandInvocation`.

---

## 6. Remaining Security Considerations

- **HTTPS/TLS not yet configured:** Nginx currently listens on HTTP port `80` only. Before public production use with a custom domain, add TLS termination (e.g., Let's Encrypt / Certbot or Caddy).
- **Default Grafana credentials:** `docker-compose.yml` defaults to `admin` / `admin` for local use — override via `.env` on any shared network.
- **Uncommitted local changes:** Changes in `app/templates/index.html`, `app/static/app.js`, `nginx/conf.d/default.conf`, `requirements*.txt`, `terraform/`, and `scripts/` are present locally but not yet committed or scanned in GitHub Actions Run #10.
- **HTTP port 80 CIDR:** `allowed_http_cidr` defaults to `0.0.0.0/0` (public web app). Restrict it if testing privately.
- **Local `terraform.tfstate`:** Contains infrastructure metadata; never commit it to Git or share publicly.
- **`ssm:GetCommandInvocation` resource:** Scoped to `*` in `terraform/security.tf` (standard AWS limitation for that action).
