# Shared helpers for isolated GitHub-hosted verification jobs.
set -euo pipefail
cd "$(dirname "${BASH_SOURCE[0]}")/../.."
: "${RUNNER_TEMP:?Use an isolated CI runner}"
export SIGNALTRACE_LAB_DIR="$RUNNER_TEMP/signaltrace"
export PATH="$SIGNALTRACE_LAB_DIR/bin:$PATH"
export ANSIBLE_CONFIG="$PWD/ansible/ansible.cfg"
export APP_REVISION="$(git rev-parse HEAD)"
umask 077
mkdir -p "$SIGNALTRACE_LAB_DIR/evidence"
lab="$SIGNALTRACE_LAB_DIR"
evidence="$lab/evidence"
printf 'Checkout revision: %s\n' "$APP_REVISION"

kube() {
  kubectl --context kind-modelwatch-lab "$@"
}

prepare_kind() {
  bash scripts/devops/bootstrap.sh tools
  terraform -chdir=terraform init -input=false -no-color
  terraform -chdir=terraform validate -no-color
  terraform -chdir=terraform plan -out="$lab/kind.tfplan" -no-color
  terraform -chdir=terraform apply -input=false -no-color "$lab/kind.tfplan"
  kube get nodes
  ansible-playbook -i ansible/inventory.ini ansible/playbooks/k8s-deploy.yml
  kube -n modelwatch get deploy,po,svc,pvc
}

candidate_revision() {
  git rev-parse c52283691b15063cddb00cddf0a10b1a586337d7
}

load_candidate() {
  local tag="$1" revision
  revision="$(candidate_revision)"
  mkdir "$lab/candidate"
  # Preserve the catalogued permissions so the runtime UID can read the source.
  git archive "$revision" | tar --same-permissions --no-same-owner -x -C "$lab/candidate"
  docker build --build-arg APP_REVISION="$revision" -t "$tag" "$lab/candidate" >"$evidence/candidate-build.log" 2>&1
  docker run --rm --entrypoint python "$tag" -c 'import os; import modelwatch.api; assert os.getuid() == 10001'
  kind load docker-image "$tag" --name modelwatch-lab
}

serve_fixture() {
  local network="$1" address
  address="$(docker network inspect "$network" | jq -er '.[0].IPAM.Config[] | .Gateway | select(. != null and contains(":") == false)')"
  mkdir "$lab/git"
  git init --bare -q "$lab/git/signaltrace.git"
  git push -q "$lab/git/signaltrace.git" HEAD:refs/heads/feat/modelwatch
  git --git-dir="$lab/git/signaltrace.git" symbolic-ref HEAD refs/heads/feat/modelwatch
  GIT_PROJECT_ROOT="$lab/git" GIT_HTTP_EXPORT_ALL=1 \
    python3 scripts/devops/git_fixture.py "$address" 18441 >"$evidence/git-server.log" 2>&1 &
  git_server_pid=$!
  trap 'kill "$git_server_pid" 2>/dev/null || true' EXIT
  git_url="http://$address:18441/signaltrace.git"
  for _ in $(seq 1 30); do
    if git ls-remote "$git_url" refs/heads/feat/modelwatch; then break; fi
    sleep 1
  done
  test "$(git ls-remote "$git_url" refs/heads/feat/modelwatch | cut -f1)" = "$APP_REVISION"
  git clone -q --branch feat/modelwatch "$lab/git/signaltrace.git" "$lab/git-client"
  git -C "$lab/git-client" config user.name 'SignalTrace CI fixture'
  git -C "$lab/git-client" config user.email 'signaltrace-fixture@example.invalid'
}

publish_fixture_change() {
  local path="$1" message="$2"
  git -C "$lab/git-client" add "$path"
  git -C "$lab/git-client" commit -qm "$message"
  git -C "$lab/git-client" push -q origin HEAD:refs/heads/feat/modelwatch
  git -C "$lab/git-client" rev-parse HEAD
}


capture_cluster() {
  kube -n modelwatch get events --sort-by=.lastTimestamp >"$evidence/kubernetes-events.txt" 2>&1 || true
  {
    kube -n modelwatch get pods -o wide || true
    kube -n modelwatch get pods -l app=modelwatch -o name | while read -r pod; do
      kube -n modelwatch logs "$pod" --prefix=true || true
      kube -n modelwatch logs "$pod" --prefix=true --previous || true
    done
  } >"$evidence/application-pods.log" 2>&1 || true
}
