#!/usr/bin/env bash
source "$(dirname "$0")/common.sh"

prepare_kind
load_candidate modelwatch:gitops-candidate
serve_fixture kind
trap 'capture_cluster; kube -n argocd get app modelwatch -o yaml >"$evidence/argocd-application.yml" 2>&1 || true; kube -n argocd get pods -o wide >"$evidence/argocd-pods.txt" 2>&1 || true; kill "$git_server_pid" 2>/dev/null || true' EXIT
curl --retry 3 -fsSL https://raw.githubusercontent.com/argoproj/argo-cd/v3.6.3/manifests/core-install.yaml -o "$lab/argo-core.yaml"
kube create namespace argocd
kube apply -n argocd --server-side --force-conflicts -f "$lab/argo-core.yaml"
kube -n argocd rollout status deploy/argocd-repo-server --timeout=240s
kube -n argocd rollout status statefulset/argocd-application-controller --timeout=240s
kubectl create --dry-run=client -f gitops/argocd/project.yaml -o json \
  | jq --arg git "$git_url" '.spec.sourceRepos=[$git]' | kube apply -f -
kubectl create --dry-run=client -f gitops/argocd/application.yaml -o json \
  | jq --arg git "$git_url" '.spec.source.repoURL=$git' | kube apply -f -

verify_sync() {
  local revision="$1" application="$2" result ready
  for _ in $(seq 1 100); do
    result="$(kube -n argocd get app modelwatch -o json)"
    if jq -e 'any(.status.conditions[]?; .type == "InvalidSpecError")' <<< "$result" >/dev/null; then
      jq -c '.status.conditions' <<< "$result"
      return 1
    fi
    if jq -e --arg sha "$revision" '.status.sync.revision == $sha and .status.sync.status == "Synced" and .status.health.status == "Healthy"' <<< "$result" >/dev/null; then
      jq -c '{revision:.status.sync.revision,sync:.status.sync.status,health:.status.health.status}' <<< "$result"
      ready="$(kube -n modelwatch exec deploy/modelwatch -- python -c 'import urllib.request; print(urllib.request.urlopen("http://modelwatch/health/ready", timeout=5).read().decode())')"
      jq -ce --arg sha "$application" 'select(.status == "ready" and .revision == $sha)' <<< "$ready"
      return
    fi
    sleep 3
  done
  jq -c '.status | {sync,health,conditions,operationState}' <<< "$result"
  return 1
}

verify_sync "$APP_REVISION" "$APP_REVISION"
overlay=gitops/overlays/lab/kustomization.yaml
sed -i 's/newTag: local/newTag: gitops-candidate/' "$lab/git-client/$overlay"
revision="$(publish_fixture_change "$overlay" 'Select the verified candidate image in Git')"
printf 'Pushed desired-state change to the private Git remote: %s\n' "$revision"
kube -n argocd annotate app modelwatch argocd.argoproj.io/refresh=hard --overwrite
verify_sync "$revision" "$(candidate_revision)"
test "$(kube -n modelwatch get deploy modelwatch -o jsonpath='{.spec.template.spec.containers[0].image}')" = modelwatch:gitops-candidate
