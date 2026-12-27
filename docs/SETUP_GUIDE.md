# Setup & Local Execution Guide

This guide covers everything needed to run and validate the project locally without incurring any AWS costs.

---

## 1. Prerequisites

| Tool | Required For | Notes |
| :--- | :--- | :--- |
| **Python 3.12+** | Running Flask app & Pytest | Verified with `3.12.10` |
| **Git** | Cloning & version control | Needed for all workflows |
| **Docker & Docker Compose** | Local full stack (Flask, Nginx, Prometheus, Grafana) | Docker Desktop on Windows or Docker Engine on Ubuntu |
| **Trivy** *(optional)* | Local vulnerability scanning | Already runs automatically in GitHub Actions |
| **Terraform `>= 1.6.0`** *(optional)* | AWS provisioning | Only needed when deploying to AWS |
| **AWS CLI v2** *(optional)* | Cost audit & SSM commands | Only needed when deploying to AWS |

---

## 2. Environment Variables

Copy `.env.example` to `.env` for Docker Compose:

```bash
cp .env.example .env
```

Variables used by the application and Compose stacks (from `app/config.py`, `docker-compose.yml`, and `docker/docker-compose.ec2.yml`):

| Variable | Default | Used By | Purpose |
| :--- | :--- | :--- | :--- |
| `APP_NAME` | `DevOps Cloud Monitor` | Flask | Display name on UI and API |
| `APP_ENV` | `development` (`local` in Compose, `production` on EC2) | Flask | Environment label |
| `APP_VERSION` | `1.0.0` | Flask / Docker build arg | App version tag |
| `GIT_SHA` | `local-dev` | Flask / Docker build arg | Git commit SHA displayed on UI/API |
| `LOG_LEVEL` | `INFO` | Flask | Python logging level |
| `APP_HOST` | `0.0.0.0` | Flask | Bind address |
| `APP_PORT` | `5000` | Flask | Internal listen port |
| `NGINX_PORT` | `8080` | `docker-compose.yml` | Host port mapped to Nginx `:80` |
| `PROMETHEUS_PORT` | `9090` | `docker-compose.yml` | Host port mapped to Prometheus `:9090` |
| `GRAFANA_PORT` | `3000` | `docker-compose.yml` | Host port mapped to Grafana `:3000` |
| `GRAFANA_USER` | `admin` | `docker-compose.yml` | Grafana admin username |
| `GRAFANA_PASSWORD` | `admin` | `docker-compose.yml` | Grafana admin password |
| `APP_IMAGE` | *(required on EC2)* | `docker/docker-compose.ec2.yml` | Full GHCR image URI to pull |

> **Security:** Never commit `.env`, `.ghcr_creds`, `terraform.tfvars`, or `*.tfstate` files to Git. They are excluded by `.gitignore`.

---

## 3. Local Python Setup & Tests

```bash
# 1. Create and activate virtual environment
python -m venv .venv
# Windows PowerShell:
.\.venv\Scripts\Activate.ps1
# Ubuntu / macOS / WSL:
source .venv/bin/activate

# 2. Install app + test dependencies
pip install -r requirements-dev.txt

# 3. Check Python syntax
python -m compileall -q app tests

# 4. Run unit tests
pytest -v

# 5. Start the Flask app directly
python -m app.wsgi
```

Open `http://127.0.0.1:5000` in your browser. Press `Ctrl + C` to stop.

---

## 4. Full Local Docker & Monitoring Stack

Start Docker Desktop (Windows) or ensure the Docker service is running (Linux), then run:

```bash
docker compose up -d --build
docker compose ps
```

Endpoints once healthy:
- `http://localhost:8080` — Dashboard via Nginx
- `http://localhost:8080/health` — Flask health endpoint
- `http://localhost:8080/api/info` — App info JSON
- `http://localhost:8080/metrics` — Prometheus metrics
- `http://localhost:8080/nginx-health` — Nginx health check (`healthy`)
- `http://localhost:9090` — Prometheus UI
- `http://localhost:3000` — Grafana UI (login with `GRAFANA_USER` / `GRAFANA_PASSWORD`)

Run the project's helper validation scripts (Linux / WSL / Git Bash):

```bash
./scripts/local_validate.sh
./scripts/health_check.sh http://localhost:8080
./scripts/trivy_scan.sh devops-flask-app:local   # requires trivy CLI
```

Stop and clean up local containers and volumes:

```bash
docker compose down -v
```

---

## 5. Terraform Setup (Only When Ready for AWS)

Do **not** apply Terraform until you have read [docs/aws-cost-protection.md](aws-cost-protection.md) and set an AWS Budget alert.

```bash
cd terraform
cp terraform.tfvars.example terraform.tfvars
terraform fmt -check
terraform init
terraform validate
terraform plan
```

Destroy AWS resources immediately when finished testing:

```bash
cd terraform
terraform destroy
../scripts/aws_cost_check.sh
```

---

## 6. Troubleshooting

| Problem | Likely Cause | Fix |
| :--- | :--- | :--- |
| `failed to connect to the docker API at npipe:////./pipe/dockerDesktopLinuxEngine` | Docker Desktop is not running on Windows | Start Docker Desktop and wait until the engine shows "Running". |
| `pytest: command not found` | Virtual environment is not activated | Activate `.venv` or run `.venv\Scripts\python.exe -m pytest -v`. |
| `ModuleNotFoundError: No module named 'yaml'` | Using global Python instead of `.venv` | Activate `.venv` where `PyYAML` is installed via `requirements-dev.txt`. |
| Port `8080`, `3000`, or `9090` already in use | Another local app is bound to that port | Change `NGINX_PORT`, `GRAFANA_PORT`, or `PROMETHEUS_PORT` in `.env`. |
| Trivy fails with `CVE-2025-47273` (`setuptools 70.3.0`) | Stale Docker image or `pip` vendor SBOM present | Ensure you are building the updated `docker/Dockerfile` from commit `943297e` (which strips `pip`/`setuptools`/`wheel`/`ensurepip` from the runtime image). |
| GitHub Actions `deploy` job is skipped | Intentional cost-protection gate | Expected until `vars.ENABLE_AWS_DEPLOY` is set to `true` after Terraform provisioning. |
| `docker pull` fails on EC2 for private GHCR image | Package visibility is private | Make the GHCR package public or create `/opt/devops-app/.ghcr_creds` locally on EC2 with `GHCR_USER` and read-only `GHCR_TOKEN`. |
