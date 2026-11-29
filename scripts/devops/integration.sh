#!/usr/bin/env bash
source "$(dirname "$0")/common.sh"
printf '\n=== Compose and Ansible deployment ===\n'
openssl rand -hex 24 >"$lab/metrics-token"
chmod 644 "$lab/metrics-token"
openssl rand -hex 32 >"$lab/operator-password"
export METRICS_TOKEN="$(cat "$lab/metrics-token")" MODELWATCH_METRICS_FILE="$lab/metrics-token"
export OPERATOR_PASSWORD="$(cat "$lab/operator-password")" POLICY_DB=/data/policies.sqlite
export GRAFANA_PASSWORD="$(openssl rand -hex 32)" APP_REVISION="$(git rev-parse HEAD)"
ansible-playbook -i ansible/inventory.ini ansible/playbooks/site.yml --tags deploy
docker compose -f docker-compose.yml -f docker-compose.logging.yml --profile observability up -d --wait --no-build api fluentd prometheus grafana
python scripts/smoke.py
python scripts/traffic.py --seconds 15
printf 'Image health, runtime user and version: '
docker inspect modelwatch-api-1 --format '{{.State.Health.Status}} {{.Config.User}}'
test "$(docker compose exec -T api id -u)" = 10001
curl -fsS http://127.0.0.1:8085/health/ready | jq -c .
printf 'Application metrics require authorization: '
test "$(curl -s -o /dev/null -w '%{http_code}' http://127.0.0.1:8085/metrics)" = 401 && printf '401\n'
printf 'Scraped Prometheus values:\n'
prom() { curl -fsSG --data-urlencode "query=$1" http://127.0.0.1:9095/api/v1/query | jq -er '.data.result[0].value[1]'; }
for attempt in $(seq 1 15); do
  if [[ "$(prom 'up{job="modelwatch"}' || true)" == 1 ]]; then break; fi
  sleep 2
done
test "$(prom 'up{job="modelwatch"}')" = 1
for query in 'up{job="modelwatch"}' 'sum(modelwatch_http_requests_total{status="422"})' 'modelwatch_fraud_probability_count' 'process_resident_memory_bytes' 'process_cpu_seconds_total' 'sum(modelwatch_request_seconds_count)'; do
  value="$(prom "$query")"
  printf '%s = %s\n' "$query" "$value"
  awk -v number="$value" 'BEGIN {exit !(number > 0)}'
done
curl -fsS http://127.0.0.1:9095/api/v1/rules | jq -c '{loaded:[.data.groups[].rules[].name]}'
curl --retry 15 --retry-all-errors --retry-delay 2 -fsS http://127.0.0.1:3005/api/health | jq -c '{database,version}'
dashboard_uid="$(jq -r '.uid' monitoring/grafana/dashboards/modelwatch.json)"
curl -fsS -u "admin:$GRAFANA_PASSWORD" "http://127.0.0.1:3005/api/dashboards/uid/$dashboard_uid" | jq -ce '{title:.dashboard.title,panels:(.dashboard.panels | length)}'
curl -fsS -H 'Content-Type: application/json' -X POST -d '{}' http://127.0.0.1:8085/api/reset | jq -e '.report == null'
docker compose -f docker-compose.yml -f docker-compose.logging.yml logs --no-color fluentd >"$evidence/fluentd-compose.log"
grep -F '/api/reset' "$evidence/fluentd-compose.log" | grep -F 'api_request' | tail -1
printf "Docker Compose, Ansible, Prometheus, Grafana and Fluentd checks passed.\n"
