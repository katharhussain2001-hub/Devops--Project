# Project Overview

This document explains **what this project is**, **what problems it solves**, and **every major technology** in simple English.

---

## 1. Project Purpose

This repository implements an **end-to-end DevOps workflow** around a lightweight Python/Flask web application (`DevOps Cloud Monitor`).

Instead of manually testing code, building containers, checking for vulnerabilities, and publishing images by hand, this project automates those steps inside **GitHub Actions** and includes infrastructure-as-code (**Terraform**) and deployment scripts (**Bash + AWS SSM**) ready for a low-cost AWS EC2 deployment.

---

## 2. Problems Solved

| Manual Problem | How This Project Solves It |
| :--- | :--- |
| "It works on my laptop" differences | **Docker** packages Python 3.12, dependencies, and app code into one consistent image. |
| Broken code pushed to `main` | **Pytest** and static syntax/config checks run automatically on every push and PR. |
| Known vulnerabilities shipped to production | **Trivy (`v0.77.0`)** scans the built image and blocks the pipeline if fixable `HIGH` or `CRITICAL` CVEs exist. |
| Manual image uploads | **GitHub Actions** automatically tags and pushes verified images to **GHCR (`ghcr.io`)**. |
| Hardcoded AWS keys or open SSH ports | **GitHub OIDC** + **AWS SSM** enable keyless deployments without opening TCP port 22. |
| Accidental cloud bills | **Terraform** guardrails limit EC2 to micro instances (`<= 30 GiB`), keep monitoring local, and gate deploys behind `ENABLE_AWS_DEPLOY=true`. |
| Blind deployments with no visibility | **Prometheus** collects metrics and **Grafana** visualizes request rate, latency, and app health locally. |

---

## 3. Main Components

| Component | Location | Status Summary |
| :--- | :--- | :--- |
| **Flask Web App** | `app/` | Implemented and tested locally (9/9 Pytest tests pass; all endpoints return HTTP `200`). |
| **Automated Tests** | `tests/` | Implemented and passing in both local Pytest and GitHub Actions Run #10. |
| **Docker & Compose** | `docker/Dockerfile`, `docker-compose.yml`, `docker/docker-compose.ec2.yml` | Image built & scanned in Run #10; both Compose files pass `docker compose config -q`. Local daemon currently stopped. |
| **Nginx Reverse Proxy** | `nginx/nginx.conf`, `nginx/conf.d/default.conf` | Implemented; not yet runtime-tested locally (Docker daemon stopped) or on AWS. |
| **GitHub Actions CI/CD** | `.github/workflows/ci-cd.yml` | Implemented and **verified green** on Run #10 (`943297e`) for CI, scan, and publish. |
| **Trivy Security Scan** | `.github/workflows/ci-cd.yml`, `scripts/trivy_scan.sh` | Verified in Run #10 (`v0.77.0`, `exit-code: "1"`). Local `trivy` CLI not installed. |
| **Container Registry (GHCR)** | `.github/workflows/ci-cd.yml` | Verified in Run #10 (`Publish Image to GHCR` succeeded). |
| **Prometheus & Grafana** | `monitoring/` | Configs & dashboard JSON validated syntactically; runtime stack not yet tested locally (Docker daemon stopped). |
| **Terraform (AWS IaC)** | `terraform/` | Implemented with cost-protection guardrails; `terraform` CLI not installed locally; not yet applied. |
| **Deployment & Utility Scripts** | `scripts/`, `terraform/user_data.sh` | All 6 Bash scripts pass `bash -n`; EC2 deployment script not yet executed against a live server. |

---

## 4. Technologies Explained in Simple English

### Python & Flask (`app/`)
- **What it is:** A simple programming language and lightweight web framework.
- **Why it is used:** Easy to read, fast to test, and ideal for microservices and status APIs.
- **How it works here:** `app/__init__.py` creates the Flask app with JSON logging and Prometheus middleware. `app/routes.py` serves `/`, `/health`, `/api/info`, and `/metrics`. `app/wsgi.py` exposes `app` for **Gunicorn** (the production WSGI server).

### Pytest (`tests/`)
- **What it is:** An automated testing tool for Python.
- **Why it is used:** Catches bugs before code is built or deployed.
- **How it works here:** `tests/test_app.py` sends simulated HTTP requests to all endpoints using Flask's `test_client()` and checks status codes, JSON responses, headers, error handling, and logging.

### Docker & Docker Compose (`docker/`, `docker-compose.yml`)
- **What it is:** Docker packs an app and everything it needs into a portable container image. Docker Compose starts multiple containers together.
- **Why it is used:** Ensures the app runs the exact same way on your laptop, in GitHub Actions, and on AWS.
- **How it works here:** `docker/Dockerfile` uses a two-stage `python:3.12-slim` build, runs as non-root `appuser`, and removes `pip`/`setuptools`/`wheel`/`ensurepip` from the final image. `docker-compose.yml` runs Flask + Nginx + Prometheus + Grafana locally, while `docker/docker-compose.ec2.yml` runs only Flask + Nginx on EC2 to save RAM.

### GitHub Actions (`.github/workflows/ci-cd.yml`)
- **What it is:** GitHub's built-in automation service.
- **Why it is used:** Runs checks, builds, scans, and publishing automatically whenever code changes.
- **How it works here:** Triggers on push/PR to `main` (or manual `workflow_dispatch`) and runs four jobs: `test`, `build-and-scan`, `publish`, and gated `deploy`.

### Trivy (`.github/workflows/ci-cd.yml`, `scripts/trivy_scan.sh`)
- **What it is:** An open-source vulnerability scanner for container images.
- **Why it is used:** Finds known security flaws (CVEs) before an image is published.
- **How it works here:** Runs via `aquasecurity/trivy-action@v0.36.0` (with Trivy binary `v0.77.0`) using `exit-code: "1"`, `ignore-unfixed: true`, and `severity: CRITICAL,HIGH`.

### GitHub Container Registry — GHCR (`ghcr.io`)
- **What it is:** A container image registry hosted directly by GitHub.
- **Why it is used:** Zero extra AWS ECR storage cost and built-in authentication with `GITHUB_TOKEN`.
- **How it works here:** The `publish` job pushes `ghcr.io/<owner>/<repo>:<git-sha>` and `:latest` after `build-and-scan` succeeds.

### Nginx (`nginx/`)
- **What it is:** A fast, lightweight web server and reverse proxy.
- **Why it is used:** Sits in front of Flask/Gunicorn to handle client HTTP connections, add security headers, compress responses, and enforce timeouts.
- **How it works here:** Listens on port `80`, serves `/nginx-health` directly, and forwards all other traffic to `http://app:5000`.

### Prometheus & Grafana (`monitoring/`)
- **What it is:** Prometheus collects numeric metrics over time; Grafana draws charts and dashboards from them.
- **Why it is used:** Shows whether the app is up, how many requests it gets, and how fast it responds.
- **How it works here:** Prometheus scrapes `http://app:5000/metrics` every 15 seconds and evaluates alert rules (`AppDown`, `HighErrorRate`, `HighResponseLatency`). Grafana auto-loads the Prometheus datasource and `flask-devops-dashboard.json`.

### Terraform (`terraform/`)
- **What it is:** Infrastructure as Code (IaC) — define cloud servers in text files instead of clicking in the AWS Console.
- **Why it is used:** Makes AWS setup repeatable, reviewable, and easy to destroy cleanly to avoid bills.
- **How it works here:** Targets `ap-south-1`, reuses the default VPC/subnet, creates one micro EC2 instance (`t3.micro` default), a least-privilege Security Group, an EC2 SSM IAM role, and optionally a GitHub OIDC deploy role. Uses local state (`terraform.tfstate`).

### AWS EC2, IAM, Security Groups & SSM
- **What they are:**
  - **EC2:** A virtual Linux server in AWS.
  - **IAM:** Permissions system (who/what can do what in AWS).
  - **Security Group:** Virtual firewall controlling inbound/outbound ports.
  - **SSM (Systems Manager):** Lets you run commands or open a shell on EC2 securely over HTTPS without SSH.
- **Why they are used:** Provides a secure, low-cost cloud host with no open port 22 and no static AWS access keys.
- **How they work here:** Configured in `terraform/main.tf` and `terraform/security.tf`, and targeted by the gated `deploy` job in `.github/workflows/ci-cd.yml`.
