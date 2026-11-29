# SignalTrace technical handoff

SignalTrace is the product display name of the former ModelWatch implementation. The active checkout is `C:/Users/sweta/Desktop/ModelWatch` on `feat/modelwatch` in `pyrosensei/Capstone_Devops`. The `modelwatch` Python package, API routes, service names and metrics labels carry forward. Commit as Swetank Pritam. DevPlane was preserved on `backup/devplane` at `1d51fd8`; the older workspace is separate.

## Application

FastAPI loads the trusted Joblib artifact at startup. The bundle holds a StandardScaler + logistic regression model, a 2,000-row held-out comparison baseline, and metrics. Browser views call the same-origin API. Individual inference, three demo scenarios, CSV upload, optional SQLite operator policies, reset and system monitoring are live. Four feature comparisons plus score distribution use KS with default alpha .01, minimum gap .10 and 30 rows. Performance requires labels and a 15-point F1 decrease alerts only with at least ten examples of each class.

The held-out accuracy was 92.4%, recall 16.55%, F1 24.0%, AUC .8235. Healthy F1 .3514 (no drift); shifted F1 .8684 (amount and transaction frequency plus score signal); degraded F1 0 (no input signal). See `docs/evidence/demo-results.json`. No public deployment at the owner's request.

## Run and verify

Use Python 3.11 and `pip install -r requirements.lock -r requirements-dev.txt`. Run `python -m modelwatch.model`, then `pytest --cov=modelwatch`, `docker compose up --build --wait api` and `python scripts/smoke.py`. On Windows, Playwright uses Edge; install Chromium when running from Linux. Start the lab with a private `OPERATOR_PASSWORD` (16+ characters) and `POLICY_DB`, then run `python scripts/browser_demo.py --url http://127.0.0.1:8085 --password-file /path/to/private-file --screenshot docs/evidence`.

See `docs/evidence/verification.md` and `docs/study/phases.md` for evidence and what still needs proof. Local model/UI changes are separate from public deployment. PDF source is in `docs/study/`. Rebuild with ReportLab, Pillow and Pygments: `python scripts/report.py --revision 755f638`. The revision pins source excerpts independently of documentation commits.

## Known operational constraints

Windows-mounted WSL worktrees can make Ansible ignore implicitly loaded config. Set `ANSIBLE_CONFIG=$PWD/ansible/ansible.cfg` and pass `-i ansible/inventory.ini`. Docker Desktop may require a private config without the broken Windows credential helper. Run browser, Jenkins, Kubernetes and heavy scanners sequentially if RAM is short. SCM run #4 at `1fa786e` reached the real Trivy gate after passing smoke. Its failure was seven high findings in OS/embedded packaging tools. Do not confuse a runner network failure, an earlier DevPlane run, or configured manifests with proof of ModelWatch operation.

## Remote lab migration

Run resource-intensive phases from a private Codespace with the [Codespaces lab guide](docs/codespaces-lab.md). The active branch and local checkout are preserved. GitHub Actions on standard hosted runners continues to check Docker and application changes. CLI device authorization added the `codespace` scope. The list is empty. The repository offers `standardLinux32gb` (4 cores, 16 GB RAM, 32 GB disk) and `basicLinux32gb` (2 cores, 8 GB RAM). The paid-use stop and included usage are pending account confirmation. No Codespace was started at this checkpoint. The local Docker Desktop engine was off when checked. Keep the public site paused and keep remote infrastructure ports private.
