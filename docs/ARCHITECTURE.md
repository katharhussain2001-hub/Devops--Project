# Architecture Guide

This document describes how the application, CI/CD pipeline, container workflow, GHCR registry, local monitoring stack, and planned AWS deployment fit together.

---

## 1. Complete System Architecture

```mermaid
flowchart TB
    subgraph DevBox["Developer Workstation"]
        Dev["Developer (Git)"]
        subgraph LocalStack["Local Docker Compose (docker-compose.yml)"]
            LN["Nginx :8080"]
            LA["Flask + Gunicorn :5000"]
            LP["Prometheus :9090"]
            LG["Grafana :3000"]
            LN --> LA
            LP -->|"Scrape /metrics (15s)"| LA
            LG -->|"PromQL"| LP
        end
    end

    Dev -->|"git push main"| GH["GitHub Repo\nkatharhussain2001-hub/Devops--Project"]

    subgraph GHA["GitHub Actions (.github/workflows/ci-cd.yml)"]
        J1["Job 1: test\ncompileall, pytest, bash -n,\ncompose config, YAML/JSON"]
        J2["Job 2: build-and-scan\nDocker Buildx + Trivy v0.77.0\n(exit-code: 1)"]
        J3["Job 3: publish\nPush :<sha> & :latest"]
        J4["Job 4: deploy (SKIPPED)\nRequires ENABLE_AWS_DEPLOY=true\n+ production approval"]
        J1 --> J2 -->|"push to main"| J3 -->|"gated"| J4
    end

    GH --> J1
    J3 --> GHCR["GitHub Container Registry\nghcr.io/katharhussain2001-hub/devops--project"]

    subgraph AWS["AWS Cloud — ap-south-1 (Planned / Not Yet Applied)"]
        TF["Terraform (local backend)"] -.->|"Provisions"| EC2
        SSM["AWS Systems Manager\n(RunShellScript via OIDC)"]
        subgraph EC2["EC2 Instance (t3.micro, 12 GiB gp3, IMDSv2)"]
            EN["Nginx :80"]
            EA["Flask + Gunicorn :5000\n(non-root UID 10001)"]
            EN --> EA
        end
        J4 -.->|"OIDC AssumeRole"| SSM
        SSM -.->|"deploy.sh"| EC2
        GHCR -.->|"docker compose pull"| EC2
    end

    User["End User Browser"] -.->|"HTTP :80"| EN
```

---

## 2. Application Architecture (`app/`)

- **App Factory (`app/__init__.py`):** Initializes `Config`, configures structured JSON logging to stdout, registers Prometheus middleware (`before_request` / `after_request`), propagates `X-Request-ID`, and registers error handlers returning structured JSON.
- **Configuration (`app/config.py`):** Reads `APP_NAME`, `APP_ENV`, `APP_VERSION`, `GIT_SHA`, `LOG_LEVEL`, `APP_HOST`, `APP_PORT`, and `FLASK_TESTING` from environment variables.
- **Endpoints (`app/routes.py`):**
  - `GET /` — Renders `app/templates/index.html` with `app/static/style.css` and `app/static/app.js`.
  - `GET /health` — Returns JSON liveness status (`status`, `service`, `environment`, `version`, `uptime_seconds`, `timestamp`).
  - `GET /api/info` — Returns metadata (`app_name`, `environment`, `version`, `git_sha`, `hostname`, `python_version`, `uptime_seconds`, `timestamp`, `endpoints`).
  - `GET /metrics` — Returns Prometheus exposition format (`text/plain`).
- **Metrics (`app/metrics.py`):** Defines:
  - `http_requests_total` (Counter)
  - `http_request_duration_seconds` (Histogram)
  - `http_requests_in_progress` (Gauge)
  - `app_up` (Gauge)
  - `app_build_info` (Gauge)
- **WSGI Entrypoint (`app/wsgi.py`):** Exposes `app` for Gunicorn (`--workers 1 --threads 4 --worker-class gthread` keeps in-process Prometheus metrics consistent across scrapes).

---

## 3. Docker Image & Compose Workflow

### Multi-Stage Build (`docker/Dockerfile`)
1. **`builder` stage (`python:3.12-slim`):**
   - Creates virtual environment `/opt/venv`.
   - Installs `requirements.txt` after upgrading `pip`.
   - Uninstalls `pip`, `setuptools`, and `wheel` from `/opt/venv` so build-time packaging metadata (including `pip`'s bundled vendor SBOM) does not enter the final runtime image.
2. **`runtime` stage (`python:3.12-slim`):**
   - Runs `apt-get update && apt-get upgrade -y --no-install-recommends` and removes apt lists.
   - Removes `/usr/local/lib/python3.12/ensurepip`, system `pip*`, system `setuptools*`, and `/usr/local/bin/pip*`.
   - Creates non-root user `appuser` (UID `10001`, group `appgroup` GID `10001`).
   - Copies `/opt/venv` from `builder` and `app/` owned by `appuser:appgroup`.
   - Configures `STOPSIGNAL SIGTERM`, `EXPOSE 5000`, and a Python-based `HEALTHCHECK` against `http://127.0.0.1:5000/health`.
   - Starts Gunicorn as `appuser`.

### Two Compose Files
- **`docker-compose.yml` (Local Full Stack):** Runs `app`, `nginx` (`8080:80`), `prometheus` (`9090:9090`), and `grafana` (`3000:3000`) on a shared bridge network `app_net` with named volumes (`prometheus_data`, `grafana_data`).
- **`docker/docker-compose.ec2.yml` (Lightweight EC2 Stack):** Runs **only** `app` and `nginx` (`80:80`) using a pre-built `${APP_IMAGE}` with JSON log rotation (`max-size: 10m`, `max-file: 3`). Prometheus and Grafana are intentionally excluded from EC2 to fit comfortably in 1 GiB RAM (`t3.micro`).

---

## 4. GHCR Publishing Flow

- Lowercase image name is computed dynamically in GitHub Actions:
  `ghcr.io/$(echo '${{ github.repository }}' | tr '[:upper:]' '[:lower:]')`
- On `push` to `main` (and only after `test` and `build-and-scan` succeed), `publish` authenticates to `ghcr.io` with `GITHUB_TOKEN` (`packages: write`) and pushes two tags:
  - `ghcr.io/katharhussain2001-hub/devops--project:<github.sha>`
  - `ghcr.io/katharhussain2001-hub/devops--project:latest`

---

## 5. Planned AWS Deployment Architecture (`terraform/`)

> **Status:** Written and ready for review, **not yet applied** to AWS.

- **Region:** `ap-south-1` (Mumbai)
- **Networking:** Reuses existing default VPC and default subnet (`data.aws_vpc.default`, `data.aws_subnets.default`) — no extra VPC or NAT Gateway cost.
- **Compute:** Single EC2 instance (`ubuntu-noble-24.04` LTS) restricted by Terraform validation to `t3.micro`, `t2.micro`, or `t4g.micro` (default: `t3.micro`), encrypted `gp3` root volume (`8–30 GiB`, default `12 GiB`), `IMDSv2` required.
- **Bootstrap (`terraform/user_data.sh`):** Adds a 1 GiB swapfile, installs Docker Engine + Compose plugin, ensures `amazon-ssm-agent` is running, and prepares `/opt/devops-app/nginx/conf.d`.
- **Security Group (`aws_security_group.app_sg`):**
  - Inbound: TCP `80` (`var.allowed_http_cidr`, default `0.0.0.0/0`); TCP `22` disabled by default (`enable_ssh = false`).
  - Outbound: TCP `443`, TCP `80`, TCP/UDP `53`.
- **IAM & OIDC (`terraform/security.tf`):**
  - EC2 role: `AmazonSSMManagedInstanceCore` only.
  - Optional GitHub OIDC deploy role (`enable_github_oidc = false` by default): scoped to `environment:production` and limited to `ssm:SendCommand` (on the specific EC2 ARN and `AWS-RunShellScript`) and `ssm:GetCommandInvocation`.
- **Deployment Execution (`scripts/deploy.sh`):** Sent via AWS SSM RunShellScript as base64 payloads, pulls the image from GHCR (optionally authenticating via local `/opt/devops-app/.ghcr_creds`), restarts with `docker compose -f docker-compose.ec2.yml up -d --remove-orphans`, and polls `http://127.0.0.1/health`.
- **State Backend:** Local (`terraform/terraform.tfstate`) to avoid S3/DynamoDB charges.
