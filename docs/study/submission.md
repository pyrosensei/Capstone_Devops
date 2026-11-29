# SignalTrace capstone
## Problem and working demonstration

A transaction can receive an HTTP 200 response from an online fraud model and still be classified incorrectly. SignalTrace separates three questions: whether transactions have changed, whether scores have changed and whether the model still catches known fraud. A fraud analyst or ML engineer uses the result to investigate data pipelines, label coverage and model quality.

@diagram Transaction monitoring|Browser form or CSV → FastAPI|Trained logistic model → scores|SciPy drift + labeled measures|Browser distributions and action
@shot signaltrace-overview.png|Actual desktop workspace. The browser reads the active model and threshold from the API.

## Design and implementation

SignalTrace serves a scikit-learn logistic regression pipeline through FastAPI and Uvicorn. NumPy creates synthetic transactions and labels. Randomized stratification holds back 2,000 of 8,000 rows; the scaler and classifier fit only on the remaining 6,000. A Docker builder writes a trusted Joblib artifact, copied into the non-root image. The 35% decision cutoff is inclusive.

analysis.py validates the exact four CSV columns plus optional fraud labels, enforces 1 MB and 5,000 rows, runs vectorized inference and reports data/score drift. Two-sample KS compares held-out and current ECDFs. A signal needs at least 30 rows, p < .01 and D ≥ .10 by default. A separate warning needs F1 down by 15 percentage points and at least ten labels of each class. The browser displays returned statistics in paired histograms, evaluation tables and confusion matrices. FastAPI protects SQLite policy mutation with an expiring bearer; saved thresholds apply to CSV comparisons.

@code modelwatch/analysis.py|49|64|python
@diagram Delivery and telemetry|Git → Jenkins or Actions|Image → Compose or kind|Prometheus and Grafana · Fluentd|Argo reads Git; IaC prepares lab

## Measured model results

Held-out confusion matrix: TN 1824, FP 31, FN 121, TP 24. Accuracy was 92.4%, precision 43.6%, recall 16.6%, F1 24.0% and ROC-AUC 0.8235. A classifier that labels everything normal reaches 92.75% accuracy and zero recall. The model exists to illustrate monitoring. Synthetic data and low standalone recall make it unsuitable for automated fraud decisions.

@results
@shot signaltrace-drift.png|Actual shifted transaction batch. Two features and the score distribution shifted. F1 rose by 62.8 percentage points while accuracy fell. The measurements answer different questions.

## ENSP461 phase implementation and evidence

Each row identifies a runnable phase and its verified status at this document’s cutoff. Steps described for phases awaiting a final capture explain the intended execution.

@evidence

## Presentation script · ten minutes

### 0:00–1:00 · Open with the problem

“Say you run fraud checks for a payment company. A dashboard says our server is up, and all transactions return a score. That tells us requests are being served. It does not tell us how much fraud we are missing. SignalTrace lets us compare new transactions with a held-out reference and see actual prediction quality when verified fraud outcomes are available.”

### 1:00–4:00 · Run the three experiments

“First I’m running the healthy batch. These are 600 fresh synthetic transactions from the same generation rules. The model scores them and finds no input crossing both drift thresholds. In the next batch amounts and transaction counts rise. These two toggles mark the shifted distributions. The darker bars are the current batch. The result is a higher F1 on this shifted batch; you should investigate what changed and check labels before deciding the model got worse.”

“The third batch keeps input sampling familiar but changes the fraud outcome rule. No input is flagged, yet current F1 is zero. The labels show where it misses. That is why we compare the input distribution and the outcomes separately. If I delete the is_fraud column and reupload, the scores stay available and the evaluation cells become unavailable.”

### 4:00–6:15 · Explain the path and the model

“The browser sends the request to FastAPI. Here is the response in the browser and the chart it produces. The Python model was trained offline. It scales the four inputs, combines them into a score, uses sigmoid to produce a probability and flags scores at or above 35 percent. The model missed 121 of the 145 known frauds in the held-out dataset. We report that alongside the attractive-looking accuracy.”

“The drift idea is simple: count how much of each sample is below every value and compare those proportions. The biggest gap is the KS statistic. The warning requires enough rows, a small p-value and a large enough gap.”

### 6:15–8:45 · Delivery and evidence

“Each Git commit has an identity. Here is a build and its SHA. This container bundles the trained artifact and starts as a non-root user. Compose runs the local demo. Terraform manages the local kind setup and Ansible prepares and checks the application. In Kubernetes, readiness controls traffic eligibility. To judge a rollout we ask the service what image revision actually served us. Prometheus counts and measures requests, Grafana queries those measurements, and Fluentd receives structured logs. Argo CD watches declarative configuration in Git. The evidence page shows which commands ran and which need their final capture.”

### 8:45–10:00 · Close and invite questions

“I’ll score one transaction. This mark is our fixed review threshold, not an instruction to block payment. Reset restores the reference screen. The prototype shows a diagnostic workflow: first locate a population change, then get actual outcomes and decide whether quality worsened. We use synthetic data so anyone can reproduce what we showed.”

## Viva quick reference

- Why accuracy with low recall? The normal class dominates. In our holdout only 145 of 2,000 rows are fraud. Recall is 24/145. A majority-only rule can beat the raw accuracy.
- Why fit the scaler inside the pipeline? Holdout means and variances stay unseen until evaluation, and inference uses the training transformation consistently.
- Can F1 improve under input drift? Yes. The shifted batch preserves the original fraud-generation rule while presenting more high-risk cases the classifier flags, even as total accuracy falls here.
- Can a model degrade with familiar inputs? Yes. What predicts fraud can change at the same input values. The degradation batch demonstrates a different synthetic label relationship.
- What does a Kubernetes rollback undo? A previous deployment template/image. It does not retrain weights, undo a data breach or recover policy writes.
- How do you show that Jenkins auto-triggered? Show the SCM change cause, source SHA, build result and artifacts. A manually seeded job does not prove the trigger.
- What if Argo CD says Synced but Degraded? The manifests agree with Git, but the running resource has a health issue such as a missing image. Check the actual readiness response.
- Which code is adapted? The MIT reference informs the serving and monitoring structure, ServiceMonitor and load tests. Fraud data, reporting, policy storage, demonstration and the new UI are this project’s work. See docs/LICENSE-ml-monitoring.

## Run and review before entry

```bash
docker compose up --build --wait api
curl -fsS http://127.0.0.1:8085/health/ready
python scripts/smoke.py
python -m pytest --cov=modelwatch
```

Open the localhost workspace and choose Demo Lab. Run healthy, drift and degradation. Upload an unlabeled sample, then score an individual transaction and reset. Keep the recorded evidence available for a hardware or network interruption. Public deployment is paused; the report uses the local lab URL. The official assignment submission is capped at 20 pages. The handbook and learning material are supplements.

## Engineering challenges and future scope

The most important engineering choice was to keep inference, changes in input distributions and labeled model quality separate. The shifted batch raised F1 and lowered accuracy. A single green/red score would have hidden that result. Reproducible seeds and exact revision identifiers connect each demonstration to its data and application image. Keeping the local pipeline, scanners and cluster in separate verification stages reduced conflicts on the lab workstation.

A production follow-up would use time-split evaluation with representative confirmed outcomes, assess probability calibration and different costs for missed fraud versus false alerts, audit per-user operator actions, and publish versioned artifacts. More robust statistical monitoring would consider repeated testing, discrete features, seasonality, feature correlations and delayed labels.

[Course implementation repository](https://github.com/pyrosensei/Capstone_Devops) · [FastAPI](https://fastapi.tiangolo.com/) · [SciPy KS reference](https://docs.scipy.org/doc/scipy/reference/generated/scipy.stats.ks_2samp.html) · [Scikit-learn evaluation](https://scikit-learn.org/stable/modules/model_evaluation.html)
