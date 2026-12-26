# Portfolio Screenshots Checklist

Capture and save these screenshots in `screenshots/` after running the stack locally and/or on GitHub Actions:

1. `01-flask-dashboard.png` — Browser showing `http://localhost:8080` status dashboard (`Healthy` pill, metadata cards, endpoint links).
2. `02-github-actions-pipeline.png` — Green GitHub Actions workflow showing `test`, `build-and-scan`, and `publish`.
3. `03-trivy-scan-output.png` — Trivy vulnerability scan output from local terminal or GitHub Actions logs.
4. `04-prometheus-targets.png` — Prometheus `http://localhost:9090/targets` showing `devops-flask-app` state `UP`.
5. `05-grafana-dashboard.png` — Grafana `http://localhost:3000` showing live request rate, P95 latency, and memory graphs.
6. `06-terraform-plan.png` — `terraform plan` output verifying only the 6 approved minimal AWS resources.
