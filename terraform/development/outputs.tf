output "public_subnet_ids" {
  value       = module.networking.public_subnets[*].id
  description = "The ids of the public subnets"
}

output "vpc_id" {
  value       = module.networking.vpc.id
  description = "The id of the vpc"
}

output "load_balancer_dns_name" {
  value       = module.frontdoor.load_balancer.dns_name
  description = "The domain name of the application load balancer"
}

output "cloudfront_dns_name" {
  value       = module.frontdoor.cloudfront_dns_name
  description = "The domain name of the cloudfront distribution"
}

output "cloudfront_certificate_validation" {
  value       = module.certificates.cloudfront_certificate_validation
  description = "The domain validation objects for the cloudfront certificate"
}

output "load_balancer_certificate_validation" {
  value       = module.certificates.load_balancer_certificate_validation
  description = "The domain validation objects for the load balancer certificate"
}

output "nat_gateway_ip" {
  value       = module.networking.nat_gateway_ips
  description = "The IP address of the NAT gateway"
}

output "app_config_application_id" {
  value       = module.app_config.application_id
  description = "The id of the AppConfig application"
}

output "app_config_environment_id" {
  value       = module.app_config.environment_id
  description = "The id of the AppConfig environment"
}

output "app_config_configuration_profile_id" {
  value       = module.app_config.configuration_profile_id
  description = "The id of the AppConfig configuration profile"
}

output "app_config_deployment_strategy_id" {
  value       = module.app_config.deployment_strategy_id
  description = "The id of the AppConfig deployment strategy"
}

output "app_config_kms_key_arn" {
  value       = module.app_config.kms_key_arn
  description = "The ARN of the KMS key used to encrypt AppConfig hosted configuration data"
}

output "evals_assets_uploader_role_arn" {
  value       = module.evals.assets_uploader_role_arn
  description = "The ARN of the role used to upload pinned models and public datasets to the evals assets bucket"
}
