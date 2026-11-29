"""Validation and statistical analysis shared by the API and demo scenarios."""

import csv
import io

import numpy as np
import pandas as pd
from scipy.stats import ks_2samp

from .model import FEATURES, LABEL, LIMITS, THRESHOLD, evaluate

MAX_BYTES = 1_000_000
MAX_ROWS = 5000
MIN_ROWS = 30
ALPHA = .05 / (len(FEATURES) + 1)
MIN_EFFECT = .10
F1_DROP = .15


def parse_csv(raw: bytes) -> pd.DataFrame:
    if len(raw) > MAX_BYTES:
        raise ValueError("CSV exceeds the 1 MB file limit.")
    reader = csv.reader(io.StringIO(raw.decode("utf-8-sig"), newline=""), strict=True)
    columns = next(reader, [])
    required = set(FEATURES)
    if len(columns) != len(set(columns)) or set(columns) not in (required, required | {LABEL}):
        raise ValueError("Use the four documented feature columns and optional is_fraud.")
    rows = []
    for line, row in enumerate(reader, 2):
        if line > MAX_ROWS + 1:
            raise ValueError(f"CSV supports up to {MAX_ROWS} transactions.")
        if len(row) != len(columns):
            raise ValueError(f"Row {line} has the wrong number of columns.")
        rows.append(row)
    if not rows:
        raise ValueError("Upload at least one transaction.")
    frame = pd.DataFrame(rows, columns=columns)
    for name in columns:
        values = pd.to_numeric(frame[name], errors="coerce").to_numpy(dtype=float)
        low, high = LIMITS.get(name, (0, 1))
        if not np.isfinite(values).all() or np.any((values < low) | (values > high)):
            raise ValueError(f"{name} must contain finite numbers between {low} and {high}.")
        if name in (LABEL, "transactions_24h", "account_age_days") and np.any(values % 1):
            raise ValueError(f"{name} must contain whole numbers.")
        frame[name] = values
    return frame


def compare(reference, current, alpha=ALPHA, minimum_effect=MIN_EFFECT) -> dict:
    # Reference quantiles keep the chart readable for long-tailed transaction values.
    cuts = np.unique(np.quantile(reference, np.linspace(.1, .9, 9)))
    bins = np.r_[-np.inf, cuts, np.inf]
    result = ks_2samp(reference, current, method="asymp") if len(current) >= MIN_ROWS else None
    flagged = result is not None and result.pvalue < alpha and result.statistic >= minimum_effect
    return {
        "status": ("drift" if flagged else "stable") if result is not None else "insufficient",
        "ks": float(result.statistic) if result is not None else None,
        "p": float(result.pvalue) if result is not None else None,
        "alpha": alpha,
        "minimum_effect": minimum_effect,
        "cuts": cuts.tolist(),
        "reference": (np.histogram(reference, bins)[0] / len(reference)).tolist(),
        "current": (np.histogram(current, bins)[0] / len(current)).tolist(),
    }


def analyze(bundle: dict, frame: pd.DataFrame, **thresholds) -> dict:
    probabilities = bundle["model"].predict_proba(frame[FEATURES])[:, 1]
    features = {
        name: compare(bundle["reference"][:, i], frame[name].to_numpy(), **thresholds)
        for i, name in enumerate(FEATURES)
    }
    prediction = compare(bundle["scores"], probabilities, **thresholds)
    measured = evaluate(frame[LABEL], probabilities) if LABEL in frame else None
    baseline = bundle["evaluation"]
    f1_change = measured["f1"] - baseline["f1"] if measured else None
    # Small or one-class label sets do not support a degradation warning.
    degraded = bool(
        measured and measured["positive_labels"] >= 10
        and measured["rows"] - measured["positive_labels"] >= 10 and f1_change <= -F1_DROP
    )
    return {
        "rows": len(frame),
        "features": features,
        "prediction_drift": prediction,
        "flagged_rate": float(np.mean(probabilities >= THRESHOLD)),
        "reference_flagged_rate": float(np.mean(bundle["scores"] >= THRESHOLD)),
        "performance": measured,
        "f1_change": f1_change,
        "degraded": degraded,
        "probabilities": probabilities.tolist(),
    }
