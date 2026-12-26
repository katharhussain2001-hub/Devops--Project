#!/usr/bin/env bash
set -euo pipefail

IMAGE_NAME="${1:-devops-flask-app:local}"
SEVERITY="${SEVERITY:-HIGH,CRITICAL}"

if ! command -v trivy >/dev/null 2>&1; then
  echo "[trivy] ERROR: trivy is not installed."
  echo "Install via: https://aquasecurity.github.io/trivy/latest/getting-started/installation/"
  exit 1
fi

echo "[trivy] Scanning image ${IMAGE_NAME} for ${SEVERITY} vulnerabilities..."
trivy image --severity "${SEVERITY}" --ignore-unfixed --exit-code 1 "${IMAGE_NAME}"
echo "[trivy] Scan completed with no unfixed ${SEVERITY} vulnerabilities."
