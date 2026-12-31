variable "environment_name" {
  description = "must be one of: development, staging, production, or loadtest"
  type        = string
  validation {
    condition     = contains(["development", "staging", "production", "loadtest"], var.environment_name)
    error_message = "Environment must be one of: development, staging, production, loadtest"
  }
}

variable "alarm_email_addresses" {
  description = "Email addresses to receive CloudWatch alarm notifications, map of non-sensitive identifier to email address"
  type        = map(string)
}

variable "cloudwatch_log_expiration_days" {
  type        = number
  description = "Number of days to retain cloudwatch logs for"
}

variable "access_s3_log_expiration_days" {
  type        = number
  description = "The number of days to retain s3 access logs"
  default     = 365
}

variable "ecs_cluster_name" {
  description = "Name of ECS cluster to create alarms for"
  type        = string
}

variable "ecs_cluster_arn" {
  description = "Arn of ECS cluster to create alarms for"
  type        = string
}

variable "ecs_service_names" {
  description = "Names of ECS service to create alarms for"
  type        = list(string)
}

variable "database_identifier" {
  description = "Identifier of DB instance to create alarms for"
  type        = string
}

variable "database_allocated_storage" {
  description = "Allocated storage of RDS instance to create alarms for"
  type        = number
}

variable "alb_name" {
  description = "Name of ALB to create alarms for"
  type        = string
}

variable "alb_arn_suffix" {
  description = "ARN suffix of ALB to create alarms for"
  type        = string
}

variable "alb_target_group_arn_suffix" {
  description = "ARN suffix of target group of ALB to create alarms for"
  type        = string
}

variable "waf_acl_name" {
  description = "Name of WAF web ACL to create alarms for"
  type        = string
}

variable "transcription_deadletter_queue_name" {
  description = "Name of the SQS queue for transcriptions, to create alarms for"
  type        = string
}

variable "llm_deadletter_queue_name" {
  description = "Name of the SQS queue for LLM processing, to create alarms for"
  type        = string
}

variable "worker_log_group_name" {
  description = "CloudWatch log group name for worker ECS service logs"

  type = string
}

variable "backend_log_group_name" {
  description = "CloudWatch log group name for backend ECS service logs"

  type = string
}

variable "abort_incomplete_multipart_upload_days" {
  type        = number
  description = "Days after initiation to abort incomplete multipart uploads."
  default     = 7
}

variable "worker_job_failure_rate_threshold" {
  description = "Worker job failure rate (%) per 15-minute window above which a window counts as breaching"
  type        = number
  default     = 25
}

variable "worker_job_failure_rate_min_jobs" {
  description = "Minimum real jobs (started - requeued) in a 15-minute window before the failure rate is evaluated"
  type        = number
  default     = 4
}

variable "worker_job_failure_count_threshold" {
  description = "Worker job failures per 15-minute window at or above which a window counts as breaching"
  type        = number
  default     = 3
}