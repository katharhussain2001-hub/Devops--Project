#!/usr/bin/env bash
set -euo pipefail

echo "=== DevOps Project Local Validation ==="

echo "[1/6] Checking Python syntax..."
python -m compileall -q app tests

echo "[2/6] Running Pytest..."
pytest -v

echo "[3/6] Validating Bash script syntax..."
for script in scripts/*.sh terraform/user_data.sh; do
  bash -n "${script}"
done

echo "[4/6] Validating YAML configurations..."
python -c "
import yaml, pathlib
files = [
    '.github/workflows/ci-cd.yml',
    'docker-compose.yml',
    'docker/docker-compose.ec2.yml',
    'monitoring/prometheus/prometheus.yml',
    'monitoring/prometheus/alerts.yml',
    'monitoring/grafana/provisioning/datasources/datasource.yml',
    'monitoring/grafana/provisioning/dashboards/dashboard.yml',
]
for f in files:
    yaml.safe_load(pathlib.Path(f).read_text(encoding='utf-8'))
    print(f'YAML OK: {f}')
"

if command -v docker >/dev/null 2>&1; then
  echo "[5/6] Validating Docker Compose & building image..."
  docker compose config -q
  docker build -f docker/Dockerfile -t devops-flask-app:local .
else
  echo "[5/6] SKIPPED: docker not found in PATH"
fi

if command -v terraform >/dev/null 2>&1; then
  echo "[6/6] Formatting and validating Terraform..."
  terraform -chdir=terraform fmt -check
  terraform -chdir=terraform init -backend=false
  terraform -chdir=terraform validate
else
  echo "[6/6] SKIPPED: terraform not found in PATH"
fi

echo "=== Validation Complete ==="
