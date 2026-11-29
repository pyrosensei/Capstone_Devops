# Viva preparation

## Start with the product

- **What problem does it solve?** A model can stay online while its input traffic or accuracy changes. SignalTrace points out which signals actually changed.
- **What is real?** The service trains a model, calculates scores, tests distributions and computes labeled performance. The transaction generator is synthetic.
- **Why does accuracy look high when recall is poor?** Fraud is rare. Calling most rows legitimate can be right often while missing most actual fraud.
- **What if the file has no labels?** The feature and prediction comparisons still run. Current accuracy, F1 and recall require ground truth.
- **Why did the third scenario lose performance without input drift?** The features were sampled by the original generator. The synthetic mechanism that assigned fraud labels was changed.
- **Can you prove concept drift in production?** A drop or input change is a prompt to investigate. Confirming a change in the input/outcome relationship requires comparable, representative labels over time.

## Code and ML

- **What does FastAPI do?** It routes requests, validates JSON with Pydantic and serves the browser and API responses. CSV is validated explicitly because it arrives as a text stream.
- **Why fit the scaler only on training data?** Learning preprocessing from held-out rows leaks information into the training process.
- **What does logistic regression output?** A logistic transform of the linear score. The review flag uses 0.35 as a fixed demo threshold.
- **What does KS measure?** The largest difference between cumulative fractions from two samples. The p-value tests a null of equal distributions. Both the p-value and effect-size cutoffs must be met.
- **Why 0.01?** Bonferroni division of 0.05 across five comparisons. It reduces false alerts across the batch, with a sensitivity trade-off.
- **Why show ROC-AUC alongside F1?** AUC summarizes ranking across cutoffs. F1 combines precision and recall at one cutoff.
- **What is an artifact trust boundary?** Joblib pickle loading can execute code. Load only the artifact built with the repository training command. The CSV endpoint cannot replace that artifact.
- **Why SQLite only for policies?** Reports belong to the browser and can be recomputed. Only named policies require persistent storage.

## Delivery and operations

- **What does Docker do?** It packages the runtime dependencies, app and trained artifact under a non-root user. The build step trains reproducibly.
- **How does Jenkins start on a push?** The job checkout follows the configured branch, and SCM polling detects new commits. Point to an actual SCM-caused build before claiming automated proof.
- **CI versus delivery?** CI checks code and builds an image. Delivery hands a verified image to a runtime. A deployment has to be observed before claiming it happened.
- **Kubernetes readiness versus liveness?** Readiness checks that a usable model is loaded. Liveness checks whether the server process can respond.
- **What is the proof of rollback?** Readiness returns its embedded build revision. Record the old revision, new revision and restored revision across a real rollout and undo.
- **What do Ansible and Terraform each do?** Terraform provisions the repeatable kind cluster, and Ansible applies application setup and health checks.
- **How do Prometheus and Grafana differ?** Prometheus scrapes and stores series. Grafana queries and displays them.
- **What is centralized logging?** Fluentd collects records together. Search for a request event in the collector output and distinguish Docker from Kubernetes evidence.
- **How are uploads and secrets handled?** Read CSV incrementally, stop at 1 MB, validate numeric ranges and avoid storing uploads. Keep operator password and metrics token out of source.
- **What are the three deployment strategies?** Rolling replaces pods in stages. Blue-green switches the Service selector. A canary Service includes a smaller pool of candidate endpoints, so traffic splits statistically.
- **What does Argo CD verify?** The cluster’s desired resources should match the linked Git revision. Healthy pods and a matching synced SHA answer different questions.
- **What was reused?** Jeremy Jordan’s MIT model-serving layout and Grafana dashboard starting point, plus prior capstone Docker and lab patterns. SignalTrace owns its model, data generator, validation, analysis and frontend.
