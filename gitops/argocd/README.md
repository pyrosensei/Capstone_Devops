# GitOps lab

Apply `application.yaml` to an authenticated Argo CD instance in the isolated kind cluster after the ModelWatch branch is published. Load the referenced image into kind first, or point the Git manifests to an image the cluster can pull. Verify `Synced`, `Healthy`, and the exact linked commit. For a Git-driven change, commit an updated immutable image reference, push, then observe both the synced revision and running readiness revision. Disable automated reconciliation in the isolated lab during imperative rollout and undo demonstrations if they would fight the desired state.
