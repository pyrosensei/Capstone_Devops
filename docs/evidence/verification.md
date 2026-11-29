# ModelWatch execution evidence

- Local Linux Python 3.11 trained the classifier and ran the API. The held-out evaluation used 2,000 rows. The healthy scenario found no inputs exceeding both drift thresholds. The drift batch flagged amount and transaction frequency. The degraded batch F1 was 0.0 against a reference F1 of 0.24 and no features met the drift rule.
- Local unit/API tests passed 16 checks with 96% statement coverage, including operator permissions and the effect of a stored policy.
- The GitHub backup branch preserves DevPlane at revision `1d51fd8`.

## Local product and operations

- Browser run on Microsoft Edge clicked all three scenarios, checked the five plots, rejected invalid CSV, accepted unlabeled input without displaying accuracy, reset the view, scored one transaction and confirmed the 390 px viewport fits. [Actual screenshot](modelwatch-browser.png).
- Docker image startup and live HTTP smoke passed on build revision `aac18bf3d1a8b04e07a60a96807d95f809ea8772`. It served single inference, three scenarios, CSV and reset.
- GitHub Actions run [46271836680](https://github.com/pyrosensei/Capstone_Devops/actions/runs/46271836680) passed lint, 16 tests and Docker smoke at `178ddf5c02feb5327c774a4475a8b7bc54d7fd3b`.
- A 12-second workload produced 45 successful predictions and four controlled HTTP 422 errors. Prometheus saw the target as up, four HTTP 422 responses and a nonzero prediction count. Grafana's health endpoint reported version 11.1.4 and a healthy database.
- Fluentd received searchable Docker application records for CSV analysis and reset. Kubernetes log collection has a separate manifest and needs its own runtime evidence.
- pip-audit found no known vulnerabilities in the pinned runtime package list. This is dependency evidence. Image scanning and SonarQube need separate completed runs.

## Deployment and campus rubric gaps

Public deployment is paused at the owner’s request. Terraform initialization, validation and plan succeeded. The isolated kind cluster was created, but the Kubernetes client hit TLS handshake timeouts under workstation memory pressure. Scaling, rollout/undo, blue-green, canary and a Git-driven Argo CD sync cannot be claimed from the manifests. The authenticated Jenkins job was seeded and reached dependency installation. A successful automatically triggered build remains outstanding. The Ansible deployment must be run against the explicit inventory and its actual play recap captured.
