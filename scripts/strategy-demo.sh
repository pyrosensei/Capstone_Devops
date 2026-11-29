#!/usr/bin/env bash
# Execute only in the isolated ModelWatch lab. Both images must be loaded first.
set -euo pipefail
cd "$(dirname "$0")/.."
ctx=kind-modelwatch-lab
kube() { kubectl --context "$ctx" -n modelwatch "$@"; }
rollout() { kube rollout status "deployment/$1" --timeout=180s; }
revision() {
  kube exec deploy/modelwatch -- python -c \
    "import json,urllib.request;print(json.load(urllib.request.urlopen('http://$1/health/ready',timeout=4))['revision'])"
}
wait_revision() {
  for _ in $(seq 1 15); do
    local got
    got=$(revision "$1" 2>/dev/null) || got=""
    if [ "$got" = "$2" ]; then printf '%s -> %s\n' "$1" "$got"; return; fi
    sleep 2
  done
  return 1
}
blue=$(revision modelwatch)
candidate=${1:?Pass the build revision embedded in modelwatch:candidate}
test "$blue" != "$candidate"
kube scale deploy/modelwatch --replicas=2
rollout modelwatch
kube get deployments modelwatch
kube set image deploy/modelwatch api=modelwatch:candidate
rollout modelwatch
wait_revision modelwatch "$candidate"
kube rollout undo deployment/modelwatch
rollout modelwatch
wait_revision modelwatch "$blue"
kube apply -f kubernetes/strategies/green.yaml -f kubernetes/strategies/preview-service.yaml
rollout modelwatch-green
wait_revision modelwatch-preview "$candidate"
kube patch svc modelwatch --type=merge -p '{"spec":{"selector":{"slot":"green"}}}'
wait_revision modelwatch "$candidate"
kube patch svc modelwatch --type=merge -p '{"spec":{"selector":{"slot":"blue"}}}'
wait_revision modelwatch "$blue"
kube scale deploy/modelwatch --replicas=3
rollout modelwatch
kube apply -f kubernetes/strategies/canary-service.yaml
wait_revision modelwatch-canary "$blue"
kube exec deploy/modelwatch -- python -c "
import collections,json,urllib.request
seen=collections.Counter()
for _ in range(80):
    with urllib.request.urlopen('http://modelwatch-canary/health/ready', timeout=4) as r:
        seen[json.load(r)['revision']] += 1
print(seen)
assert set(seen) == {'$blue', '$candidate'}, seen
"
