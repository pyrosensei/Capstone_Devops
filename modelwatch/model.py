"""Train and evaluate a small fraud classifier on reproducible synthetic data."""

import argparse
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
import sklearn
from scipy.special import expit
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (
    accuracy_score,
    confusion_matrix,
    f1_score,
    precision_score,
    recall_score,
    roc_auc_score,
)
from sklearn.model_selection import train_test_split
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

LIMITS = {
    "amount": (0, 100_000),
    "transactions_24h": (0, 500),
    "account_age_days": (0, 30_000),
    "distance_km": (0, 20_000),
}
FEATURES = list(LIMITS)
LABEL = "is_fraud"
SCENARIOS = {"healthy": 72, "drift": 73, "degraded": 74}
THRESHOLD = 0.35
ARTIFACT = Path("artifacts/fraud.joblib")


def transactions(size: int, seed: int, scenario: str = "healthy") -> pd.DataFrame:
    rng = np.random.default_rng(seed)
    drift = scenario == "drift"
    amount = rng.gamma(2.0, 115 if drift else 38, size)
    frequency = rng.poisson(9 if drift else 3, size)
    age = rng.integers(1, 1600, size)
    distance = rng.gamma(1.5, 8, size)
    frame = pd.DataFrame(dict(zip(FEATURES, [amount, frequency, age, distance], strict=True)))
    if scenario == "degraded":
        # A new synthetic fraud pattern concentrates risk in small, local transactions.
        risk = -2.0 - .009 * amount - .15 * frequency + .0013 * age - .03 * distance
    else:
        risk = -5.3 + .016 * amount + .39 * frequency - .0014 * age + .065 * distance
    frame[LABEL] = rng.binomial(1, expit(risk))
    return frame


def evaluate(labels, probabilities) -> dict:
    labels = np.asarray(labels)
    predictions = probabilities >= THRESHOLD
    return {
        "accuracy": float(accuracy_score(labels, predictions)),
        "precision": float(precision_score(labels, predictions, zero_division=0)),
        "recall": float(recall_score(labels, predictions, zero_division=0)),
        "f1": float(f1_score(labels, predictions, zero_division=0)),
        "roc_auc": float(roc_auc_score(labels, probabilities)) if len(np.unique(labels)) == 2 else None,
        "confusion_matrix": confusion_matrix(labels, predictions, labels=[0, 1]).tolist(),
        "positive_labels": int(labels.sum()),
        "rows": len(labels),
    }


def train(path: Path = ARTIFACT) -> dict:
    data = transactions(8000, 21)
    training, held_out = train_test_split(
        data, test_size=.25, random_state=22, stratify=data[LABEL]
    )
    classifier = make_pipeline(StandardScaler(), LogisticRegression(max_iter=500))
    classifier.fit(training[FEATURES], training[LABEL])
    reference = held_out[FEATURES].to_numpy()
    scores = classifier.predict_proba(held_out[FEATURES])[:, 1]
    bundle = {
        "model": classifier,
        "reference": reference,
        "scores": scores,
        "evaluation": evaluate(held_out[LABEL], scores),
        "version": "fraud-logit-1",
        "training_rows": len(training),
        "sklearn": sklearn.__version__,
    }
    path.parent.mkdir(parents=True, exist_ok=True)
    joblib.dump(bundle, path, compress=3)
    return bundle


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=ARTIFACT)
    print(train(parser.parse_args().output)["evaluation"])
