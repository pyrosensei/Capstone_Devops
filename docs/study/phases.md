| Phase | Verification level | Evidence and remaining proof |
| 1 · Git and GitHub | Verified | Genuine branch/backup history and pushed SignalTrace commits. Remote branch feat/modelwatch. |
| 2 · Jenkins / CI | Partially verified | Hosted Actions run 46277670863 passed on c522836. SCM-triggered build #4 at 1fa786e ran tests, archived coverage/JUnit, built the image and passed HTTP smoke. Trivy failed the gate. Registry and deployment are conditional. |
| 3 · Docker | Verified | Local image at 2655c85 and hosted CI image at c522836 passed real HTTP smoke. Non-root uid 10001 configured and independently checked. |
| 4 · Kubernetes | Partially verified | The isolated kind lab exists and manifests are present. Runtime scaling, service revision checks and rolling undo require fresh evidence. |
| 5 · Ansible | Partially verified | Explicit local inventory Compose deployment ran and verified readiness. Recap ok=5, changed=1, failed=0. Host tool installation and cluster playbook are separate paths. |
| 6 · Terraform | Verified for local lab | Prior apply created the named kind lab. Re-run init, validate, saved plan and no-op apply returned kind-modelwatch-lab. local-exec does not track external container health. |
| 7 · Prometheus / Grafana | Partially verified | Prior real traffic produced 45 valid predictions and four controlled 422s. Prometheus queries confirmed both; Grafana health passed. Kubernetes ServiceMonitor needs operator-side evidence. |
| 8 · Central logging | Partially verified | Docker Fluentd collected fresh API reset and upload events. Kubernetes DaemonSet log ingestion needs a collector run. |
| 9 · Security | Partially verified | Test suite and browser exercised auth/validation. pip-audit found no advisories in the Python lock at the prior audit. Build #4 found seven HIGH package issues. The standalone patched image scan had zero fixable HIGH/CRITICAL findings. SonarQube and live RBAC require separate evidence. |
| 10 · Deployment strategy | Configured | A live cluster experiment records old and candidate revisions, selector changes and canary response counts. No complete result attached at this checkpoint. |
| 11 · Argo CD / GitOps | Configured | Argo Application points at feat/modelwatch and the isolated GitOps overlay. Live synchronization, health and a Git-driven resource change require runtime evidence. |
