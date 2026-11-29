"""Exercise live ModelWatch endpoints against a running service."""

import argparse
import os

import httpx


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--base-url", default="http://127.0.0.1:8085")
    args = parser.parse_args()
    with httpx.Client(base_url=args.base_url, timeout=25) as client:
        revision = client.get("/health/ready").raise_for_status().json()
        print("Ready:", revision)
        scored = client.post("/api/predict", json={
            "amount": 215, "transactions_24h": 8, "account_age_days": 180, "distance_km": 27,
        }).raise_for_status().json()
        assert 0 < scored["probability"] < 1
        for name in ("healthy", "drift", "degraded"):
            report = client.post(f"/api/demo/{name}").raise_for_status().json()
            drift = [name for name, result in report["features"].items() if result["status"] == "drift"]
            assert bool(drift) == (name == "drift")
            assert report["degraded"] == (name == "degraded")
            print(name, "drift:", drift, "F1:", report["performance"]["f1"])
        csv = client.get("/api/sample/healthy").raise_for_status().content
        upload = client.post("/api/batch", content=csv, headers={"Content-Type": "text/csv"})
        assert upload.raise_for_status().json()["rows"] == 600
        assert client.post("/api/reset").raise_for_status().json()["report"] is None
        if token := os.getenv("METRICS_TOKEN"):
            assert client.get("/metrics").status_code == 401
            scrape = client.get("/metrics", headers={"Authorization": f"Bearer {token}"})
            assert "modelwatch_fraud_probability_count" in scrape.raise_for_status().text
        print("Prediction, three scenarios, CSV, reset and readiness passed.")


if __name__ == "__main__":
    main()
