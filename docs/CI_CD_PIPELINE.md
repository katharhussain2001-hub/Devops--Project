# CI/CD Pipeline Documentation

Workflow file: [`.github/workflows/ci-cd.yml`](../.github/workflows/ci-cd.yml)

---

## 1. Triggers & Default Permissions

- **Triggers:**
  - `push` to `main`
  - `pull_request` targeting `main`
  - `workflow_dispatch` (manual run from GitHub UI)
- **Top-level Permissions:** `contents: read` (least privilege; elevated only inside individual jobs that need it).

---

## 2. Pipeline Flow

```mermaid
flowchart LR
    T["1. test\nTest & Static Validation"] --> B["2. build-and-scan\nBuild Image & Trivy Scan"]
    B -->|"push to main only"| P["3. publish\nPublish Image to GHCR"]
    P -->|"push to main AND\nENABLE_AWS_DEPLOY == 'true'"| D["4. deploy\nDeploy to AWS EC2 via SSM"]
```

---

## 3. Stage-by-Stage Breakdown

### Job 1: `test` — Test & Static Validation
- **Runner:** `ubuntu-latest`
- **Actions used:** `actions/checkout@v7`, `actions/setup-python@v7` (Python `3.12`, pip cache enabled).
- **Steps executed:**
  1. Upgrade `pip` and install `requirements-dev.txt`.
  2. Check Python syntax: `python -m compileall -q app tests`.
  3. Run automated tests: `pytest -v`.
  4. Check Bash syntax: `bash -n` on `scripts/*.sh` and `terraform/user_data.sh`.
  5. Validate Docker Compose configs:
     - `docker compose config -q`
     - `APP_IMAGE=ghcr.io/example/app:test docker compose -f docker/docker-compose.ec2.yml config -q`
  6. Parse all 7 YAML files with `yaml.safe_load` and `monitoring/grafana/dashboards/flask-devops-dashboard.json` with `json.loads`.

### Job 2: `build-and-scan` — Build Image & Trivy Security Scan
- **Needs:** `test`
- **Actions used:** `actions/checkout@v7`, `docker/setup-buildx-action@v4`, `docker/build-push-action@v7`, `aquasecurity/trivy-action@v0.36.0`.
- **Image Build Process:**
  - Computes lowercase image name: `ghcr.io/$(echo '${{ github.repository }}' | tr '[:upper:]' '[:lower:]')`.
  - Builds `docker/Dockerfile` with `context: .`, `load: true`, `push: false`, `provenance: false`.
  - Tags image as `<image>:ci-<github.sha>`.
  - Passes build args `APP_VERSION=1.0.0` and `GIT_SHA=<github.sha>`.
  - Uses GitHub Actions Buildx cache (`type=gha`).
- **Trivy Security Scan Configuration:**
  - `version: v0.77.0`
  - `image-ref: ${{ steps.meta.outputs.image }}:ci-${{ github.sha }}`
  - `format: table`
  - `exit-code: "1"` (fails pipeline if matching fixable CVEs are found)
  - `ignore-unfixed: true` (reports/blocks **fixable** vulnerabilities; ignores ones with no vendor fix yet)
  - `vuln-type: os,library`
  - `severity: CRITICAL,HIGH`

### Job 3: `publish` — Publish Image to GHCR
- **Needs:** `build-and-scan`
- **Condition:** `github.event_name == 'push' && github.ref == 'refs/heads/main'`
- **Permissions:** `contents: read`, `packages: write`
- **Outputs:** `image_uri` (`<image>:<github.sha>`)
- **Steps:**
  1. Logs into `ghcr.io` using `github.actor` and `secrets.GITHUB_TOKEN` (`docker/login-action@v4`).
  2. Sets up Docker Buildx (`docker/setup-buildx-action@v4`).
  3. Builds with `push: true`, `provenance: false`, and pushes both `:<github.sha>` and `:latest`.

### Job 4: `deploy` — Deploy to AWS EC2 via SSM
- **Needs:** `publish`
- **Condition (Cost-Protection Gate):**
  `github.event_name == 'push' && github.ref == 'refs/heads/main' && vars.ENABLE_AWS_DEPLOY == 'true'`
- **Environment:** `production` (supports GitHub manual approval protection rules)
- **Permissions:** `id-token: write`, `contents: read`
- **Required GitHub Configuration (when enabling deployment):**
  - Repository variable `ENABLE_AWS_DEPLOY`: set to `true`
  - Repository variable `EC2_INSTANCE_ID`: target EC2 instance ID
  - Repository secret `AWS_ROLE_ARN`: IAM role ARN trusted by GitHub OIDC
  - Optional repository variable `AWS_REGION`: defaults to `ap-south-1`
  - Optional repository variable `APP_PUBLIC_URL`: if set, polls `<APP_PUBLIC_URL>/health` up to 5 times
- **Steps:**
  1. Validates `EC2_INSTANCE_ID` is non-empty.
  2. Assumes `AWS_ROLE_ARN` via OIDC (`aws-actions/configure-aws-credentials@v6`).
  3. Base64-encodes `docker/docker-compose.ec2.yml`, `nginx/nginx.conf`, `nginx/conf.d/default.conf`, and `scripts/deploy.sh`.
  4. Executes them on EC2 using `aws ssm send-command` (`AWS-RunShellScript`), waits with `aws ssm wait command-executed`, prints stdout, and prints stderr + fails if status != `Success`.
  5. If `APP_PUBLIC_URL` is configured, curls `${APP_PUBLIC_URL%/}/health` up to 5 times (5s sleep).

---

## 4. Verified Latest Run

- **Commit:** `943297eb8a16358b37207b8f84bc0bc6d5906c75` (`Remove pip/setuptools from runtime image and upgrade Trivy to v0.77.0`)
- **Run:** [#10 (ID `52092158670`)](https://github.com/katharhussain2001-hub/Devops--Project/actions/runs/52092158670)
- **Result:**
  - `Test & Static Validation`: **success**
  - `Build Image & Trivy Security Scan`: **success**
  - `Publish Image to GHCR`: **success**
  - `Deploy to AWS EC2 via SSM`: **skipped** (intentional)

---

## 5. History of Fixes That Made CI Green

| Commit | Issue Resolved |
| :--- | :--- |
| `e4c5b6d` | Removed stray Markdown code fences (```` ```yaml ```` / ```` ``` ````) that caused `yaml.scanner.ScannerError` in `9578c7e`. |
| `e72018d` | Upgraded system `setuptools` in `docker/Dockerfile` (`>=78.1.1`). |
| `943297e` | Removed build-time `pip`, `setuptools`, `wheel`, and `ensurepip` from the final runtime image (eliminating the phantom `setuptools 70.3.0` / `CVE-2025-47273` finding from `pip`'s bundled vendor SBOM) and upgraded Trivy to `v0.77.0`. |
