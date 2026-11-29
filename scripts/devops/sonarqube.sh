#!/usr/bin/env bash
source "$(dirname "$0")/common.sh"
mkdir -p "$lab/sonar"
sudo sysctl -w vm.max_map_count=524288
docker compose --profile security up -d sonarqube
sonar=http://127.0.0.1:9005
for attempt in $(seq 1 90); do
  if curl -fsS "$sonar/api/system/status" | jq -e '.status == "UP"' >/dev/null 2>&1; then break; fi
  sleep 2
done
curl -fsS "$sonar/api/system/status" | jq -ce 'select(.status == "UP") | {version,status}'
if [[ ! -s "$lab/sonar-password" ]]; then
  password="$(openssl rand -hex 32)"
  curl -fsS -u admin:admin --data-urlencode 'login=admin' --data-urlencode 'previousPassword=admin' --data-urlencode "password=$password" "$sonar/api/users/change_password" >/dev/null
  printf '%s\n' "$password" > "$lab/sonar-password"
fi
credentials="admin:$(cat "$lab/sonar-password")"
if [[ ! -s "$lab/sonar-token" ]]; then
  curl -fsS -u "$credentials" --data-urlencode 'name=signaltrace-actions-lab' "$sonar/api/user_tokens/generate" | jq -er '.token' > "$lab/sonar-token"
fi
export SONAR_TOKEN="$(cat "$lab/sonar-token")"
git archive HEAD | tar -x -C "$lab/sonar"
(
  cd "$lab/sonar"
  python -m pytest --cov=modelwatch --cov-report=xml:coverage.xml -q >"$lab/sonar-test.log" 2>&1
  sed -i "s|$lab/sonar|/usr/src|g" coverage.xml
)
docker run --rm --network modelwatch_default --user "$(id -u):$(id -g)" \
  -e SONAR_HOST_URL=http://sonarqube:9000 -e SONAR_TOKEN -e SONAR_USER_HOME=/tmp/sonar-scanner \
  -v "$lab/sonar:/usr/src" sonarsource/sonar-scanner-cli:12.5.0.4351_8.5.0 \
  -Dsonar.scm.disabled=true -Dsonar.working.directory=/usr/src/.scannerwork >"$evidence/sonar-scanner.log" 2>&1
grep -E 'ANALYSIS SUCCESSFUL|EXECUTION SUCCESS' "$evidence/sonar-scanner.log"
task="$(sed -n 's/^ceTaskId=//p' "$lab/sonar/.scannerwork/report-task.txt")"
for attempt in $(seq 1 60); do
  current="$(curl -fsS -u "$credentials" "$sonar/api/ce/task?id=$task")"
  if jq -e '.task.status == "SUCCESS"' <<< "$current" >/dev/null; then
    jq -c '{id:.task.id, status:.task.status, analysisId:.task.analysisId}' <<< "$current"
    break
  fi
  if jq -e '.task.status == "FAILED" or .task.status == "CANCELED"' <<< "$current" >/dev/null; then exit 1; fi
  sleep 2
done
analysis="$(jq -er '.task.analysisId' <<< "$current")"
curl -fsS -u "$credentials" "$sonar/api/qualitygates/project_status?analysisId=$analysis" | jq -ce '{status:.projectStatus.status,issues:.projectStatus.conditions}'
test "$(curl -fsS -u "$credentials" "$sonar/api/qualitygates/project_status?analysisId=$analysis" | jq -r '.projectStatus.status')" = OK
