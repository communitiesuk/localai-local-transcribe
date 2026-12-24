variable "environment_name" {
  type        = string
  description = "Name of the environment, used to name resources, for example development"
}

variable "vpc_id" {
  type        = string
  description = "Id of the existing VPC that the evals subnet is created in"
}

variable "vpc_cidr_block" {
  type        = string
  description = "Address range of the existing VPC. The evals subnet is carved out of it"
}

variable "availability_zone" {
  type        = string
  description = "Availability zone the evals subnet is placed in. Evals tasks run once and stop, so one zone is enough"
}

variable "private_route_table_id" {
  type        = string
  description = "Id of the existing route table that sends internet traffic from private subnets to the NAT gateway"
}

variable "ecs_cluster_name" {
  type        = string
  description = "Name of the existing ECS cluster. The promotion Lambda starts the silver transcript task on it"
}

variable "alarm_email_addresses" {
  type        = map(string)
  description = "Map of non-sensitive identifiers to email addresses notified when a quarantine scan does not come back clean"
  sensitive   = true
}

variable "silver_image_tag" {
  type        = string
  description = "Tag of the image in the silver repository that the silver task runs. It is separate from the product image tag, so product deploys do not replace the task definition"
}

variable "azure_apim_tenant_id_parameter_arn" {
  type        = string
  description = "ARN of the SSM parameter containing the Azure APIM tenant ID"
}

variable "azure_apim_client_id_parameter_arn" {
  type        = string
  description = "ARN of the SSM parameter containing the Azure APIM client ID"
}

variable "azure_apim_client_secret_parameter_arn" {
  type        = string
  description = "ARN of the SSM parameter containing the Azure APIM client secret"
}

variable "azure_apim_scope_parameter_arn" {
  type        = string
  description = "ARN of the SSM parameter containing the Azure APIM OAuth scope"
}

variable "secrets_kms_key_arn" {
  type        = string
  description = "ARN of the KMS key encrypting the Azure APIM SSM parameters"
}

variable "evals_image_tags" {
  type = object({
    transcription = string
    summarisation = string
  })
  description = "Immutable image tags for the two evals images. Bias runs the summarisation image."
  default = {
    transcription = "not-built"
    summarisation = "not-built"
  }
}

variable "evals_azure_apim_url" {
  type        = string
  description = "Base URL for the AI Gateway used by the evals tasks"
}
