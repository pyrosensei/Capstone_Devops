# Real rollout and traffic switching

Use a throwaway kind cluster using SignalTrace’s manifests. With blue running, build a second image with a different `APP_REVISION`, tag it `modelwatch:candidate` and load it into the same kind cluster. `/health/ready` returns the image’s revision.

1. Scale blue to two replicas and check the ready pods.
2. Set deployment `modelwatch` container `api` to `modelwatch:candidate`, wait for `kubectl -n modelwatch rollout status deploy/modelwatch` and query readiness. Run `kubectl -n modelwatch rollout undo deploy/modelwatch` and check readiness returns the preceding revision.
3. Apply `kubernetes/strategies/green.yaml` and `preview-service.yaml`. Check the green Service’s revision before switching production traffic with `kubectl -n modelwatch patch svc modelwatch --type=merge -p '{"spec":{"selector":{"slot":"green"}}}'`. Check the main Service now reaches green, then restore blue.
4. Apply `canary-service.yaml`. The canary Service selects both versions. With three ready blue pods and one green pod, make repeated independent requests from inside the cluster and count revisions. Endpoint ratios do not guarantee exact request fractions. Existing connections may stick to a pod. This lab strategy is separate from ingress-weighted production routing.
