"""Inference endpoint structure adapted from Jeremy Jordan's MIT ml-monitoring."""

import csv
import json
import logging
import os
import secrets
from contextlib import asynccontextmanager
from pathlib import Path
from threading import Lock
from time import perf_counter
from typing import Annotated, Literal

import joblib
import pandas as pd
from fastapi import FastAPI, HTTPException, Request, Response
from fastapi.concurrency import run_in_threadpool
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from prometheus_client import (
    CONTENT_TYPE_LATEST,
    CollectorRegistry,
    Counter,
    Histogram,
    ProcessCollector,
    generate_latest,
)
from pydantic import BaseModel, ConfigDict, Field

from .analysis import MAX_BYTES, analyze, parse_csv
from .model import ARTIFACT, FEATURES, SCENARIOS, THRESHOLD, transactions
from .policies import get_policy
from .policies import router as policy_router

logger = logging.getLogger("uvicorn.error")
STATIC = Path(__file__).resolve().parent / "static"
Scenario = Literal["healthy", "drift", "degraded"]


class Transaction(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)
    amount: Annotated[float, Field(ge=0, le=100_000, allow_inf_nan=False)]
    transactions_24h: Annotated[int, Field(ge=0, le=500)]
    account_age_days: Annotated[int, Field(ge=0, le=30_000)]
    distance_km: Annotated[float, Field(ge=0, le=20_000, allow_inf_nan=False)]


def create_app(artifact: Path = ARTIFACT) -> FastAPI:
    @asynccontextmanager
    async def lifespan(app):
        # The artifact is built by our training script. Uploads never enter this path.
        app.state.bundle = joblib.load(artifact)
        yield

    app = FastAPI(title="SignalTrace", lifespan=lifespan)
    app.include_router(policy_router)
    app.mount("/static", StaticFiles(directory=STATIC), name="static")
    registry = CollectorRegistry()
    ProcessCollector(registry=registry)
    requests = Counter("modelwatch_http_requests", "Completed API requests", ["route", "status"], registry=registry)
    latency = Histogram("modelwatch_request_seconds", "Request duration", ["route"], registry=registry)
    scores = Histogram("modelwatch_fraud_probability", "Inferred fraud scores", buckets=[i / 10 for i in range(11)], registry=registry)
    drift_events = Counter("modelwatch_drift_batches", "Batches with detected drift", ["signal"], registry=registry)
    totals = {"requests": 0, "errors": 0, "milliseconds": 0., "predictions": 0}
    lock = Lock()

    @app.middleware("http")
    async def instrument(request: Request, call_next):
        start = perf_counter()
        status = 500
        try:
            response = await call_next(request)
            status = response.status_code
            return response
        finally:
            if request.url.path.startswith("/api/"):
                elapsed = perf_counter() - start
                route = getattr(request.scope.get("route"), "path", "unknown")
                requests.labels(route, status).inc()
                latency.labels(route).observe(elapsed)
                with lock:
                    totals["requests"] += 1
                    totals["errors"] += int(status >= 400)
                    totals["milliseconds"] += elapsed * 1000
                logger.info(json.dumps({"event": "api_request", "route": route, "status": status,
                                        "latency_ms": round(elapsed * 1000, 2)}))

    def observe(probabilities):
        for score in probabilities:
            scores.observe(score)
        with lock:
            totals["predictions"] += len(probabilities)

    def report(frame, scenario, policy_id=None):
        policy = get_policy(policy_id)
        thresholds = policy.model_dump(exclude={"name"}) if policy else {}
        result = analyze(app.state.bundle, frame, **thresholds)
        observe(result["probabilities"])
        for feature, metric in result["features"].items():
            if metric["status"] == "drift":
                drift_events.labels(feature).inc()
        if result["prediction_drift"]["status"] == "drift":
            drift_events.labels("prediction").inc()
        return {"source": scenario, **result}

    @app.get("/", include_in_schema=False)
    def index():
        return FileResponse(STATIC / "index.html")

    @app.get("/health/live")
    def live():
        return {"status": "ok"}

    @app.get("/health/ready")
    def ready():
        revision = os.getenv("APP_REVISION") or os.getenv("RENDER_GIT_COMMIT") or "local"
        return {"status": "ready", "version": app.state.bundle["version"],
                "revision": revision}

    @app.get("/api/reference")
    def reference():
        bundle = app.state.bundle
        return {key: bundle[key] for key in ("version", "training_rows", "evaluation", "sklearn")} | {
            "features": FEATURES, "threshold": THRESHOLD, "data": "Synthetic financial transactions",
            "model": "StandardScaler + LogisticRegression",
        }

    @app.get("/api/system")
    def system():
        with lock:
            snapshot = dict(totals)
        return {"status": "ready", "requests": snapshot["requests"], "errors": snapshot["errors"],
                "predictions": snapshot["predictions"],
                "mean_latency_ms": snapshot["milliseconds"] / max(snapshot["requests"], 1)}

    @app.post("/api/predict")
    def predict(transaction: Transaction):
        start = perf_counter()
        frame = pd.DataFrame([transaction.model_dump()], columns=FEATURES)
        probability = float(app.state.bundle["model"].predict_proba(frame)[0, 1])
        observe([probability])
        return {"probability": probability, "flagged": probability >= THRESHOLD,
                "threshold": THRESHOLD, "latency_ms": (perf_counter() - start) * 1000}

    @app.post("/api/demo/{scenario}")
    def demo(scenario: Scenario):
        return report(transactions(600, SCENARIOS[scenario], scenario), scenario)

    @app.get("/api/sample/{scenario}")
    def sample(scenario: Scenario):
        content = transactions(600, SCENARIOS[scenario], scenario).to_csv(index=False)
        return Response(content, media_type="text/csv", headers={
            "Content-Disposition": f'attachment; filename="modelwatch-{scenario}.csv"'
        })

    @app.post("/api/batch", openapi_extra={"requestBody": {
        "required": True, "content": {"text/csv": {"schema": {"type": "string"}}}
    }})
    async def batch(request: Request, policy_id: int | None = None):
        if request.headers.get("content-type", "").partition(";")[0].lower() != "text/csv":
            raise HTTPException(415, "Send the CSV as text/csv.")
        payload = bytearray()
        async for chunk in request.stream():
            if len(payload) + len(chunk) > MAX_BYTES:
                raise HTTPException(413, "CSV exceeds the 1 MB file limit.")
            payload.extend(chunk)
        try:
            frame = await run_in_threadpool(parse_csv, bytes(payload))
        except (ValueError, csv.Error) as exc:
            raise HTTPException(422, str(exc)) from exc
        return await run_in_threadpool(report, frame, "uploaded", policy_id)

    @app.post("/api/reset")
    def reset():
        # Reports are scoped to the browser. Reset must not clear other users' counters.
        return {"report": None, "reference": reference()}

    @app.get("/metrics", include_in_schema=False)
    def metrics(request: Request):
        token = os.getenv("METRICS_TOKEN")
        token_file = os.getenv("METRICS_TOKEN_FILE")
        if not token and token_file:
            token = Path(token_file).read_text().strip()
        if not token:
            raise HTTPException(404)
        auth = request.headers.get("authorization", "").encode()
        if not secrets.compare_digest(auth, f"Bearer {token}".encode()):
            raise HTTPException(401)
        return Response(generate_latest(registry), headers={"Content-Type": CONTENT_TYPE_LATEST})

    return app


app = create_app()
