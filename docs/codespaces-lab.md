# Private Codespaces verification lab

SignalTrace stays in `pyrosensei/Capstone_Devops` on `feat/modelwatch`. Use a single 4-core, 16 GB machine by default. It consumes 4 included compute core-hours per running hour. An 8-core, 32 GB machine consumes 8. Check both included compute and storage and the paid-use stop before creating or resuming a space. Stop the lab when done. Storage still counts while a Codespace is stopped. [GitHub Codespaces billing](https://docs.github.com/en/billing/concepts/product-billing/github-codespaces)

The dev container adds a private Docker engine and Python 3.11. GitHub Actions continues to run lint, unit/API and Docker smoke for each push from the standard hosted runner. Kubernetes, Jenkins, SonarQube, and the other interactive lab steps use Codespaces. Infrastructure ports are loopback-bound and the dev container ignores automatic forwarding. Use an authenticated SSH tunnel if a browser needs one of these ports. Public deployment stays paused. [Forwarding ports](https://docs.github.com/en/codespaces/developing-in-a-codespace/forwarding-ports-in-your-codespace)

## Start an authorized lab

```bash
gh codespace list --json name,state,repository,gitStatus,machineName
gh api -X GET repos/pyrosensei/Capstone_Devops/codespaces/machines -f ref=feat/modelwatch
gh codespace create -R pyrosensei/Capstone_Devops -b feat/modelwatch \
  -m standardLinux32gb -d 'SignalTrace private lab' --idle-timeout 10m \
  --retention-period 24h --default-permissions
gh codespace ssh -c "$SIGNALTRACE_CODESPACE"
```

Set `SIGNALTRACE_CODESPACE` to the assigned Codespace name. Reuse an existing matching space if its working tree and machine are suitable. Execute the rest of this guide inside its repository checkout. Keep evidence under your local lab state directory until reviewed and strip authentication headers and environment values before adding any evidence to Git.

```bash
git status -sb
git rev-parse HEAD
docker version
python3.11 -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements.lock -r requirements-dev.txt ansible-core
bash scripts/codespaces-lab.sh tools
export PATH="${XDG_STATE_HOME:-$HOME/.local/state}/signaltrace/bin:$PATH"
docker compose up --build --wait api
python scripts/smoke.py
```

## Jenkins

Run `bash scripts/codespaces-lab.sh jenkins`. The controller starts on `127.0.0.1:18093` and creates the `signaltrace-ci` Pipeline-from-SCM job. The random `lab-operator` password is stored in the protected local state directory. It is mounted as a file for first startup. Check that anonymous API access is rejected before forwarding the port through SSH. The Docker socket grants the controller build access to the dedicated lab engine.

Seed the job once after sign-in. After a distinct source push to `feat/modelwatch`, record the next build's SCM cause, checked-out commit, result, test artifacts, Docker HTTP smoke and Trivy output. An automatic build proving all these stages must actually finish. A manual seed or GitHub Actions result does not prove Jenkins polling. Run SonarQube separately if the scanner/server integration is unavailable in Jenkins. Archive only summaries scrubbed of credentials. [Jenkins pipeline guide](https://www.jenkins.io/doc/book/pipeline/)

## Terraform, Ansible, Kubernetes and GitOps

```bash
terraform -chdir=terraform init -input=false
terraform -chdir=terraform validate
terraform -chdir=terraform plan -out=lab.tfplan
terraform -chdir=terraform apply lab.tfplan
export ANSIBLE_CONFIG="$PWD/ansible/ansible.cfg"
APP_REVISION=$(git rev-parse HEAD) ansible-playbook -i ansible/inventory.ini \
  ansible/playbooks/k8s-deploy.yml
kubectl --context kind-modelwatch-lab -n modelwatch get deploy,pods,pvc,svc
```

Follow [deployment verification](deployment-strategy.md) to load a distinct candidate image and run `scripts/strategy-demo.sh`. Record the stable SHA, candidate SHA, rollback response, blue-green switch and canary counts. Exercise the observer ServiceAccount with `kubectl auth can-i`. Generate fresh workload in the cluster and check collector output separately from application stdout.

Install Argo CD only after the imperative rollout experiment. Verify the application against [the GitOps manifest](../gitops/argocd/application.yaml). Record a baseline sync and Health status, then a second observed Git revision and the corresponding live deployment change. Keep Argo CD's API private. GitOps uses the isolated lab and the loaded image, so it does not need a paid registry or cloud deployment. Use the [Argo CD getting-started guide](https://argo-cd.readthedocs.io/en/stable/getting_started/).

Finish by copying sanitized evidence out of the Codespace. From your terminal, run `gh codespace stop -c "$SIGNALTRACE_CODESPACE"` to stop compute use.
