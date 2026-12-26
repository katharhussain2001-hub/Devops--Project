#!/usr/bin/env bash
set -euo pipefail

# Deployment script executed on EC2 (or via AWS SSM RunShellScript)
APP_DIR="${APP_DIR:-/opt/devops-app}"
APP_IMAGE="${APP_IMAGE:?APP_IMAGE must be set (e.g. ghcr.io/owner/repo:latest)}"
GIT_SHA="${GIT_SHA:-deployed}"
APP_VERSION="${APP_VERSION:-1.0.0}"

echo "[deploy] Preparing deployment in ${APP_DIR} for image ${APP_IMAGE}"
cd "${APP_DIR}"

export APP_IMAGE
export GIT_SHA
export APP_VERSION
export APP_ENV="production"

if [ -n "${GHCR_TOKEN:-}" ] && [ -n "${GHCR_USER:-}" ]; then
  echo "${GHCR_TOKEN}" | docker login ghcr.io -u "${GHCR_USER}" --password-stdin
fi

docker compose -f docker-compose.ec2.yml pull
docker compose -f docker-compose.ec2.yml up -d --remove-orphans

# Wait for local Nginx + Flask health probe
for attempt in $(seq 1 15); do
  if curl -fsS http://127.0.0.1/health >/dev/null 2>&1; then
    echo "[deploy] Application health check passed on attempt ${attempt}"
    docker image prune -f >/dev/null 2>&1 || true
    exit 0
  fi
  echo "[deploy] Waiting for service health (${attempt}/15)..."
  sleep 3
done

echo "[deploy] ERROR: Health check failed after 15 attempts"
docker compose -f docker-compose.ec2.yml logs --tail=50
exit 1
