#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
cluster=modelwatch-lab
kind get clusters | grep -Fxq "$cluster" || kind create cluster --name "$cluster" --config kubernetes/kind-config.yaml
docker compose build api
kind load docker-image modelwatch:local --name "$cluster"
kubectl --context "kind-$cluster" apply -k kubernetes/base
kubectl --context "kind-$cluster" -n modelwatch rollout status deployment/modelwatch --timeout=150s
