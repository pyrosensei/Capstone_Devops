variable "cluster_name" {
  type    = string
  default = "modelwatch-lab"
  validation {
    condition     = can(regex("^[a-z][a-z0-9-]{0,39}$", var.cluster_name))
    error_message = "Use a short lowercase DNS label for the kind cluster."
  }
}
