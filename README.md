# SignalTrace

SignalTrace monitors a real fraud-risk model trained on synthetic transactions. The browser can score one transaction, run three deterministic monitoring scenarios, or upload a CSV for genuine predictions and comparisons. The public demo architecture is stateless. A local lab can enable a SQLite database for operator-managed drift policies.

## Run the demo

```sh
docker compose up --build --wait api
```

Open <http://127.0.0.1:8085>. In the **Demo Lab**, run Healthy data, Data drift, then Performance drop. Download an example CSV and upload it. Use **Reset view** to restore the baseline. See [the walkthrough](docs/demo.md).

Without Docker, use Python 3.11 from the repository root.

```sh
python -m pip install -r requirements.lock -r requirements-dev.txt
python -m modelwatch.model
python -m uvicorn modelwatch.api:app --host 127.0.0.1 --port 8085
```

## Upload and evaluation

Send UTF-8 CSV as `text/csv` to `POST /api/batch` with `amount,transactions_24h,account_age_days,distance_km`, plus optional `is_fraud` values of 0 or 1. Maximum 1 MB and 5,000 rows. `/docs` shows the individual prediction, scenarios, samples, reset, policy and health APIs. Uploaded batches are processed in memory and cleared from the view by reset. Aggregate counters persist for the life of the process.

The two-sample KS statistic reports the maximum gap between cumulative distributions. The default warning needs p < 0.01 (0.05 divided across four features and prediction scores), KS ≥ 0.10 and at least 30 rows. Ties in integer-valued features make asymptotic p-values approximate. F1 degradation compares labeled batches against held-out F1 with a 15-point threshold and at least ten observations in each class. This is a descriptive guardrail. Data drift and changes in prediction scores alone cannot establish lower accuracy or concept drift.

## Test and run the lab

```sh
ruff check modelwatch tests scripts/smoke.py scripts/browser_demo.py
pytest --cov=modelwatch
python scripts/smoke.py
python -m pip install playwright
playwright install chromium
python scripts/browser_demo.py
```

[Infrastructure commands and validation](docs/lab.md) · [Technical report](TECHNICAL_REPORT.md) · [Living handoff](codex.md)
## Study and submission PDFs

- [Complete Technical Study Handbook](docs/SignalTrace%20Complete%20Technical%20Study%20Handbook.pdf)
- [Six-member Team Study Plan](docs/SignalTrace%20Team%20Study%20Plan.pdf)
- [Technical Questions and Answers](docs/SignalTrace%20Technical%20Questions%20and%20Answers.pdf)
- [University Capstone Report and Viva](docs/SignalTrace%20Capstone%20Report%20and%20Viva.pdf)

Rebuild the PDFs with ReportLab, Pillow and Pygments installed and run `python scripts/report.py --revision 755f638`. Source text lives in [docs/study](docs/study).

## Attribution

[Jeremy Jordan’s ml-monitoring](https://github.com/jeremyjordan/ml-monitoring) at `7cf0f336bd4cbbfd6587fd24edb84ff84620c26b` informed the FastAPI model-serving structure and supplied the Grafana dashboard, Locust workload and ServiceMonitor starting points. We changed the task, model, features, dashboard panels, PromQL and load-test inputs. The MIT notice is preserved in [docs/LICENSE-ml-monitoring](docs/LICENSE-ml-monitoring). SignalTrace adds synthetic data generation, fraud classification and held-out evaluation, statistical drift, labeled performance checks, CSV validation, operator policies, the browser and infrastructure workflows. The original dashboard screenshots, wine model weights, templates and data are absent from SignalTrace. The frontend takes cues from the gallery’s dark dashboard rail, grouped controls, status dots, and readable fields. The complete Dashboard Sidebar is offered as Pro. SignalTrace uses its own HTML, CSS and JS and genuine monitoring data. [Design gallery](https://designs.here/designs/) · [Gallery license](https://designs.here/licence/)

## DevOps verification

The [DevOps workflow](.github/workflows/devops-verification.yml) runs five independent jobs on GitHub-hosted runners. It exercises Jenkins SCM polling, Kubernetes deployment and rollback, Argo CD reconciliation, Compose observability, and SonarQube. The workflow run links and verification results are in [the evidence log](docs/evidence/verification.md). Public deployment remains paused.
