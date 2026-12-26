# End-to-End CI/CD Automation & Cost-Protected AWS Cloud Deployment

A production-style DevOps portfolio project demonstrating containerized Python/Flask application development, Nginx reverse proxying, automated CI/CD with GitHub Actions & Trivy vulnerability scanning, local Prometheus/Grafana observability, and **strictly cost-protected** AWS infrastructure provisioning via Terraform and AWS Systems Manager (SSM).

---

## Architecture Overview

```mermaid
flowchart LR
    Dev["Developer Workstation\n(Git + Docker + Local Monitoring)"] -->|git push main| GH["GitHub Repository"]
    GH -->|"1. Pytest + Syntax"| CI1["GitHub Actions: Test"]
    CI1 -->|"2. Build + Trivy Scan"| CI2["GitHub Actions: Security"]
    CI2 -->|"3. Push Image"| GHCR["GitHub Container Registry\n(ghcr.io)"]
    CI2 -->|"4. OIDC + Manual Approval\n(ENABLE_AWS_DEPLOY=true)"| SSM["AWS Systems Manager\n(SSM RunShellScript)"]

    subgraph Local ["Local Laptop Stack (Zero Cloud Cost)"]
        Prom["Prometheus :9090"] -->|"Scrape /metrics"| LocalApp["Local Flask + Nginx :8080"]
        Graf["Grafana :3000"] -->|"PromQL"| Prom
    end

    subgraph AWS ["AWS ap-south-1 (Minimal Free-Tier Architecture)"]
        subgraph VPC ["Default VPC & Subnet"]
            EC2["Single EC2 (t3.micro, 12 GiB gp3)\nSG: HTTP 80 only | IMDSv2 | No SSH"]
            Nginx["Nginx Reverse Proxy :80"] --> Flask["Flask + Gunicorn :5000\n(Non-root appuser)"]
        end
    end

    SSM -->|"Pull & Restart"| EC2
    GHCR -->|"docker pull"| EC2
    User["End User / Browser"] -->|"HTTP :80"| Nginx
```

---

## Technology Stack

| Layer | Technology | Purpose |
|---|---|---|
| **Application** | Python 3.12, Flask, Gunicorn | Status dashboard UI, `/health`, `/api/info`, `/metrics`, JSON logging |
| **Testing** | Pytest | Automated endpoint, metrics, header, error-handling, and logging tests |
| **Containerization** | Docker, Docker Compose | Multi-stage slim image, non-root execution, local & EC2 compose stacks |
| **Reverse Proxy** | Nginx 1.27 Alpine | HTTP reverse proxy, security headers, gzip, timeouts, health checks |
| **CI/CD & Registry** | GitHub Actions, GHCR | Automated test, build, Trivy scan, image publish, OIDC + SSM deploy |
| **Security** | Trivy, AWS IAM/OIDC, SSM, IMDSv2 | Vulnerability gating, keyless AWS auth, SSH-less management |
| **IaC** | Terraform (`>= 1.6.0`) | Reproducible minimal AWS provisioning in `ap-south-1` with local state |
| **Monitoring** | Prometheus + Grafana | Local container metrics scraping, alerting rules, pre-provisioned dashboard |
| **Automation** | Bash | Deployment, health-check, Trivy scan, validation, and AWS cost-audit scripts |

---

## Project Structure

```text
devops-cicd-project/
├── app/
│   ├── __init__.py              # Flask app factory, JSON logger, Prometheus middleware
│   ├── config.py                # Environment-based configuration
│   ├── metrics.py               # Prometheus counters, histograms, and gauges
│   ├── routes.py                # /, /health, /api/info, /metrics endpoints
│   ├── wsgi.py                  # Gunicorn WSGI entrypoint
│   ├── static/style.css         # Responsive dashboard styling
│   └── templates/index.html     # Live status dashboard UI
├── tests/
│   ├── conftest.py              # Pytest fixtures
│   └── test_app.py              # Automated unit & integration tests
├── docker/
│   ├── Dockerfile               # Multi-stage, non-root Python 3.12 slim image
│   └── docker-compose.ec2.yml   # Lightweight EC2 runtime (app + nginx only)
├── nginx/
│   ├── nginx.conf               # Core Nginx configuration
│   └── conf.d/default.conf      # Reverse proxy, security headers, timeouts
├── monitoring/
│   ├── prometheus/
│   │   ├── prometheus.yml       # Scrape configuration
│   │   └── alerts.yml           # AppDown, HighErrorRate, HighResponseLatency
│   └── grafana/
│       ├── dashboards/flask-devops-dashboard.json
│       └── provisioning/        # Auto-provisioned datasource & dashboard
├── terraform/
│   ├── providers.tf             # Local backend + AWS provider (ap-south-1)
│   ├── variables.tf             # Guardrailed variables (micro instances, <=30 GiB)
│   ├── main.tf                  # Default VPC/Subnet lookups + single EC2 instance
│   ├── security.tf              # Security Group, EC2 SSM IAM Role, optional OIDC role
│   ├── outputs.tf               # Instance ID, Public IP, URL, SSM command
│   ├── user_data.sh             # Swapfile + Docker Engine + SSM verification
│   └── terraform.tfvars.example
├── scripts/
│   ├── deploy.sh                # Idempotent EC2 container deployment + health check
│   ├── health_check.sh          # Endpoint verification script
│   ├── trivy_scan.sh            # Local Trivy container vulnerability scan
│   ├── local_validate.sh        # Full local validation runner
│   └── aws_cost_check.sh        # Read-only AWS resource & cost audit script
├── docs/
│   ├── aws-cost-protection.md   # Pricing table, Budgets, credit & cleanup guide
│   ├── security.md              # Defense-in-depth security controls
│   ├── resume-description.md    # Resume bullets & interview talking points
│   └── github-setup.md          # Git push, GHCR, OIDC & Environment approval setup
├── screenshots/README.md        # Portfolio screenshot guide
├── .github/workflows/ci-cd.yml  # Complete CI/CD pipeline
├── .dockerignore
├── .gitignore
├── .env.example
├── docker-compose.yml           # Full local stack (app + nginx + prometheus + grafana)
├── requirements.txt
├── requirements-dev.txt
└── README.md
```

---

## Local Installation & Testing (Zero AWS Cost)

### 1. Python Virtual Environment & Pytest

```bash
python -m venv .venv
# Linux / macOS / WSL:
source .venv/bin/activate
# Windows PowerShell:
# .\.venv\Scripts\Activate.ps1

pip install -r requirements-dev.txt
pytest -v
```

Run the Flask development server directly:

```bash
python -m app.wsgi
# Visit http://127.0.0.1:5000
```

---

## Docker & Local Monitoring Stack

Start the full local stack (**Flask + Nginx + Prometheus + Grafana**):

```bash
cp .env.example .env
docker compose up -d --build
```

Verify endpoints and monitoring:

| Service | URL | Notes |
|---|---|---|
| **App via Nginx** | `http://localhost:8080` | Dashboard UI + `/health`, `/api/info`, `/metrics` |
| **Prometheus** | `http://localhost:9090` | Targets & alert rules (`AppDown`, `HighErrorRate`) |
| **Grafana** | `http://localhost:3000` | Default login `admin` / `admin` (`DevOps Flask Application Observability` dashboard auto-loaded) |

Run endpoint smoke checks & Trivy scan:

```bash
./scripts/health_check.sh http://localhost:8080
./scripts/trivy_scan.sh devops-flask-app:local
```

Stop local containers:

```bash
docker compose down -v
```

---

## CI/CD Pipeline (`.github/workflows/ci-cd.yml`)

```mermaid
flowchart LR
    P["Push / PR to main"] --> T["test\nPytest + Syntax + YAML"]
    T --> B["build-and-scan\nDocker Build + Trivy Scan"]
    B -->|"Push to main only"| Pub["publish\nPush to ghcr.io"]
    Pub -->|"ENABLE_AWS_DEPLOY == 'true'\n+ Manual Approval"| Dep["deploy\nOIDC + AWS SSM + Health Check"]
```

1. **`test`**: Installs dependencies, compiles Python sources, executes `pytest -v`, validates Bash syntax (`bash -n`), and validates YAML/Compose configs.
2. **`build-and-scan`**: Builds the Docker image and fails if Trivy detects unfixed `HIGH` or `CRITICAL` vulnerabilities.
3. **`publish`**: Logs into `ghcr.io` with `GITHUB_TOKEN` and pushes `:<git-sha>` and `:latest` tags on pushes to `main`.
4. **`deploy`**: Disabled by default (`vars.ENABLE_AWS_DEPLOY == 'true'`) and protected by a GitHub `production` environment approval gate. Authenticates via OIDC (no static AWS keys) and deploys through AWS Systems Manager (`aws ssm send-command`) without SSH.

---

## Terraform & AWS Deployment (Approval Required)

> [!CAUTION]
> **Cost Protection Rule**: Do NOT run `terraform apply` until you have reviewed [docs/aws-cost-protection.md](docs/aws-cost-protection.md), verified Free Tier eligibility for your AWS account in `ap-south-1`, and set up an AWS Budget alert.

```bash
cd terraform
cp terraform.tfvars.example terraform.tfvars
terraform fmt -check
terraform init
terraform validate
terraform plan
```

Review the `terraform plan` output carefully—it must create **only** the single EC2 instance (`t3.micro`), 12 GiB `gp3` volume, 1 Security Group, 1 EC2 IAM Role, and 1 Instance Profile (plus optional OIDC role if `enable_github_oidc = true`).

Apply only after explicit approval:

```bash
terraform apply
```

---

## Security Configuration

- Non-root container user (`appuser`, UID `10001`) and `no-new-privileges:true`.
- Nginx security headers (`X-Frame-Options`, `X-Content-Type-Options`, `Content-Security-Policy`, `Referrer-Policy`, `Permissions-Policy`) and `server_tokens off`.
- Terraform enforces IMDSv2 (`http_tokens = "required"`), encrypted root EBS volume, and disables SSH (`enable_ssh = false`) in favor of AWS SSM.
- GitHub Actions uses OIDC federation scoped strictly to `refs/heads/main`.

See [docs/security.md](docs/security.md) for details.

---

## Cost-Protection Measures

- **No expensive managed services**: Zero EKS, NAT Gateway, ALB/NLB, RDS, ElastiCache, Route 53, ECR, or CloudWatch custom metrics.
- **Local state & local monitoring**: Terraform state is stored locally; Prometheus and Grafana run on your laptop rather than AWS.
- **Terraform variable validation**: `instance_type` restricted to `t3.micro` / `t2.micro` / `t4g.micro`; `root_volume_size` capped at `<= 30 GiB`.
- **Read-only audit script**: Run `./scripts/aws_cost_check.sh` anytime to check instances, volumes, Elastic IPs, and snapshots.

---

## Cleanup Instructions

Always destroy AWS resources immediately after testing:

```bash
cd terraform
terraform destroy
../scripts/aws_cost_check.sh
```

Confirm in the AWS Console (`ap-south-1`) that EC2 Instances, EBS Volumes, Elastic IPs, and Snapshots are all empty.

---

## Troubleshooting

| Symptom | Likely Cause | Fix |
|---|---|---|
| `docker compose up` fails on port `8080` / `3000` / `9090` | Port already in use locally | Override `NGINX_PORT`, `GRAFANA_PORT`, or `PROMETHEUS_PORT` in `.env` |
| Prometheus target shows `DOWN` | `app` container still starting or unhealthy | Check `docker compose logs app` and `http://localhost:8080/health` |
| AWS SSM `send-command` says instance not connected | EC2 still booting or IAM profile missing | Wait 2–3 minutes after launch; verify `ec2_ssm_role` has `AmazonSSMManagedInstanceCore` |
| EC2 `docker pull` fails from `ghcr.io` | Package visibility is private | Make GHCR package public or provide read-only `GHCR_READ_TOKEN` secret |
