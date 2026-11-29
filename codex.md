# ModelWatch handoff

ModelWatch replaces DevPlane on the ModelWatch branch of Capstone_Devops. The original dirty workspace was preserved. The genuine DevPlane main is archived on GitHub as `backup/devplane` at `1d51fd8`. Active worktree: `C:/Users/sweta/Desktop/ModelWatch`. Publish commits as Swetank Pritam.

## Architecture

Browser → FastAPI → validation → trained scikit-learn pipeline → KS and labeled metrics → JSON report. No queue or Redis. Optional SQLite stores operator policies. Batch records stay in memory. Reset clears the current view and preserves process-wide metrics.

`modelwatch/model.py` trains from seeded synthetic transactions and saves a trusted joblib bundle. `analysis.py` validates bounded CSV and calculates drift and performance. `api.py` serves the browser, model and metrics. `policies.py` controls optional policy CRUD. The MIT reference revision and notice are documented in README.

## Reproduction

Python 3.11, `pip install -r requirements.lock -r requirements-dev.txt`, `python -m modelwatch.model`, `pytest --cov=modelwatch`. Use `docker compose up --build --wait api` and `python scripts/smoke.py`. Run `scripts/browser_demo.py` after installing Playwright Chromium. See the lab guide and evidence for live execution status.

## Previous failures to avoid

Keep the app single-process for per-process metrics unless a multiprocess collector is configured. Keep Docker Desktop’s Linux daemon running and use an isolated Docker client config if the Windows credential helper fails in WSL. Verify browser runtime libraries before Playwright. The university PDF requires real Jenkins automatic execution and Kubernetes rollout/undo, plus SonarQube and centralized Fluentd or ELK evidence. Inherited DevPlane evidence does not verify ModelWatch. Public Render remains dependent on authenticated provider access.

## Local completion checkpoint

Public deployment is paused. Browser, Docker HTTP smoke, 16 tests at 96% coverage, Prometheus traffic, Docker Fluentd logs, pip-audit and GitHub Actions passed. The app can also run directly on loopback with `scripts/run-local.sh`. See `docs/evidence/verification.md` for exact revisions and the remaining Jenkins, Kubernetes and GitOps verification gaps. The PDF can be generated with `python scripts/report.py` after installing ReportLab and Pillow.
