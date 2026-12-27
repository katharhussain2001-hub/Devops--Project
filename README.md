# End-to-End CI/CD Automation & Cost-Protected AWS Cloud Deployment

A production-style DevOps portfolio project that packages a Python/Flask web application in Docker, validates and scans it automatically using **GitHub Actions** and **Trivy**, publishes the verified image to **GitHub Container Registry (GHCR)**, provides **Prometheus + Grafana** monitoring locally, and includes **cost-protected Terraform + AWS Systems Manager (SSM)** deployment automation for AWS (`ap-south-1`).

> **Current Verified Status (Commit `943297e` — GitHub Actions Run #10):**
> - **Passing:** Test & Static Validation, Docker Image Build, Trivy Security Scan (`v0.77.0`, `exit-code: "1"`), Publish Image to GHCR
> - **Intentionally Skipped:** Deploy to AWS EC2 via SSM (protected by `vars.ENABLE_AWS_DEPLOY == 'true'` so no AWS costs are incurred)
> - See [docs/VERIFICATION_REPORT.md](docs/VERIFICATION_REPORT.md) for the complete audit and test results.

---

## Key Features

- **Python/Flask Web App (`app/`):** Responsive status dashboard (`/`), health endpoint (`/health`), runtime diagnostics (`/api/info`), Prometheus metrics (`/metrics`), structured JSON logging, and `X-Request-ID` header propagation.
- **Automated Testing (`tests/`):** 9 Pytest tests covering HTML rendering, static assets, health/info/metrics endpoints, error responses, request ID correlation, and JSON logs.
- **Hardened Docker Image (`docker/Dockerfile`):** Multi-stage `python:3.12-slim` build, non-root `appuser` (UID `10001`), built-in `HEALTHCHECK`, `STOPSIGNAL SIGTERM`, and build-time packaging tools (`pip`, `setuptools`, `wheel`, `ensurepip`) stripped from the final runtime image.
- **Reverse Proxy (`nginx/`):** Nginx 1.27 Alpine forwarding HTTP traffic to Flask/Gunicorn with security headers, timeouts, gzip compression, and `/nginx-health`.
- **CI/CD & Security (`.github/workflows/ci-cd.yml`):** Automated tests, YAML/JSON/Bash validation, Docker build, Trivy `HIGH`/`CRITICAL` gating (`exit-code: "1"`), GHCR image publishing, and gated AWS SSM deployment via OIDC.
- **Local Observability (`monitoring/`):** Prometheus scraping & alert rules plus a pre-provisioned Grafana dashboard (runs locally to avoid AWS RAM/cost overhead).
- **Cost-Protected AWS IaC (`terraform/`):** Minimal `ap-south-1` setup using the default VPC, a single micro EC2 instance (`t3.micro` default, `<= 30 GiB` encrypted `gp3`), IMDSv2, IAM Role for SSM, no SSH port open by default, and local Terraform state.

---

## Technology Stack

| Layer | Technology | What It Does in This Project |
| :--- | :--- | :--- |
| **Application** | Python 3.12, Flask, Gunicorn | Serves dashboard UI, API, health checks, and metrics |
| **Testing** | Pytest | Automatically checks app endpoints, errors, headers, and logs |
| **Containers** | Docker, Docker Compose | Packages the app cleanly and runs local/EC2 multi-container stacks |
| **Reverse Proxy** | Nginx 1.27 Alpine | Receives HTTP traffic, adds security headers, forwards to Flask |
| **CI/CD** | GitHub Actions | Runs tests, builds image, scans with Trivy, publishes to GHCR |
| **Security** | Trivy (`v0.77.0`), OIDC, IMDSv2 | Blocks fixable `HIGH`/`CRITICAL` CVEs; keyless AWS auth |
| **Registry** | GHCR (`ghcr.io`) | Stores built Docker images tagged with `<git-sha>` and `latest` |
| **Monitoring** | Prometheus + Grafana | Collects request/latency/health metrics and renders dashboards |
| **Cloud & IaC** | AWS EC2, IAM, SG, SSM, Terraform | Provisions low-cost server and deploys without SSH |
| **Scripting** | Bash | Deployment, health checks, Trivy scan, validation, and cost audit |

---

## Architecture Overview

```mermaid
flowchart LR
    Dev["Developer"] -->|git push main| GH["GitHub Repository"]
    GH --> T["test\nPytest + Syntax + YAML"]
    T --> B["build-and-scan\nDocker Build + Trivy v0.77.0"]
    B -->|"Push to main"| Pub["publish\nPush to GHCR (ghcr.io)"]
    Pub -->|"ENABLE_AWS_DEPLOY == 'true'\n+ production approval"| Dep["deploy\nAWS OIDC + SSM"]

    subgraph Local ["Local Stack (docker-compose.yml)"]
        LNginx["Nginx :8080"] --> LApp["Flask + Gunicorn :5000"]
        Prom["Prometheus :9090"] -->|"Scrape /metrics"| LApp
        Graf["Grafana :3000"] --> Prom
    end

    subgraph AWS ["AWS ap-south-1 (Not Yet Deployed)"]
        ENginx["Nginx :80"] --> EApp["Flask + Gunicorn :5000"]
    end

    Dep -.->|"Pull from GHCR"| ENginx
```

For full diagrams and details, see [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md).

---

## Quick Start (Run Locally)

### 1. Run Python Tests & App

```bash
python -m venv .venv
# Windows PowerShell:
.\.venv\Scripts\Activate.ps1
# Linux / macOS / WSL:
# source .venv/bin/activate

pip install -r requirements-dev.txt
pytest -v
python -m app.wsgi
```

Visit:
- `http://127.0.0.1:5000/` — Status dashboard
- `http://127.0.0.1:5000/health` — JSON health check
- `http://127.0.0.1:5000/api/info` — App metadata & runtime info
- `http://127.0.0.1:5000/metrics` — Prometheus metrics

### 2. Run Full Local Stack (Docker Compose)

Make sure Docker Desktop (or Docker Engine on Linux) is running:

```bash
cp .env.example .env
docker compose up -d --build
```

| Service | Local URL | Purpose |
| :--- | :--- | :--- |
| **App via Nginx** | `http://localhost:8080` | Web UI, `/health`, `/api/info`, `/metrics` |
| **Prometheus** | `http://localhost:9090` | Metrics scraping & alert rules |
| **Grafana** | `http://localhost:3000` | Pre-provisioned dashboard (`admin` / `admin` by default) |

Stop the stack when finished:

```bash
docker compose down -v
```

---

## CI/CD Pipeline Summary

Every push or pull request to `main` triggers [`.github/workflows/ci-cd.yml`](.github/workflows/ci-cd.yml):

1. **`test`** — Installs `requirements-dev.txt`, checks Python syntax, runs `pytest -v`, validates Bash scripts (`bash -n`), validates Docker Compose configs, and parses all YAML/JSON files.
2. **`build-and-scan`** — Builds `docker/Dockerfile` with `load: true`, then scans the image with Trivy `v0.77.0` (`exit-code: "1"`, `ignore-unfixed: true`, `severity: CRITICAL,HIGH`).
3. **`publish`** *(push to `main` only)* — Logs into `ghcr.io` with `GITHUB_TOKEN` and pushes `:<github.sha>` and `:latest`.
4. **`deploy`** *(skipped unless `vars.ENABLE_AWS_DEPLOY == 'true'`)* — Authenticates to AWS via OIDC, sends deployment payload via AWS SSM RunShellScript, and optionally verifies `APP_PUBLIC_URL/health`.

See [docs/CI_CD_PIPELINE.md](docs/CI_CD_PIPELINE.md) for the complete stage-by-stage walkthrough.

---

## Project Documentation

| Document | Contents |
| :--- | :--- |
| [docs/PROJECT_OVERVIEW.md](docs/PROJECT_OVERVIEW.md) | Purpose, problems solved, components, beginner-friendly tech explanations |
| [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) | App, CI/CD, Docker, GHCR, and AWS architecture with Mermaid diagrams |
| [docs/CI_CD_PIPELINE.md](docs/CI_CD_PIPELINE.md) | Every pipeline job, Trivy scan, GHCR publish, and deployment gate |
| [docs/SETUP_GUIDE.md](docs/SETUP_GUIDE.md) | Prerequisites, env vars, local commands, and troubleshooting |
| [docs/SECURITY.md](docs/SECURITY.md) | Trivy scanning, container hardening, Nginx headers, IAM/OIDC, open considerations |
| [docs/VERIFICATION_REPORT.md](docs/VERIFICATION_REPORT.md) | Actual audit, local validation results, Run #10 status, remaining tasks |
| [docs/aws-cost-protection.md](docs/aws-cost-protection.md) | Existing AWS cost-protection and cleanup guide |
| [docs/github-setup.md](docs/github-setup.md) | Existing GitHub setup reference |
| [docs/resume-description.md](docs/resume-description.md) | Existing resume bullets & talking points |

---

## Important Note About AWS & Local Changes

- **No AWS resources have been provisioned yet.** Deploying to AWS requires installing Terraform, configuring AWS credentials/Budgets, running `terraform plan` & `terraform apply`, setting GitHub repository secrets/variables (`AWS_ROLE_ARN`, `EC2_INSTANCE_ID`, `ENABLE_AWS_DEPLOY`), and approving the `production` environment.
- **Uncommitted local edits exist** in the working tree (separate from commit `943297e`). See [docs/VERIFICATION_REPORT.md](docs/VERIFICATION_REPORT.md) for details before committing further changes.
