# Private GitOps lab

Use the isolated `kind-modelwatch-lab` context and an authenticated Argo CD instance. The Application watches `feat/modelwatch` and renders `gitops/overlays/lab`. The overlay overrides the image tag independently of the Kubernetes base used for the imperative rollout lab.

Load the image matching the overlay before syncing. Apply `project.yaml` and then `application.yaml`. The project limits synchronization to the declared Git repository and lab namespace. Capture the observed Git revision, `Synced` and `Healthy`, as well as the actual API readiness response. To prove a Git-driven rollout, build the candidate image with its real `APP_REVISION` and load it into kind under a distinct tag. Commit and push that tag in the overlay. Verify a fresh synchronized revision, rollout health, and the candidate's running readiness revision. Run the GitOps lab after the imperative rollout and undo demonstration so its controllers do not compete.
