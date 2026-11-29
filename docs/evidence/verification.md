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

Public deployment was paused at that checkpoint. Terraform initialization, validation and plan succeeded. The isolated kind cluster was created, but the Kubernetes client hit TLS handshake timeouts under workstation memory pressure. Scaling, rollout/undo, blue-green, canary and a Git-driven Argo CD sync could not be claimed from the manifests at that time. The authenticated Jenkins job had been seeded and reached dependency installation. A successful automatically triggered build and the Ansible play recap were still outstanding. These gaps were closed by the hosted evidence below and the public release recorded at the end of this log.

## SignalTrace workspace checkpoint

- The final workspace architecture continues the existing Python application. Edge desktop and mobile exercised every navigation view, all scenarios, a valid labeled CSV, a valid unlabeled CSV, invalid CSV, the three dataset download endpoints, reset, individual inference and all SQLite operator workflows. The test captured the [overview](signaltrace-overview.png), the [shifted batch](signaltrace-drift.png) and the [mobile workspace](signaltrace-mobile.png); the raw [demo metrics](demo-results.json) came from the live API.
- Local pytest rerun passed 16 checks at 96% statement coverage. The runtime image for `2655c856f124c40904cdd1413f207af5552c3ee9` became healthy on loopback and passed the HTTP smoke. The later GitHub Actions run [46276695504](https://github.com/pyrosensei/Capstone_Devops/actions/runs/46276695504) passed lint, unit/API coverage and Docker smoke at `1fa786e32371ce39666bdb67cd23aaa4fdc8cb58`.
- Jenkins build #4 was automatically triggered by an SCM change at the same `1fa786e` SHA. Coverage and JUnit were archived and the image passed HTTP smoke. Trivy executed and failed the security gate with five high Debian package findings and two high Python tool metadata findings. No registry publish or deployment was part of this lab run.
- Ansible's local Compose play ran with the explicit inventory. Readiness returned HTTP 200. Recap: ok=5, changed=1, unreachable=0, failed=0, skipped=1. Terraform initialized, validated and applied a saved no-op plan using the existing locally provisioned kind resource and returned context `kind-modelwatch-lab`.
- The [phase ledger](../study/phases.md) records status by rubric item. The public release is recorded in the final section.

## Hosted CI and security follow-up

- The completed [GitHub Actions run 46277670863](https://github.com/pyrosensei/Capstone_Devops/actions/runs/46277670863) verified lint, JavaScript syntax, tests and Docker HTTP smoke at `c522836`. Chromium verified the final layout and updated the desktop/mobile browser captures. It exercised both valid upload modes, invalid CSV, all scenarios, inference, reset, and authorized policy creation, update, use, and deletion.
- Trivy's patched runtime preview scan exited 0 with zero fixable HIGH/CRITICAL findings under that scan policy. The preview image ID was `sha256:92b3e0a05f2052a76189de07dfb7566eccd8c4f9ad929ddbc1527b26039b7c19`. Runtime package remediation landed in `2434b69`. This standalone scan is distinct from a successful SCM-triggered Jenkins build.
- `promtool check rules` validated all three new SignalTrace alerts. The local review did not execute live alert firing.
- The optional Codespace was provisioned on the approved four-core machine. Its builds hit a disk-space error, then an unrelated Yarn signing-key error. After rebuilding with fixes for both, the GitHub CLI SSH server still failed to start. No DevOps phase was credited to that Codespace. GitHub confirmed `Shutdown` at 23:38 IST on 2026-11-29.
- The public standard-runner [migration commit check](https://github.com/pyrosensei/Capstone_Devops/actions/runs/46290400939) passed at `5e4ff16`. Both `kubectl kustomize kubernetes/base` and `kubectl kustomize gitops/overlays/lab` rendered successfully and produced identical resources for the baseline tag. This confirms render-time compatibility, separate from live Argo reconciliation.


## Final GitHub Actions evidence

All five jobs in [run 46294884989](https://github.com/pyrosensei/Capstone_Devops/actions/runs/46294884989) passed at application checkout `35c8e77a9d916774ead16f1f8ffaafa6b550d404`. The job summaries and downloadable artifacts preserve the run logs.

| Check | Verified result |
| --- | --- |
| [Jenkins SCM and pipeline](https://github.com/pyrosensei/Capstone_Devops/actions/runs/46294884989/job/141446490674) | Unauthenticated access returned HTTP 403. The seed succeeded. A real commit push to the private Git fixture triggered build #2 with cause “Started by an SCM change,” checkout `fa2b6e28972df925510a5031e62a1054b12e582b`, 16 passing tests and 95.71% statement coverage. Docker smoke and Trivy passed. Evidence includes JUnit, coverage XML and console logs. |
| [Terraform, Ansible and Kubernetes](https://github.com/pyrosensei/Capstone_Devops/actions/runs/46294884989/job/141446490468) | Terraform applied one resource and produced `kind-modelwatch-lab`. Ansible deployed a ready workload using a Bound PVC. The observer could list pods and was denied deletion. Scaling and rolling update served `c522836`; rollback restored `35c8e77`. Blue/green switched to candidate and returned to baseline. The canary Service served 54 baseline and 26 candidate responses. Kubernetes Fluentd captured the real reset request. |
| [Argo CD GitOps reconciliation](https://github.com/pyrosensei/Capstone_Devops/actions/runs/46294884989/job/141446490741) | The scoped AppProject reached `Synced` and `Healthy` at `35c8e77`. A second commit `a44f5b40531b3fc9990ba5c25e700c4980e80612` changed the image tag in the private Git fixture. Argo CD reached `Synced` and `Healthy` at the new Git revision, and the live API reported candidate source `c522836`. |
| [Compose, monitoring and logging](https://github.com/pyrosensei/Capstone_Devops/actions/runs/46294884989/job/141446490841) | Real Ansible deployment had zero failed tasks. The non-root API served its full HTTP smoke. The workload sent 74 successful scores and seven intentional 422s. Prometheus scraped the app and loaded all three alert rules. Grafana returned the provisioned eight-panel dashboard. Compose Fluentd delivered an API reset event. The unauthenticated metrics endpoint returned HTTP 401. |
| [SonarQube analysis](https://github.com/pyrosensei/Capstone_Devops/actions/runs/46294884989/job/141446490825) | SonarQube analyzed the Python source and imported coverage. The analysis completed successfully and its quality gate returned `OK`. |

The Jenkins and GitOps fixtures were private to their runners. The public release used the application image directly, not those fixtures. Optional Jenkins registry publishing and the separate release stage were not exercised by this matrix.

## Local development restart

On 2026-11-30, the WSL checkout fast-forward check confirmed it was current with `origin/feat/modelwatch` at `35c8e77`. SignalTrace trained its model and started natively on `http://127.0.0.1:8085` using Python 3.11. Ruff passed, pytest reported 16 passing tests at 96% statement coverage, and the HTTP smoke verified prediction, three scenarios, CSV, reset, and readiness. Both the Linux and Windows clients reached the readiness endpoint. Docker Desktop was off during this native run.

## Public release on Render

On 2026-11-30 the owner authorized the release. The existing `render.yaml` Blueprint was connected from `pyrosensei/Capstone_Devops`, branch `feat/modelwatch`, as the free Docker web service `modelwatch-capstone`. Its public URL is <https://modelwatch-capstone.onrender.com>. The initial Blueprint sync deployed `35c8e77`. Follow-up CI runs [46298542949](https://github.com/pyrosensei/Capstone_Devops/actions/runs/46298542949) at `e6ce980`, [46298570596](https://github.com/pyrosensei/Capstone_Devops/actions/runs/46298570596) at `dfa4748`, [46299942116](https://github.com/pyrosensei/Capstone_Devops/actions/runs/46299942116) at `b04bd42` and [46300388479](https://github.com/pyrosensei/Capstone_Devops/actions/runs/46300388479) at `c4d575b` all passed. The connected public repository did not deliver an automatic webhook deploy, so each later build was started with Render's **Deploy latest commit** action. These are recorded as manual triggers in the Render deploy history. `APP_REVISION=c4d575b85ed6ab11fe59e341caa7f4c6333f71ae` was then set in the service environment so `/health/ready` reports the exact deployed SHA; the runtime check prefers `APP_REVISION`, then `RENDER_GIT_COMMIT`, then `local`.

Independent verification from a separate client:

- `GET /health/ready` returned `status: ready`, version `fraud-logit-1` and revision `c4d575b85ed6ab11fe59e341caa7f4c6333f71ae`, matching the live Render deploy. Later documentation-only commits do not change the served application code.
- `python scripts/smoke.py --base-url https://modelwatch-capstone.onrender.com` passed prediction, all three scenarios, CSV analysis, reset and readiness. Healthy had no drift (F1 .3514), input drift flagged amount and frequency (F1 .8684), and degradation had no input drift with F1 0.
- `python scripts/browser_demo.py --url https://modelwatch-capstone.onrender.com` passed on Edge without operator credentials: all navigation views, sample downloads, labeled and unlabeled CSV, invalid CSV rejection, reset, single inference, no page/console errors and the 390 px mobile layout. Saved drift policies were skipped because `POLICY_DB` and `OPERATOR_PASSWORD` are intentionally unset on the public service.
- A final [designs.here](https://designs.here/) pass adapted only free elements: the Dithered wave blue gradient and dissolving dot tide in the hero, the same dot motif under the topbar and in the rail, a spotlight metric tile, subtle colour accents on the three scenario cards, and the Button design's slight press feedback. The Toggle and Eclipse designs had no useful role here, and the Pro Card stack was not copied. Desktop and mobile browser regression passed after the change.

The free instance can spin down after inactivity and may take about a minute to wake. Jenkins, Grafana, metrics tokens and SQLite operator policies stay private to the lab.
