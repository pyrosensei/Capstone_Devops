| Phase | Verification level | Evidence and remaining proof |
| --- | --- | --- |
| 1 · Git and GitHub | Verified | Genuine branch/backup history and pushed SignalTrace commits. Remote branch feat/modelwatch. |
| 2 · Jenkins / CI | Verified | Hosted Actions run 46294884989 recorded build #2 triggered by SCM polling a real push to the private fixture, with 16 tests, 95.71% coverage, Docker smoke and Trivy passing. Registry publishing remains optional and unused. |
| 3 · Docker | Verified | Local image at 2655c85 and hosted CI image passed real HTTP smoke. Non-root uid 10001 configured and independently checked. |
| 4 · Kubernetes | Verified | The hosted run created the kind lab, applied RBAC, scaled and rolled forward and back, and served distinct baseline/candidate revisions. Blue/green switching and canary traffic reached both versions. |
| 5 · Ansible | Verified for lab paths | Explicit local inventory Compose deployment had recap ok=5, changed=1, failed=0. The hosted cluster playbook deployed a ready workload with zero failed tasks. Host tool installation is a separate optional path. |
| 6 · Terraform | Verified for local lab | Prior apply created the named kind lab. Re-run init, validate, saved plan and no-op apply returned kind-modelwatch-lab. local-exec does not track external container health. |
| 7 · Prometheus / Grafana | Verified for lab | The hosted run sent 74 scores and seven intentional 422s, scraped the app, loaded all three alert rules and returned the provisioned Grafana dashboard. |
| 8 · Central logging | Verified | Compose Fluentd captured API events, and the hosted Kubernetes run captured the real reset request through its collector. |
| 9 · Security | Verified for lab | Auth and validation are covered by tests and browser checks. The SCM-triggered Jenkins build passed Trivy. SonarQube returned an `OK` gate and Kubernetes RBAC allowed listing but denied deletion. |
| 10 · Deployment strategy | Verified | The live cluster experiment recorded old and candidate revisions, service selector changes and 54/26 canary response counts. |
| 11 · Argo CD / GitOps | Verified | The scoped AppProject reached Synced and Healthy, and a later Git commit changed the image tag observed through the live API. |
| 12 · Public release | Verified | Render Blueprint deployed the checked branch as a free Docker web service at https://modelwatch-capstone.onrender.com; readiness, HTTP smoke and desktop/mobile browser checks passed from an independent connection. Operator policies are intentionally private and disabled there. |
