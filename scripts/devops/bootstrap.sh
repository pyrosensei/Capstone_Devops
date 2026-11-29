#!/usr/bin/env bash
# Bootstrap tooling and the authenticated, loopback-only Jenkins lab.
set -euo pipefail
cd "$(dirname "$0")/../.."
lab_dir="${SIGNALTRACE_LAB_DIR:-${XDG_STATE_HOME:-$HOME/.local/state}/signaltrace}"
bin_dir="$lab_dir/bin"
umask 077
mkdir -p "$bin_dir"

install_tools() {
  local kind_version=v0.29.0 kubectl_version=v1.33.1 terraform_version=1.12.2 arch
  case "$(uname -m)" in
    x86_64) arch=amd64 ;;
    aarch64) arch=arm64 ;;
    *) printf 'Unsupported CPU: %s\n' "$(uname -m)" >&2; return 1 ;;
  esac
  (
    temp=$(mktemp -d)
    trap 'rm -rf "$temp"' EXIT
    cd "$temp"
    kind_base="https://github.com/kubernetes-sigs/kind/releases/download/$kind_version"
    k8s_base="https://dl.k8s.io/release/$kubectl_version/bin/linux/$arch"
    tf_base="https://releases.hashicorp.com/terraform/$terraform_version"
    tf_zip="terraform_${terraform_version}_linux_${arch}.zip"
    curl -fsSLo "kind-linux-$arch" "$kind_base/kind-linux-$arch"
    curl -fsSLo kind.sha256 "$kind_base/kind-linux-$arch.sha256sum"
    sha256sum -c kind.sha256
    curl -fsSLo kubectl "$k8s_base/kubectl"
    curl -fsSLo kubectl.sha256 "$k8s_base/kubectl.sha256"
    printf '%s  kubectl\n' "$(cat kubectl.sha256)" | sha256sum -c -
    curl -fsSLO "$tf_base/$tf_zip"
    curl -fsSLO "$tf_base/terraform_${terraform_version}_SHA256SUMS"
    awk -v archive="$tf_zip" '$2 == archive {print}' "terraform_${terraform_version}_SHA256SUMS" | sha256sum -c -
    unzip -qo "$tf_zip" terraform
    install -m 755 "kind-linux-$arch" "$bin_dir/kind"
    install -m 755 kubectl terraform "$bin_dir/"
  )
  printf 'Add %s to PATH before running the cluster lab.\n' "$bin_dir"
}

start_jenkins() {
  local name=signaltrace-lab-jenkins password="$lab_dir/jenkins-password"
  if docker container inspect "$name" >/dev/null 2>&1; then
    docker start "$name"
    return
  fi
  local socket=/var/run/docker.sock
  docker info --format '{{.ServerVersion}}' >/dev/null
  if [[ ! -s "$password" ]]; then
    python3 -c 'import secrets; print(secrets.token_urlsafe(32))' > "$password"
  fi
  chmod 644 "$password"
  docker build -f jenkins/Dockerfile -t signaltrace-jenkins:local .
  docker run --detach --name "$name" --group-add "$(stat -c %g "$socket")" \
    -e JAVA_OPTS="-Djenkins.install.runSetupWizard=false" -e SIGNALTRACE_JENKINS_REPO \
    -p 127.0.0.1:18093:8080 -v signaltrace-jenkins-home:/var/jenkins_home \
    --mount "type=bind,source=$socket,target=$socket" \
    --mount "type=bind,source=$password,target=/run/secrets/signaltrace-jenkins-password,readonly" \
    --mount "type=bind,source=$PWD/jenkins/private-lab.groovy,target=/usr/share/jenkins/ref/init.groovy.d/signaltrace.groovy,readonly" \
    signaltrace-jenkins:local
  printf 'Jenkins operator: lab-operator. The password is stored locally at %s.\n' "$password"
}

case "${1:-}" in
  tools) install_tools ;;
  jenkins) start_jenkins ;;
  *) printf 'Usage: bash %s {tools|jenkins}\n' "$0" >&2; exit 2 ;;
esac
