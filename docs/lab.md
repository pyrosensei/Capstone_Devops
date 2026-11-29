# Lab operation and evidence

## Local services

Use `docker compose up --build --wait api` for the app. To enable private observability, create a random token in `monitoring/secrets/metrics_token` and export the matching `METRICS_TOKEN`. Launch `docker compose --profile observability up --wait`. Prometheus binds to localhost port 9095 and Grafana to localhost port 3005. Set `GRAFANA_PASSWORD` privately. The dashboards monitor HTTP requests, errors, latency, process CPU and memory, scrape health, predicted risk and drift warnings.

Use `docker compose -f docker-compose.yml -f docker-compose.logging.yml up --wait` to send Docker records to Fluentd. Inspect `docker compose -f docker-compose.yml -f docker-compose.logging.yml logs fluentd` for `api_request`. Container health and log delivery evidence should come from actual queries.

To enable lab policy CRUD, set `POLICY_DB=/data/policies.sqlite` and a unique `OPERATOR_PASSWORD` of at least 16 characters before launch.

## Cluster

```sh
terraform -chdir=terraform init
terraform -chdir=terraform validate
terraform -chdir=terraform plan -out=cluster.tfplan
terraform -chdir=terraform apply cluster.tfplan
cd ansible
ansible-playbook playbooks/k8s-deploy.yml
```

The default context is `kind-modelwatch-lab`. A Secret named `modelwatch-credentials` in namespace `modelwatch` can provide `METRICS_TOKEN` and `OPERATOR_PASSWORD`. Generate values privately. The PVC holds policy rules only. The ML artifact ships inside the image.

[Kubernetes rollout and traffic strategy](deployment-strategy.md) · [Jenkins](jenkins-setup.md) · [Argo CD](../gitops/argocd/README.md)
