"""Send a bounded stream of requests to a ModelWatch instance you control."""

import argparse
import time

import httpx


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--base-url", default="http://127.0.0.1:8085")
    parser.add_argument("--seconds", type=int, choices=range(1, 121), default=20)
    args = parser.parse_args()
    count = 0
    until = time.monotonic() + args.seconds
    with httpx.Client(base_url=args.base_url, timeout=10) as client:
        while time.monotonic() < until:
            input_row = {"amount": 20 + 2 * count, "transactions_24h": 3,
                         "account_age_days": 420, "distance_km": 15}
            client.post("/api/predict", json=input_row).raise_for_status()
            count += 1
            if count % 10 == 0:
                assert client.post("/api/predict", json={}).status_code == 422
            time.sleep(.2)
    print(f"{count} successful scores and {count // 10} controlled validation errors")


if __name__ == "__main__":
    main()
