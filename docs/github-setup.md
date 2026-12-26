# GitHub Publication & CI/CD Setup Instructions

## 1. Initialize & Push to GitHub

```bash
git init
git add .
git commit -m "feat: initial end-to-end DevOps CI/CD and cost-protected AWS project"
git branch -M main
git remote add origin https://github.com/<your-username>/devops-cicd-project.git
git push -u origin main
```

## 2. Verify CI Pipeline & GHCR Publishing
1. Open your repository on GitHub → **Actions** tab.
2. Confirm `test`, `build-and-scan` (Trivy), and `publish` (GHCR) succeed.
3. Under **Packages** on your GitHub profile/repo, verify the image `ghcr.io/<your-username>/devops-cicd-project` exists.
   - If the package is private, either make it public (for portfolio visibility) OR create a read-only classic PAT (`read:packages`) stored as secret `GHCR_READ_TOKEN`.

## 3. Configure Safe AWS Deployment Gate (Optional — Only After Approving Costs)
1. In GitHub repo **Settings → Environments**, create an environment named **`production`** and enable **Required reviewers** (add yourself) so AWS deployments always pause for manual approval.
2. In **Settings → Secrets and variables → Actions**:
   - **Variables**:
     - `ENABLE_AWS_DEPLOY` = `false` (keep `false` until Terraform infrastructure is provisioned and approved!)
     - `AWS_REGION` = `ap-south-1`
     - `EC2_INSTANCE_ID` = `<terraform output instance_id>`
     - `APP_PUBLIC_URL` = `<terraform output application_url>`
   - **Secrets**:
     - `AWS_ROLE_ARN` = `<terraform output github_deploy_role_arn>`
     - `GHCR_READ_TOKEN` = *(only needed if GHCR package is private)*
3. Only when ready to test cloud deployment, set `ENABLE_AWS_DEPLOY` to `true`.
4. After testing, set `ENABLE_AWS_DEPLOY` back to `false` and run `terraform destroy`.
