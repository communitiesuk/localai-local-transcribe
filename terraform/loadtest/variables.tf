variable "ssl_certs_created" {
  description = "Indicates whether ssl certificates have already been manually created"
  type        = bool
  # Starts false for the bootstrap applies that request the certificates. Flip to true once
  # Certificate Manager shows both certificates as Issued, as the README's bootstrap steps say.
  # deploy-base.yml sets TF_VAR_ssl_certs_created=true, so this default only affects ad-hoc runs.
  default = false
}

variable "image_tag" {
  description = "The image tag to be used for all of frontend, backend, and worker"
  type        = string
  default     = "latest"
}

variable "alarm_email_address" {
  description = "Deprecated: Email address to receive CloudWatch alarm notifications"
  type        = string
  sensitive   = true
  default     = null
}

variable "alarm_email_addresses" {
  description = "Email addresses to receive CloudWatch alarm notifications, map of non-sensitive identifier to email address"
  type        = map(string)
  sensitive   = true
  default     = {}
}

variable "maintenance_mode_on" {
  description = "Enable maintenance mode"
  type        = bool
  default     = false
}

variable "loadtest_services_running" {
  description = "Whether the three ECS services should run. False scales them to zero so the environment is cheaper at rest - RDS, the bastion and the NAT gateways are unaffected and keep billing. Set through the deploy workflow's loadtest-services-running input, not by an ad-hoc apply"
  type        = bool
  default     = false
}

variable "frontend_task_desired_count" {
  description = "Target number of frontend tasks when loadtest_services_running is true - matches prod"
  type        = number
  default     = 1
}

variable "backend_task_desired_count" {
  description = "Target number of backend tasks when loadtest_services_running is true - matches prod"
  type        = number
  default     = 1
}

variable "worker_task_desired_count" {
  description = "Target number of worker tasks when loadtest_services_running is true - matches prod"
  type        = number
  default     = 2
}

variable "frontend_task_memory" {
  description = "Memory for the frontend ECS task definition - matches prod"
  type        = number
  default     = 2048
}

variable "backend_task_memory" {
  description = "Memory for the backend ECS task definition - matches prod"
  type        = number
  default     = 8192
}

variable "worker_task_memory" {
  description = "Memory for the worker ECS task definition - matches prod"
  type        = number
  default     = 8192
}

variable "frontend_task_cpu" {
  description = "CPU units for the frontend ECS task definition - matches prod"
  type        = number
  default     = 1024
}

variable "backend_task_cpu" {
  description = "CPU units for the backend ECS task definition - matches prod"
  type        = number
  default     = 4096
}

variable "worker_task_cpu" {
  description = "CPU units for the worker ECS task definition - matches prod"
  type        = number
  default     = 4096
}
