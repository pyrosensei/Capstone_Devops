import numpy as np
import pytest
from fastapi.testclient import TestClient

from modelwatch.analysis import MAX_BYTES, compare
from modelwatch.api import create_app
from modelwatch.model import LABEL, train, transactions

SAMPLE = dict(amount=250., transactions_24h=8, account_age_days=60, distance_km=15.)


@pytest.fixture(scope="module")
def artifact(tmp_path_factory):
    path = tmp_path_factory.mktemp("model") / "fraud.joblib"
    train(path)
    return path


@pytest.fixture()
def client(artifact):
    with TestClient(create_app(artifact)) as session:
        yield session


def test_model_serving(client):
    assert client.get("/health/live").json()["status"] == "ok"
    assert client.get("/health/ready").json()["version"] == "fraud-logit-1"
    summary = client.get("/api/reference").json()
    assert summary["evaluation"]["rows"] == 2000
    assert sum(map(sum, summary["evaluation"]["confusion_matrix"])) == 2000
    prediction = client.post("/api/predict", json=SAMPLE).json()
    lower = client.post("/api/predict", json=SAMPLE | {"amount": 3.}).json()
    assert 0 < lower["probability"] < prediction["probability"] < 1
    assert prediction["flagged"] == (prediction["probability"] >= prediction["threshold"])
    assert prediction["latency_ms"] >= 0


@pytest.mark.parametrize("features", [{}, SAMPLE | {"amount": "1"}, SAMPLE | {"distance_km": -1}])
def test_invalid_inference(client, features):
    assert client.post("/api/predict", json=features).status_code == 422


def test_scenarios_and_reset(client):
    healthy = client.post("/api/demo/healthy").json()
    shifted = client.post("/api/demo/drift").json()
    degraded = client.post("/api/demo/degraded").json()
    assert {v["status"] for v in healthy["features"].values()} == {"stable"}
    assert shifted["features"]["amount"]["status"] == "drift"
    assert shifted["features"]["transactions_24h"]["status"] == "drift"
    assert shifted["prediction_drift"]["status"] == "drift"
    assert degraded["degraded"] and degraded["f1_change"] <= -.15
    assert {v["status"] for v in degraded["features"].values()} == {"stable"}
    assert client.post("/api/reset").json()["report"] is None
    assert client.get("/api/system").json()["predictions"] == 1800
    assert client.post("/api/demo/undefined").status_code == 422


def test_batch_with_and_without_labels(client):
    frame = transactions(80, 901)
    labeled = client.post("/api/batch", content=frame.to_csv(index=False), headers={"Content-Type":"text/csv"})
    unlabeled = client.post("/api/batch", content=frame.drop(columns=LABEL).to_csv(index=False),
                            headers={"Content-Type":"text/csv"})
    assert labeled.status_code == unlabeled.status_code == 200
    measured = labeled.json()["performance"]
    tn, fp, fn, tp = sum(measured["confusion_matrix"], [])
    assert measured["accuracy"] == (tn + tp) / 80
    assert measured["recall"] == tp / (tp + fn)
    assert unlabeled.json()["performance"] is None
    assert unlabeled.json()["probabilities"] == labeled.json()["probabilities"]


@pytest.mark.parametrize(("data", "status"), [
    (b"", 422),
    (b"amount\n10", 422),
    (b"amount,transactions_24h,account_age_days,distance_km\n1,2,3", 422),
    (b"amount,transactions_24h,account_age_days,distance_km\nNaN,1,2,3", 422),
    (b"amount,transactions_24h,account_age_days,distance_km\n1,1.5,2,3", 422),
    (b"amount,transactions_24h,account_age_days,distance_km,is_fraud\n1,1,2,3,2", 422),
    (b"x" * (MAX_BYTES + 1), 413),
])
def test_invalid_csv(client, data, status):
    assert client.post("/api/batch", content=data, headers={"Content-Type":"text/csv"}).status_code == status


def test_feature_comparison():
    base = np.arange(100, dtype=float)
    changed = compare(base, base + 200)
    assert changed["ks"] == 1.0 and changed["status"] == "drift"
    assert changed["p"] < changed["alpha"]
    assert sum(changed["current"]) == pytest.approx(1.)
    assert compare(base, base)["status"] == "stable"
    assert compare(base, base[:3])["status"] == "insufficient"


def test_csv_download_and_metrics(client, monkeypatch):
    assert client.get("/metrics").status_code == 404
    monkeypatch.setenv("METRICS_TOKEN", "test-only")
    assert client.get("/metrics").status_code == 401
    sample = client.get("/api/sample/healthy")
    assert "attachment" in sample.headers["content-disposition"]
    assert client.post("/api/batch", content=sample.content).status_code == 415
    assert client.post("/api/batch", content=sample.content, headers={"Content-Type":"text/csv"}).status_code == 200
    payload = client.get("/metrics", headers={"Authorization":"Bearer test-only"}).text
    assert "modelwatch_fraud_probability_count 600.0" in payload
    assert 'modelwatch_http_requests_total{route="/api/batch",status="200"} 1.0' in payload


def test_operator_policy_crud_and_real_threshold(client, monkeypatch, tmp_path):
    monkeypatch.setenv("OPERATOR_PASSWORD", "a-local-policy-secret")
    monkeypatch.setenv("POLICY_DB", str(tmp_path / "policy.sqlite3"))
    policy = {"name": "Strict effect", "alpha": .01, "minimum_effect": .95}
    assert client.post("/api/policies", json=policy).status_code == 401
    assert client.post("/api/operator/login", json={"password":"wrong"}).status_code == 401
    token = client.post("/api/operator/login", json={"password":"a-local-policy-secret"}).json()["token"]
    auth = {"Authorization":f"Bearer {token}"}
    created = client.post("/api/policies", json=policy, headers=auth)
    assert created.status_code == 201
    policy_url = f'/api/policies/{created.json()["id"]}'
    assert client.get("/api/policies").json()[0]["minimum_effect"] == .95
    sample = client.get("/api/sample/drift").content
    report = client.post(f'/api/batch?policy_id={created.json()["id"]}', content=sample,
                         headers={"Content-Type":"text/csv"}).json()
    assert report["features"]["amount"]["status"] == "stable"
    assert report["features"]["amount"]["minimum_effect"] == .95
    assert client.put(policy_url, json=policy | {"minimum_effect":.1}, headers=auth).status_code == 200
    assert client.delete(policy_url, headers=auth).status_code == 204
    assert client.get("/api/policies").json() == []
