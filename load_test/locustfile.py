"""Adapted from Jeremy Jordan's MIT ml-monitoring Locust workload."""

import random

from locust import HttpUser, between, task


def transaction():
    return {
        "amount": round(random.uniform(15, 500), 2),
        "transactions_24h": random.randint(0, 12),
        "account_age_days": random.randint(1, 1600),
        "distance_km": round(random.uniform(0, 40), 1),
    }


class ModelWatchUser(HttpUser):
    wait_time = between(.4, 1.2)

    @task(1)
    def healthcheck(self):
        self.client.get("/health/ready")

    @task(10)
    def prediction(self):
        self.client.post("/api/predict", json=transaction())

    @task(2)
    def prediction_bad_value(self):
        record = transaction()
        record[random.choice(list(record))] = "bad data"
        with self.client.post("/api/predict", json=record, name="invalid prediction",
                              catch_response=True) as response:
            if response.status_code == 422:
                response.success()
            else:
                response.failure(f"Expected validation status 422, got {response.status_code}")
