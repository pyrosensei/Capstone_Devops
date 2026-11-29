# SignalTrace technical handoff

SignalTrace is the product display name of the former ModelWatch implementation. The active checkout is `C:/Users/sweta/Desktop/ModelWatch` on `feat/modelwatch` in `pyrosensei/Capstone_Devops`. The `modelwatch` Python package, API routes, service names and metrics labels carry forward. Commit as Swetank Pritam. DevPlane was preserved on `backup/devplane` at `1d51fd8`; the older workspace is separate.

## Application

FastAPI loads the trusted Joblib artifact at startup. The bundle holds a StandardScaler + logistic regression model, a 2,000-row held-out comparison baseline, and metrics. Browser views call the same-origin API. Individual inference, three demo scenarios, CSV upload, optional SQLite operator policies, reset and system monitoring are live. Four feature comparisons plus score distribution use KS with default alpha .01, minimum gap .10 and 30 rows. Performance requires labels and a 15-point F1 decrease alerts only with at least ten examples of each class.

The held-out accuracy was 92.4%, recall 16.55%, F1 24.0%, AUC .8235. Healthy F1 .3514 (no drift); shifted F1 .8684 (amount and transaction frequency plus score signal); degraded F1 0 (no input signal). See `docs/evidence/demo-results.json`. The public release is described in the final section.

## Run and verify

Use Python 3.11 and `pip install -r requirements.lock -r requirements-dev.txt`. Run `python -m modelwatch.model`, then `pytest --cov=modelwatch`, `docker compose up --build --wait api` and `python scripts/smoke.py`. On Windows, Playwright uses Edge; install Chromium when running from Linux. Start the lab with a private `OPERATOR_PASSWORD` (16+ characters) and `POLICY_DB`, then run `python scripts/browser_demo.py --url http://127.0.0.1:8085 --password-file /path/to/private-file --screenshot docs/evidence`.

See `docs/evidence/verification.md` and `docs/study/phases.md` for evidence and what still needs proof. Local model/UI changes are separate from public deployment. PDF source is in `docs/study/`. Rebuild with ReportLab, Pillow and Pygments: `python scripts/report.py --revision 755f638`. The revision pins source excerpts independently of documentation commits.

## Known operational constraints

Windows-mounted WSL worktrees can make Ansible ignore implicitly loaded config. Set `ANSIBLE_CONFIG=$PWD/ansible/ansible.cfg` and pass `-i ansible/inventory.ini`. Docker Desktop may require a private config without the broken Windows credential helper. Run browser, Jenkins, Kubernetes and heavy scanners sequentially if RAM is short. SCM run #4 at `1fa786e` reached the real Trivy gate after passing smoke. Its failure was seven high findings in OS/embedded packaging tools. Do not confuse a runner network failure, an earlier DevPlane run, or configured manifests with proof of ModelWatch operation.

## Remote DevOps verification

Codespaces was abandoned at the owner's request. GitHub reported the 4-core lab in `Shutdown` on 2026-11-29 at 23:38 IST. Its startup failures and the stopped state are recorded in `docs/evidence/verification.md`.

The active verification path is `.github/workflows/devops-verification.yml`. The five jobs run independently on GitHub-hosted Linux runners. They upload evidence under the `devops-*` artifact names. Scripts live in `scripts/devops/`. The Jenkins and Argo CD checks use isolated Git remotes and authenticated or read-only local endpoints. The normal application CI remains a separate check. The public release uses the application image directly, not those runner-private fixtures.


## Verified checkpoint and local development

All five required hosted verification jobs completed successfully in run `46294884989` for `35c8e77`. The evidence log records the exact Jenkins SCM cause and fixture revision, Kubernetes served image revisions and traffic counts, Argo CD Git and application revisions, and the observability and SonarQube results. Downloaded artifacts are cached locally under `/home/pyro/signaltrace-lab/actions/46294884989`.

The owner moved active development back to the local WSL checkout. Run the app at `http://127.0.0.1:8085` with `scripts/run-local.sh`. The local interpreter is `~/.local/state/signaltrace-local/venv/bin/python`. Activate that environment before running the script. For the local operator demo, set `POLICY_DB=~/.local/state/signaltrace-local/policies.sqlite` and load `OPERATOR_PASSWORD` from the private `operator-password` file in the same directory. Docker Desktop is needed only for container exercises. The historical Actions evidence remains available.

## Public release

Render deployed the repository Blueprint from `feat/modelwatch` as the free Docker web service `modelwatch-capstone`. The public URL is <https://modelwatch-capstone.onrender.com>. Readiness, the HTTP smoke, all three demo scenarios, labeled and unlabeled CSV uploads, invalid CSV rejection, reset, single inference and the desktop/mobile browser walkthrough passed from an independent client. The free instance may spin down with inactivity and take about a minute to wake. `POLICY_DB` and `OPERATOR_PASSWORD` are deliberately unset there, so saved drift policies are a local-lab feature. The live revision is reported through `APP_REVISION` because the runtime did not expose `RENDER_GIT_COMMIT`. The exact deployed SHA `c4d575b85ed6ab11fe59e341caa7f4c6333f71ae` and verification date are recorded in `docs/evidence/verification.md`. The UI incorporates a restrained designs.here pass: the free Dithered wave background and dot motif, a spotlight metric tile, coloured scenario accents and the free Button press feedback. No Pro code was copied and no functional routes changed.
