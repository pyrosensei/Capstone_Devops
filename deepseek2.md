# DeepSeek handoff for SignalTrace

Start in C:/Users/sweta/Desktop/ModelWatch (WSL /mnt/c/users/sweta/desktop/ModelWatch), branch feat/modelwatch, remote pyrosensei/Capstone_Devops. The sibling Capstone_Devops checkout is the old DevPlane project. Its backup branch is backup/devplane at 1d51fd8. Preserve history and use the configured author Swetank Pritam. Check git status -sb before pulling or changing anything. The starting local evidence commit is 44c31ba on top of hosted verification revision 35c8e77. Keep user changes. Work locally and keep Codespaces stopped.

## What the team is presenting

SignalTrace serves a trained fraud classifier and compares incoming transaction batches to historical synthetic transactions. An online API can remain healthy while the classifier misses fraud. Show this by running Healthy, Input drift, then Degraded in Demo Lab. Input drift changes the amount and transaction frequency and actually improves F1 on that batch. Degraded changes the labeling relationship and F1 drops to zero even though the input checks stay quiet. Upload a CSV without labels to show that performance is unknown. Reset before the next presenter. All predictions, distributions and warnings come from Python.

Read modelwatch/model.py for seeded synthetic generation, training and the saved scaler/logistic regression bundle. Read analysis.py for KS tests, thresholds, score comparisons and labeled evaluation. Read api.py for HTTP contracts, readiness and metrics, policies.py for SQLite policies and operator access, static/ for the same-origin browser UI. The reference is Jeremy Jordan's MIT-licensed ml-monitoring. Keep docs/LICENSE-ml-monitoring. Held-out accuracy .924, recall .1655, F1 .24 and AUC .8235. docs/evidence/demo-results.json has the measured scenario outputs. This model is an educational exercise.

## Restart and verify locally

Use Python 3.11. The existing WSL environment and operator files are under ~/.local/state/signaltrace-local. In the active repo:

    source ~/.local/state/signaltrace-local/venv/bin/activate
    export MODELWATCH_PORT=8085
    export POLICY_DB="$HOME/.local/state/signaltrace-local/policies.sqlite"
    export OPERATOR_PASSWORD="$(cat "$HOME/.local/state/signaltrace-local/operator-password")"
    export APP_REVISION="$(git rev-parse HEAD)"
    bash scripts/run-local.sh

Check http://127.0.0.1:8085/health/ready before launching another process. In a second activated shell run pytest --cov=modelwatch, python scripts/smoke.py --help and python scripts/browser_demo.py --help. Browser automation requires Playwright with Chromium on Linux or Edge on Windows. Keep login files and tokens private. For a fresh environment install requirements.lock and requirements-dev.txt and run python -m modelwatch.model. Docker alternative: docker compose up --build --wait api. Use the native server for presentation on the 8 GB workstation. Run heavy labs separately.

## Evidence and limitations

Start with docs/evidence/verification.md and the [five-job run](https://github.com/pyrosensei/Capstone_Devops/actions/runs/46294884989). Raw logs were downloaded into /home/pyro/signaltrace-lab/actions/46294884989. Sixteen application tests passed at approximately 96% coverage. Jenkins build #2 was automatically triggered by SCM polling a real push to a runner-private Git fixture. Docker smoke and Trivy passed. Terraform applied a Kind cluster, Ansible deployed, Kubernetes rolled forward and back, blue-green switched services and canary traffic reached both revisions (54/26). Argo CD reached Synced/Healthy following an actual Git change in its isolated remote. Compose traffic reached Prometheus, Grafana and Fluentd and SonarQube's gate passed. See the ledger for revision IDs. Hosted checks prove those specific runs. The public Render release and its independent browser smoke are recorded at the end of the evidence log. Public webhook delivery and optional registry publishing still lack execution evidence. Avoid repeating the Codespaces recovery experiments. Git archive permissions and the scoped Argo project were already fixed.

## Remaining work and simplest deployment

1. Complete the requested designs.here frontend pass and real desktop/mobile browser regression. Keep existing API routes, charts, uploads, authentication and policies intact. Update screenshots and codex.md. Check the latest entry below before repeating work.
2. Review local commits, push the intended feature branch when the owner resumes synchronization, and verify the exact remote SHA. Existing PDFs in docs/ describe their source snapshot. Refresh the submission screenshots if the final submission must match this UI.
3. Public release is complete. Render deployed the existing render.yaml Docker Blueprint from branch feat/modelwatch as the free web service `modelwatch-capstone` at https://modelwatch-capstone.onrender.com, live at SHA c4d575b85ed6ab11fe59e341caa7f4c6333f71ae. Do not recreate it or change the paid plan. The health check is /health/ready and reports the exact SHA through APP_REVISION, which was set in the Render environment because RENDER_GIT_COMMIT was not exposed at runtime. The UI uses a restrained designs.here pass (free Dithered wave background and dots, spotlight tile, scenario accents, Button press feedback); do not add Pro designs or more decoration. Operator policies, metrics tokens, Jenkins and Grafana remain private lab features; do not publish their credentials.
4. Independent browser and HTTP verification already passed on the public URL: three scenarios, sample download, labeled and unlabeled CSV, invalid CSV rejection, reset, single inference, and 390 px mobile layout. Record any later release in docs/evidence/verification.md and codex.md with the exact URL, deployed SHA and date. Never claim a deployment based on configuration alone.

For the viva use docs/demo.md and the handbook, team plan, Q&A and submission PDFs in docs/. The university rubric is C:/Users/sweta/Downloads/Capstone Project.pdf. The study group has six members. Check the rubric separately for submission team limits.
