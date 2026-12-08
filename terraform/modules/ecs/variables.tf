variable "environment_name" {
  description = "must be one of: development, staging, production, or loadtest"
  type        = string
  validation {
    condition     = contains(["development", "staging", "production", "loadtest"], var.environment_name)
    error_message = "Environment must be one of: development, staging, production, loadtest"
  }
}

variable "frontend_task_desired_count" {
  description = "target number of frontend tasks to deploy"
  type        = number
}

variable "backend_task_desired_count" {
  description = "target number of backend tasks to deploy"
  type        = number
}

variable "worker_task_desired_count" {
  description = "target number of worker tasks to deploy"
  type        = number
}

variable "allow_exec" {
  description = "whether to enable AWS ECS Exec on the instance"
  type        = bool
  default     = true
}

variable "frontend_port" {
  description = "The network port the frontend runs on"
  type        = number
}

variable "backend_port" {
  description = "The network port the backend runs on"
  type        = number
}

variable "database_host" {
  description = "Primary database host"
  type        = string
}

variable "database_name" {
  description = "Database name"
  type        = string
}

variable "database_username" {
  description = "The username for the database"
  type        = string
}

variable "database_port" {
  description = "The port for the database"
  type        = number
}

variable "lb_target_group_arn" {
  description = "ARN of the main load balancer target group"
  type        = string
}

variable "lb_security_group_id" {
  description = "id of the load balancer security group"
  type        = string
}

variable "db_security_group_id" {
  description = "id of the database security group"
  type        = string
}

variable "private_subnet_ids" {
  description = "List of subnet ids to deploy the task to"
  type        = list(string)
}

variable "vpc_id" {
  description = "id of the VPC"
  type        = string
}

variable "app_url" {
  description = "Application public facing url"
  type        = string
}

variable "max_transcription_processes" {
  description = "maximum number of transcription processes to run"
  type        = number
}

variable "max_llm_processes" {
  description = "maximum number of llm processes to run"
  type        = number
}

variable "frontend_image_name" {
  description = "name of the frontend docker image to deploy"
  type        = string
}

variable "backend_image_name" {
  description = "name of the backend docker image to deploy"
  type        = string
}

variable "worker_image_name" {
  description = "name of the worker docker image to deploy"
  type        = string
}

variable "transcription_queue_name" {
  description = "name of transcription sqs queue"
  type        = string
}

variable "transcription_deadletter_queue_name" {
  description = "name of transcription deadletter sqs queue"
  type        = string
}

variable "llm_queue_name" {
  description = "name of llm sqs queue"
  type        = string
}

variable "llm_deadletter_queue_name" {
  description = "name of llm deadletter sqs queue"
  type        = string
}

variable "frontend_task_cpu" {
  description = "CPU units for the frontend ECS task definition"
  type        = number
  default     = 256
}

variable "backend_task_cpu" {
  description = "CPU units for the backend ECS task definition"
  type        = number
  default     = 256
}

variable "worker_task_cpu" {
  description = "CPU units for the worker ECS task definition"
  type        = number
  default     = 2048
}

variable "frontend_task_memory" {
  description = "Memory for the frontend ECS task definition"
  type        = number
  default     = 512
}

variable "backend_task_memory" {
  description = "Memory for the backend ECS task definition"
  type        = number
  default     = 1024
}

variable "worker_task_memory" {
  description = "Memory for the worker ECS task definition"
  type        = number
  default     = 4096
}

variable "alb_arn" {
  description = "ARN of the Application Load Balancer, used for JWT signer validation"
  type        = string
}

variable "oidc_issuer" {
  description = "OIDC issuer URL, used for JWT issuer validation"
  type        = string
}

variable "oidc_client_id_name" {
  description = "SSM parameter name for the OIDC client ID, used by the frontend to validate the client_id claim in the ALB JWT"
  type        = string
}

variable "aws_region" {
  description = "AWS region, used to construct the ALB public key endpoint URL"
  type        = string
}

variable "azure_apim_tenant_id_arn" {
  description = "ARN of the SSM parameter containing the Azure APIM tenant ID"
  type        = string
}

variable "azure_apim_url" {
  description = "Base URL for Azure APIM"
  type        = string
}

variable "azure_apim_client_id_arn" {
  description = "ARN of the SSM parameter containing the Azure APIM client ID"
  type        = string
}

variable "azure_apim_client_secret_arn" {
  description = "ARN of the SSM parameter containing the Azure APIM client secret"
  type        = string
}

variable "azure_apim_scope_arn" {
  description = "ARN of the SSM parameter containing the Azure APIM OAuth scope"
  type        = string
}

variable "azure_apim_subscription_key_arn" {
  description = "ARN of the SSM parameter containing the Azure APIM subscription key"
  type        = string
}

variable "sentry_dsn_arn" {
  description = "ARN of the SSM parameter containing the Sentry DSN. Null injects no Sentry DSN into any task"
  type        = string
  default     = null
  # loadtest must have no Sentry wiring on any of the three tasks. The SSM parameter always exists
  # holding "placeholder", and sentry_sdk.init("placeholder") is not a no-op, so the only safe
  # setting is to inject nothing at all. Fail the plan rather than let this regress silently.
  validation {
    condition     = var.environment_name != "loadtest" || var.sentry_dsn_arn == null
    error_message = "sentry_dsn_arn must be null for loadtest: that environment has no Sentry wiring."
  }
}

variable "email_service" {
  description = "Value of EMAIL_SERVICE on the backend task: gov_notify or local"
  type        = string
  default     = "gov_notify"
  validation {
    condition     = contains(["gov_notify", "local"], var.email_service)
    error_message = "email_service must be one of: gov_notify, local"
  }
}

variable "govnotify_api_key_arn" {
  description = "ARN of the SSM parameter containing the GovNotify API key"
  type        = string
}

variable "govnotify_invite_template_id_arn" {
  description = "ARN of the SSM parameter containing the GovNotify invite template ID"
  type        = string
}

variable "govnotify_invite_no_organisation_template_id_arn" {
  description = "ARN of the SSM parameter containing the GovNotify invite no organisation template ID"
  type        = string
}

variable "lb_listener_exists" {
  description = "Indicates whether the load balancer listener has been created"
  type        = bool
  default     = false
}

variable "bastion_sg_id" {
  description = "id of the bastion security group, used to allow direct access for testing"
  type        = string
}

variable "environment" {
  description = "the environment name passed to the frontend container"
  type        = string
}

variable "data_s3_bucket_name" {
  description = "name of the S3 bucket for data storage"
  type        = string
}

variable "app_config_application_id" {
  description = "ID of the AppConfig application to prefetch on agent startup"
  type        = string
}

variable "app_config_environment_id" {
  description = "ID of the AppConfig environment to prefetch on agent startup"
  type        = string
}

variable "app_config_configuration_profile_id" {
  description = "ID of the AppConfig configuration profile to prefetch on agent startup"
  type        = string
}

variable "app_config_read_policy_arn" {
  description = "ARN of the IAM policy granting the backend task read access to AppConfig"
  type        = string
}
