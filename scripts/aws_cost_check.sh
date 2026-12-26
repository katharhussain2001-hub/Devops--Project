#!/usr/bin/env bash
set -euo pipefail

REGION="${AWS_REGION:-ap-south-1}"

if ! command -v aws >/dev/null 2>&1; then
  echo "[aws-cost-check] ERROR: AWS CLI is not installed."
  exit 1
fi

echo "=== Read-Only AWS Cost & Resource Audit (${REGION}) ==="

echo "--- Active EC2 Instances ---"
aws ec2 describe-instances \
  --region "${REGION}" \
  --filters "Name=instance-state-name,Values=pending,running,stopping,stopped" \
  --query "Reservations[].Instances[].[InstanceId,InstanceType,State.Name,PublicIpAddress,Tags[?Key=='Name']|[0].Value]" \
  --output table

echo "--- EBS Volumes ---"
aws ec2 describe-volumes \
  --region "${REGION}" \
  --query "Volumes[].[VolumeId,Size,VolumeType,State,Attachments[0].InstanceId]" \
  --output table

echo "--- Allocated Elastic IPv4 Addresses ---"
aws ec2 describe-addresses \
  --region "${REGION}" \
  --query "Addresses[].[AllocationId,PublicIp,AssociationId,InstanceId]" \
  --output table

echo "--- Owned EBS Snapshots ---"
aws ec2 describe-snapshots \
  --region "${REGION}" \
  --owner-ids self \
  --query "Snapshots[].[SnapshotId,VolumeSize,StartTime,Description]" \
  --output table

echo "=== Audit Complete ==="
