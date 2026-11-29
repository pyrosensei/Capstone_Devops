#!/usr/bin/env bash
source "$(dirname "$0")/common.sh"

serve_fixture bridge
export SIGNALTRACE_JENKINS_REPO="$git_url"
bash scripts/devops/bootstrap.sh jenkins
trap 'docker logs signaltrace-lab-jenkins >"$evidence/jenkins-controller.log" 2>&1; kill "$git_server_pid" 2>/dev/null || true' EXIT
password="$lab/jenkins-password"
python3 scripts/devops/jenkins_check.py "$password" "$evidence" seed
python3 scripts/devops/jenkins_check.py "$password" "$evidence" initial --revision "$APP_REVISION"
printf 'This commit verifies Jenkins SCM polling for run %s.\n' "${GITHUB_RUN_ID:-local}" > "$lab/git-client/.signaltrace-ci-revision"
revision="$(publish_fixture_change .signaltrace-ci-revision 'Publish a second revision for Jenkins polling')"
printf 'Pushed the second commit to the private Git remote: %s\n' "$revision"
python3 scripts/devops/jenkins_check.py "$password" "$evidence" automatic --revision "$revision"
