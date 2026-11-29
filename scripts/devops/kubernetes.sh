#!/usr/bin/env bash
source "$(dirname "$0")/common.sh"

trap 'kube -n modelwatch get events --sort-by=.lastTimestamp >"$evidence/kubernetes-events.txt" 2>&1 || true; kube -n modelwatch logs daemonset/modelwatch-fluentd >"$evidence/fluentd-cluster.log" 2>&1 || true' EXIT
prepare_kind
observer=system:serviceaccount:modelwatch:modelwatch-observer
test "$(kube auth can-i list pods --as="$observer" -n modelwatch)" = yes
test "$(kube auth can-i delete pods --as="$observer" -n modelwatch || true)" = no
printf 'Observer can list pods and cannot delete them.\n'
load_candidate modelwatch:candidate
bash scripts/strategy-demo.sh "$(candidate_revision)"

kube apply -f logging/fluentd/kubernetes.yaml
kube -n modelwatch rollout status daemonset/modelwatch-fluentd --timeout=180s
kube -n modelwatch exec deploy/modelwatch -- python -c 'import urllib.request; print(urllib.request.urlopen(urllib.request.Request("http://modelwatch/api/reset", method="POST")).status)'
for _ in $(seq 1 20); do
  kube -n modelwatch logs daemonset/modelwatch-fluentd >"$evidence/fluentd-cluster.log"
  if grep -F '/api/reset' "$evidence/fluentd-cluster.log" | grep -F 'api_request' | tail -1 | grep .; then break; fi
  sleep 2
done
grep -F '/api/reset' "$evidence/fluentd-cluster.log" | grep -Fq 'api_request'
