terraform {
  required_version = ">= 1.5.0"
}

module "kind_cluster" {
  source       = "./modules/kind_cluster"
  cluster_name = var.cluster_name
  config_path  = abspath("${path.module}/../kubernetes/kind-config.yaml")
}
