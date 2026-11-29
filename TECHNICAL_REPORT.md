# SignalTrace — Model health and drift detection

## Problem and objectives

Transaction patterns change over time. A model can continue answering requests even when it makes worse decisions. SignalTrace was built to separate a change in inputs, a change in predicted risk, and a measured change in accuracy or F1 when outcomes are known.

## Architecture and implementation

```text
Browser ─► FastAPI ─► CSV/JSON validation ─► scikit-learn model
                         │                          │
                         └────────► feature and score distributions
                                             │
                           optional labels ─► accuracy, F1 and ROC-AUC
                                             │
                                report JSON ─► browser
FastAPI ─► Prometheus ─► Grafana
API structured records ─► Fluentd
Operator session ─► optional SQLite drift policies
GitHub ─► Jenkins ─► Docker image ─► Kubernetes ─► users
Terraform creates the lab cluster. Ansible deploys it. Argo CD reconciles Git.
```

A stratified 75/25 split yields 6,000 training and 2,000 held-out synthetic rows. A `StandardScaler` and logistic regression are fitted on training rows only. The trusted joblib bundle stores the fitted model, held-out features and scores, evaluation and version. At the fixed 0.35 review threshold the measured held-out confusion matrix was TN=1824, FP=31, FN=121, TP=24. Accuracy 92.4%, precision 43.6%, recall 16.6%, F1 24.0%, ROC-AUC 0.8235. Low recall makes accuracy a poor summary of usefulness. The training data are synthetic and this is an educational model.

SignalTrace compares distributions using two-sample KS. It uses p < 0.01 and KS ≥ 0.10, with 30 current rows minimum. The p-value is approximate for discrete data. The F1 warning needs labels from both classes and a 15-point drop. These are demo thresholds, not evidence of causation or a production risk policy.

## DevOps requirements

The ENSP461 assignment calls for login, CRUD, database, responsive UI, REST and error handling. Operator sign-in and named drift policies use the lab SQLite volume, while the demo is public and computation remains in memory. The eleven phases and verification results are tracked in [the lab guide](docs/lab.md) and [execution evidence](docs/evidence/verification.md). Only the evidence there counts for this application. The original DevPlane tests are historical.

## Challenges and limitations

The reference implementation used wine regression and outdated dependencies. Its model-serving design and Grafana starting point were reusable, while the training and detection code needed to be written for this task. Input drift does not establish concept drift. Synthetic ground truth is available for demonstration and cannot validate real fraud decisions. Metrics aggregate inside a process. Restarting it resets counters. The read-write-once SQLite policy volume suits a one-node lab. A multi-node deployment needs shared storage or a network database.

## Next improvements

Collect representative outcomes, choose the action threshold using labeled validation data and the cost of false negatives, and monitor performance confidence intervals over time. Add a durable hosted environment once provider access is available.

## Walk through the code

```python
probability = float(app.state.bundle["model"].predict_proba(frame)[0, 1])
result = ks_2samp(reference, current, method="asymp")
```

The first line in the inference route returns the score for the fraud class. The second line in the distribution comparison measures the separation between two cumulative distributions. It reports data movement even when no ground-truth outcomes are available. The browser only presents the resulting report and charts.

## SignalTrace workspace and study materials

SignalTrace is the display name of the existing Python product. The model bundle, API paths, package name and operational labels carry forward for compatibility. The browser ships seven scoped workspace views. It builds keyboard-selectable paired histograms and labeled confusion matrices from the server response, shows meaningful prediction threshold/latency and allows an operator to manage persistent drift policies.

The Edge walkthrough captured the desktop overview, shifted-data analysis and the 390-pixel mobile workspace. See the [execution ledger](docs/evidence/verification.md) and [measured samples](docs/evidence/demo-results.json). The [submission PDF](docs/SignalTrace%20Capstone%20Report%20and%20Viva.pdf) is separate from the unrestricted teaching handbook.
