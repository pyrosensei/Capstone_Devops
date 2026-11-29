# SignalTrace execution evidence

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

## SignalTrace workspace checkpoint

- The final workspace architecture continues the existing Python application. Edge desktop and mobile exercised every navigation view, all scenarios, a valid labeled CSV, a valid unlabeled CSV, invalid CSV, the three dataset download endpoints, reset, individual inference and all SQLite operator workflows. The test captured the [overview](signaltrace-overview.png), the [shifted batch](signaltrace-drift.png) and the [mobile workspace](signaltrace-mobile.png); the raw [demo metrics](demo-results.json) came from the live API.
- Local pytest rerun passed 16 checks at 96% statement coverage. The runtime image for `2655c856f124c40904cdd1413f207af5552c3ee9` became healthy on loopback and passed the HTTP smoke. The later GitHub Actions run [46276695504](https://github.com/pyrosensei/Capstone_Devops/actions/runs/46276695504) passed lint, unit/API coverage and Docker smoke at `1fa786e32371ce39666bdb67cd23aaa4fdc8cb58`.
- Jenkins build #4 was automatically triggered by an SCM change at the same `1fa786e` SHA. Coverage and JUnit were archived and the image passed HTTP smoke. Trivy executed and failed the security gate with five high Debian package findings and two high Python tool metadata findings. No registry publish or deployment was part of this lab run.
- Ansible's local Compose play ran with the explicit inventory. Readiness returned HTTP 200. Recap: ok=5, changed=1, unreachable=0, failed=0, skipped=1. Terraform initialized, validated and applied a saved no-op plan using the existing locally provisioned kind resource and returned context `kind-modelwatch-lab`.
- The [phase ledger](../study/phases.md) records status by rubric item. Public deployment remains paused.

## Hosted CI and security follow-up

- The completed [GitHub Actions run 46277670863](https://github.com/pyrosensei/Capstone_Devops/actions/runs/46277670863) verified lint, JavaScript syntax, tests and Docker HTTP smoke at `c522836`. Chromium verified the final layout and updated the desktop/mobile browser captures. It exercised both valid upload modes, invalid CSV, all scenarios, inference, reset, and authorized policy creation, update, use, and deletion.
- Trivy's patched runtime preview scan exited 0 with zero fixable HIGH/CRITICAL findings under that scan policy. The preview image ID was `sha256:92b3e0a05f2052a76189de07dfb7566eccd8c4f9ad929ddbc1527b26039b7c19`. Runtime package remediation landed in `2434b69`. This standalone scan is distinct from a successful SCM-triggered Jenkins build.
- `promtool check rules` validated all three new SignalTrace alerts. The local review did not execute live alert firing.
- For private remote verification, see the [Codespaces guide](../codespaces-lab.md). The initial CLI HTTP 403 was resolved by approving the `codespace` scope. The machine-selection API returned two options and the Codespaces list was empty. Account confirmation of the paid-use stop is pending. A Codespace has not been provisioned. No new paid resources were started.
- The public standard-runner [migration commit check](https://github.com/pyrosensei/Capstone_Devops/actions/runs/46290400939) passed at `5e4ff16`. Both `kubectl kustomize kubernetes/base` and `kubectl kustomize gitops/overlays/lab` rendered successfully and produced identical resources for the baseline tag. This confirms render-time compatibility, separate from live Argo reconciliation.
