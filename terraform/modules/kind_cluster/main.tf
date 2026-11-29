resource "terraform_data" "cluster" {
  input = {
    name   = var.cluster_name
    config = var.config_path
  }

  provisioner "local-exec" {
    command = "kind get clusters | grep -Fxq \"$CLUSTER\" || kind create cluster --name \"$CLUSTER\" --config \"$CONFIG\""
    environment = {
      CLUSTER = self.input.name
      CONFIG  = self.input.config
    }
  }
}

output "kube_context" {
  value = "kind-${terraform_data.cluster.output.name}"
}
