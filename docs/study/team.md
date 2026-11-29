# SignalTrace team study plan
## Everyone’s first pass

Start with the instructor demo before reading code. In 30 seconds explain that SignalTrace checks whether a deployed fraud model sees different transactions, gives different scores, or misses more known cases. Then learn three terms before opening the handbook. A feature describes the transaction. A label describes its actual outcome. Inference scores features with an already trained model. Use a 390-pixel browser window as well as desktop so everyone can help run the demo from either.

Each person must complete the same five checks. In Demo Lab run Healthy, Data Drift, Performance Drop, then upload the sample with and without the outcome column and reset. In Live Prediction score one transaction. Open browser DevTools Network and connect one request to its FastAPI function. Calculate held-out recall by hand from 24/145 and explain why 92.4% accuracy is weak evidence. In the handbook verification ledger, identify one completed and one unverified phase as of the recorded revision. Say what evidence each claim relies on.

@diagram How to learn this project|Run the demo|Explain one result|Trace one code path|Read its test|Teach a teammate
@shot signaltrace-overview.png|The seven workspace views cover the user-facing workflows team members should rehearse.
@results

## Responsibility and backup coverage

| Member | Primary explanation | Secondary coverage and handoff |
| 1 | Overall architecture, integration and demo | Own verification ledger and GitOps narrative; Member 6 runs cluster commands |
| 2 | Dataset, training, inference and evaluation | Own reproducible image artifact in partnership with Member 5 |
| 3 | Statistics, scenarios and evidence interpretation | Own observability and centralized logging; Member 6 helps cluster collection |
| 4 | API, browser, SQLite and operator security | Own validation/auth tests and operator demo; Member 5 owns pipeline scanners |
| 5 | Git, Jenkins, GitHub Actions, Docker, automated tests | Supply-chain scanning and record CI SHA; Member 2 explains training in Docker |
| 6 | Kubernetes, Terraform, Ansible and deployment strategy | RBAC and actual Argo sync; Members 1, 3 and 4 share evidence and explanation |

The assignment’s official roster limit is two. This six-person map is a study arrangement. Use the rubric when completing the cover page and submission roster.

## Member 1 · Architecture and live demonstration

Read README.md, TECHNICAL_REPORT.md, scripts/smoke.py, scripts/browser_demo.py, modelwatch/api.py, docs/evidence/verification.md and gitops/argocd/application.yaml. Trace index → api("/api/reference") → demo → report → analyze → render. Identify what lives in the browser, the Joblib bundle, SQLite and process metrics. Show healthy, drift, degradation, unlabeled and reset in under three minutes. Keep the exact revision and screenshot handy for a fallback if a local tool stalls.

Exercise: run docker compose up --build --wait api and python scripts/smoke.py in the prepared lab, then narrate the API/UI flow without reading. Read git log -5 --oneline to reconcile evidence. Pair with Member 6 on GitOps: point to source repo, branch, path, sync revision and readiness.

Viva prompts: What problem survives a perfectly healthy server? Why did labeled quality get better in the shifted batch? Cross-topic: How do you prove a Git-driven live change? Self-check: I can show all major user workflows, distinguish model version and Git revision, identify known gaps from evidence, and cover a stalled demo calmly.

## Member 2 · Machine learning and reproducibility

Read modelwatch/model.py (LIMITS, transactions, evaluate, train), modelwatch/api.py (lifespan, predict), modelwatch/analysis.py (analyze), requirements.lock, Dockerfile and tests/test_modelwatch.py. Learn generator seeds, target generation, stratification, preprocessing fit, log-odds, sigmoid, class ordering, threshold and metrics. Explain why 92.4% accuracy can be weaker than a majority baseline.

Exercise: python -m modelwatch.model --output /tmp/team-fraud.joblib. Compare its printout with docs/evidence/demo-results.json and manually compute precision, recall and F1 from actual counts. Print classifier classes and predict_proba output for one named DataFrame row. Pair with Member 5 to name the two Docker stages and point to the COPY that packages the bundle.

Viva prompts: Why LogisticRegression? Does a 70% model score establish 70% real-world fraud incidence? Cross-topic: How could different package versions change reproducibility? Self-check: I can explain leakage, read a confusion matrix and distinguish changing the threshold from retraining or rolling back.

## Member 3 · Statistics and observability

Read modelwatch/analysis.py (compare/analyze), modelwatch/model.py (SCENARIOS/transactions), scripts/traffic.py, load_test/locustfile.py, monitoring/prometheus.yml, monitoring/grafana/dashboards/modelwatch.json and logging/fluentd/. Explain CDFs, D, p-value, Bonferroni-style alpha, effect and row gates, quantile bins, labeled degradation and why F1 can rise when drift flags.

Exercise: calculate KS D for [1,2,3] vs [1,4,5]. Run the demo and read actual amount and prediction status from JSON. Run scripts/traffic.py against the lab then query up and the 422 counter in Prometheus. Search the Fluentd collector for a new event by route/status. Pair with Member 6 for Kubernetes collector responsibilities.

Viva prompts: What if raw features change but their joint relationship remains useful? Is a p-value a probability the alert is true? Cross-topic: Why is Prometheus drift-event frequency different from a statistical drift test? Self-check: I can describe false positives, produce a difference explanation without conflating drift and quality, and show a matching metric and log.

## Member 4 · API, frontend, policies and security

Read modelwatch/api.py, modelwatch/policies.py (connect, operator_password, seal, operator, login and CRUD), modelwatch/static/{index.html,style.css,app.js}, tests/test_modelwatch.py and scripts/browser_demo.py. Know strict JSON, raw CSV, MIME/body/row checks, HTTP status codes, SQLite transaction scope, bearer expiry, runtime state, focus and responsive layout. Check how app.js uses textContent, how it displays missing labeled metrics and how only authorized writes can pass.

Exercise: download /api/sample/healthy, submit with curl -H 'Content-Type: text/csv' --data-binary @sample.csv to /api/batch. Remove a required header and inspect 422. Using a private prepared lab password, sign in, create a policy, change alpha, apply it, delete it. Run python scripts/browser_demo.py with --password-file and the local URL.

Viva prompts: What does 415 mean versus 422? Where is the token stored? Cross-topic: Will a pod restart clear policies, browser report or server counters? Self-check: I can show a 401 write, a correct upload, the code behind an interactive histogram, and the distinction between authentication and authorization.

## Member 5 · Git, CI, Docker and verification

Read Jenkinsfile, jenkins/Dockerfile, .github/workflows/ci.yml, Dockerfile, docker-compose.yml, tests/test_modelwatch.py, scripts/smoke.py, docs/branch-strategy.md and docs/jenkins-setup.md. Trace checkout, dependency cache, Ruff, pytest, artifacts, SonarQube, build, smoke, Trivy and conditional release. Compare Jenkins SCM polling with Actions push events. Explain the risk of a mounted Docker socket in the private lab.

Exercise: git log --oneline --graph --all, then git show a verified source commit. Run ruff check modelwatch tests scripts, pytest --cov=modelwatch, and Docker HTTP smoke. Inspect the last Jenkins causes and a hosted Actions run for the matching SHA. Run docker inspect modelwatch-api-1 --format '{{.Config.User}}'. A Sonar or Trivy finding remains visible in phase evidence.

Viva prompts: What is a build layer? Which cause proves a push-triggered Jenkins run? Cross-topic: How does APP_REVISION differ from fraud-logit-1? Self-check: I can explain what passing CI verifies, why registry/deployment stages may skip, and what the exit codes of the scanner mean.

## Member 6 · Environment and rollout

Read terraform/{main.tf,variables.tf,outputs.tf}, terraform/modules/kind_cluster/main.tf, ansible/playbooks/{site.yml,k8s-deploy.yml}, kubernetes/base/, kubernetes/strategies/, scripts/strategy-demo.sh and gitops/argocd/application.yaml. Explain control plane, probes, Service selectors, ConfigMap/Secret/PVC, namespace RBAC, scaling, candidate images and declarative changes. Let Member 3 present monitoring/logging, Member 4 present app security and Member 1 narrate GitOps evidence.

Exercise: terraform -chdir=terraform validate, then inspect a saved plan and output. In the authorized lab run kubectl --context kind-modelwatch-lab -n modelwatch get deploy,pods,svc,pvc; confirm blue/green revisions and RBAC. Run the strategy script only with the documented preloaded images. Compare Argo sync revision and health to the recorded Git change.

Viva prompts: What if readiness fails while liveness passes? Is a 3:1 replica ratio guaranteed traffic weighting? Cross-topic: Why does Terraform not replace Ansible or Argo CD? Self-check: I can explain what changes on rollback, how to identify evidence of actual traffic routing, and how to recover when an image or context is wrong.

## Rehearsal schedules

| Time available | Order and work |
| Two hours | 00:00–00:20 everyone runs three scenarios; 00:20–00:40 teach ML and drift using actual numbers; 00:40–01:10 specialists inspect assigned files/commands; 01:10–01:30 pairs teach one workflow; 01:30–01:45 live demo and fallback; 01:45–02:00 mixed questions and evidence check. |
| Six hours | Hour 1 demo + foundational roadmap. Hour 2 ML, statistics and example worksheet. Hour 3 API, auth and storage hands-on. Hour 4 CI, Docker, Terraform and Ansible evidence in pairs. Hour 5 Kubernetes, strategies, observability and GitOps evidence. Hour 6 timed presentation, individual troubleshooting and revision. |
| One full day | 09:00–10:00 common walkthrough; 10:00–11:15 foundations/metrics; 11:15–12:30 per-person code trace; 13:15–14:30 isolated lab operations; 14:30–15:30 evidence review and backup pairing; 15:45–16:45 two complete dry runs; 16:45–17:30 counterquestions and corrections. |

Start weaker learners with UI and four handwritten definitions, then pair 1↔4 for request traces, 2↔3 for metrics/statistics and 5↔6 for delivery. Rotate ownership once. Every person should independently demo at least one scenario and name one limitation. A person who can explain the response from memory without reading can move to troubleshooting; a person who cannot should rerun and narrate each step with a partner.

## Readiness checklist

- I can explain the purpose in one sentence to someone outside computing.
- I can name the four inputs, the optional fraud label and the 35% cutoff.
- I can show where known outcomes disappear in an unlabeled upload.
- I can explain why the drift demo has a better F1 and why the degradation demo has no input shift.
- I can trace one browser request to a Python function and test.
- I can show one concrete output for my speciality and know the underlying commit.
- I can answer a cross-topic question and refer to the handbook source anchors.
- I can state which live steps I can run in the available environment.

## Shared command sheet

Run the first block inside the prepared project virtual environment. Compare each output with the relevant file or result in the handbook. Cluster commands are for the named local lab context.

```bash
git status -sb
python -m modelwatch.model --output /tmp/team-fraud.joblib
python -m pytest --cov=modelwatch
docker compose up --build --wait api
python scripts/smoke.py
kubectl --context kind-modelwatch-lab -n modelwatch get pods,svc,pvc
terraform -chdir=terraform validate
```
