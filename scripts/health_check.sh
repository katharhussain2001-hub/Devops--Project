#!/usr/bin/env bash
set -euo pipefail

BASE_URL="${1:-http://localhost:8080}"
MAX_RETRIES="${MAX_RETRIES:-10}"
SLEEP_SECONDS="${SLEEP_SECONDS:-3}"

echo "[health] Checking endpoints at ${BASE_URL}"

for attempt in $(seq 1 "${MAX_RETRIES}"); do
  if curl -fsS "${BASE_URL}/health" >/dev/null 2>&1; then
    break
  fi
  if [ "${attempt}" -eq "${MAX_RETRIES}" ]; then
    echo "[health] FAIL: ${BASE_URL}/health did not become healthy"
    exit 1
  fi
  echo "[health] Retry ${attempt}/${MAX_RETRIES}..."
  sleep "${SLEEP_SECONDS}"
done

echo "[health] /health response:"
curl -fsS "${BASE_URL}/health"
echo ""

echo "[health] /api/info response:"
curl -fsS "${BASE_URL}/api/info"
echo ""

echo "[health] /metrics sample:"
curl -fsS "${BASE_URL}/metrics" | head -n 15
echo "[health] All endpoint checks passed."
