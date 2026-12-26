# AWS Cost Protection & Billing Governance Guide

> [!WARNING]
> Your AWS account is a **paid account with limited Free Tier credits**, NOT an unlimited free sandbox. **AWS Budgets alerts notify you—they do NOT automatically stop resources or cap spending.** Always verify active resources and run `terraform destroy` when finished testing.

---

## 1. Pre-Deployment Resource & Cost Assessment (`ap-south-1` Mumbai)

### Planned AWS Resources (Default Terraform Configuration)

| # | Resource | Specification | Purpose |
|---|---|---|---|
| 1 | `aws_instance.app` | 1x `t3.micro` (2 vCPU, 1 GiB RAM, x86_64) | Hosts Flask container + Nginx reverse proxy |
| 2 | Root EBS Volume | 1x `12 GiB` `gp3` (encrypted, `delete_on_termination = true`) | Ubuntu 24.04 OS + Docker images |
| 3 | Default VPC & Subnet | Existing AWS default VPC & subnet | Zero new VPC/NAT costs |
| 4 | `aws_security_group.app_sg` | 1x Security Group (HTTP 80 only) | Network perimeter |
| 5 | `aws_iam_role.ec2_ssm_role` | 1x IAM Role (`AmazonSSMManagedInstanceCore`) | Passwordless/SSH-less AWS SSM access |
| 6 | `aws_iam_instance_profile.ec2_profile` | 1x IAM Instance Profile | Attaches SSM role to EC2 |
| 7 | Public IPv4 Address | 1x ephemeral Public IPv4 attached to EC2 | Public HTTP access (`$0.005/hr` if outside Free Tier) |

*(Optional zero-cost IAM resources if `enable_github_oidc = true`: 1 OIDC provider + 1 GitHub Actions deploy role.)*

### Estimated Pricing in `ap-south-1` (Mumbai)

*All prices below are approximate On-Demand Linux rates in `ap-south-1` verified against public AWS pricing references; verify exact account pricing and Free Tier eligibility in your AWS Billing & EC2 Console before deploying.*

| Cost Component | Unit Rate (`ap-south-1`) | 4-Hour Test Session | 24/7 Full Month (730 hrs) | Free Tier / Credit Coverage |
|---|---|---|---|---|
| **EC2 `t3.micro`** (x86_64, 2 vCPU, 1 GiB) | ~$0.0104 – $0.0110 / hr | ~$0.044 | ~$7.60 – $8.03 / mo | Eligible under classic 12-mo Free Tier (750 hrs/mo) and modern Free Tier credit plans; verify in EC2 Console |
| **EC2 `t4g.micro`** (optional ARM64 alternative) | ~$0.0060 / hr | ~$0.024 | ~$4.38 / mo | Eligible under modern Free Tier plans (requires ARM64 image) |
| **EBS `gp3` (12 GiB)** | ~$0.08 / GB-month (~$0.96/mo) | ~$0.005 | ~$0.96 / mo | Covered by 30 GiB Free Tier EBS allowance or account credits |
| **Public IPv4 Address** (1x in-use) | $0.005 / hr | ~$0.020 | ~$3.65 / mo | 750 hrs/mo Free Tier for first 12 months on new accounts; otherwise covered by credits or billed at $0.005/hr |
| **Data Transfer Out** (light portfolio testing < 1 GB) | $0.00 (first 100 GB/mo free internet egress) | $0.00 | $0.00 (under 100 GB) | 100 GB/mo internet egress Free Tier |
| **Total Estimated (without Free Tier waivers)** | **~$0.017 / hr** | **~$0.07** | **~$12.21 – $12.64 / mo** | **If covered by Free Tier + credits: $0.00 out-of-pocket while credits remain** |

### Important Warnings
- **Account-Specific Eligibility**: Accounts created on or after July 15, 2025 use AWS's newer credit-based Free plan where `t2.micro` may NOT be Free-Tier-eligible; `t3.micro` and `t4g.micro` are the safer defaults. Always check the *"Free tier eligible"* badge in the `ap-south-1` EC2 Launch Wizard for your account.
- **After Credits Expire**: Once Free Tier allowances or promotional credits expire, running a `t3.micro` + 12 GiB `gp3` + 1 Public IPv4 24/7 will charge approximately **$12.21–$12.64 USD/month** plus any applicable taxes.
- **Services Strictly Excluded**: No EKS, NAT Gateway (~$32/mo+), ALB/NLB (~$16/mo+), RDS, ElastiCache, Redshift, OpenSearch, Route 53 hosted zones, ECR storage, or detailed CloudWatch metrics.

---

## 2. Mandatory AWS Console Setup Before First Launch

### A. Check Billing, Credits, and Free Tier Usage
1. Open **AWS Billing and Cost Management** console.
2. Check **Credits** (left menu) to confirm remaining credit balance and expiration date.
3. Check **Free Tier** (left menu) to see active Free Tier service limits and current percentage used.
4. Enable **Billing Preferences → Receive Free Tier Usage Alerts** and **Receive Billing Alerts** with your email.

### B. Create an AWS Budget Alert ($1.00 or $5.00 Threshold)
1. Go to **AWS Budgets → Create budget → Use a template (Zero spend budget)** OR **Customized (Cost budget)**.
2. Set monthly budget amount to **$1.00** (or **$5.00**).
3. Configure alerts at **50%**, **80%**, and **100%** of actual AND forecasted spend.
4. Add your email address for notifications.
5. **Remember**: AWS Budgets only sends alerts; it does NOT shut down EC2 instances automatically.

---

## 3. Auditing Active Resources (Prevent Surprise Bills)

Run the included read-only audit script anytime:

```bash
AWS_REGION=ap-south-1 ./scripts/aws_cost_check.sh
```

Or check manually in **ap-south-1 (Mumbai)** console:
- **EC2 → Instances**: Verify 0 running/stopped instances when not testing. (Stopped instances still incur EBS volume charges!)
- **EC2 → Volumes**: Verify 0 unattached `available` EBS volumes.
- **EC2 → Elastic IPs**: Verify 0 allocated Elastic IPs (idle EIPs cost **$0.005/hr**).
- **EC2 → Network Interfaces / Public IPs**: Ensure no orphaned ENIs hold public IPv4 addresses.
- **EC2 → Snapshots**: Verify 0 forgotten AMI/EBS snapshots.
- **VPC → NAT Gateways / Load Balancers**: Confirm 0 NAT Gateways and 0 ALBs/NLBs exist.

---

## 4. Complete Cleanup Instructions

When finished demonstrating or testing on AWS:

```bash
cd terraform
terraform destroy
```

Type `yes` only after reviewing the destroy plan, then run:

```bash
../scripts/aws_cost_check.sh
```

Verify that **Active EC2 Instances**, **EBS Volumes**, **Elastic IPs**, and **Snapshots** all return empty tables.
