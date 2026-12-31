terraform {
  required_version = "~>1.14.0"

  required_providers {
    aws = {
      source  = "hashicorp/aws"
      version = "= 6.68.0"
    }
  }

  backend "s3" {
    bucket       = "local-transcribe-tfstate-development"
    use_lockfile = true
    encrypt      = true
    key          = "local-transcribe-infra-development"
    region       = "eu-west-2"
  }
}

locals {
  environment_name = "development"
  aws_region       = "eu-west-2"
  multi_az         = false

  frontend_port               = 3000
  backend_port                = 8080
  database_port               = 5432
  max_transcription_processes = 1
  max_llm_proccesses          = 1

  database_username = "postgres"

  app_host                  = "development.local-transcribe.test.communities.gov.uk"
  load_balancer_domain_name = "lb.development.local-transcribe.test.communities.gov.uk"

  cloudwatch_log_expiration_days = 90
  access_s3_log_expiration_days  = 365
  database_allocated_storage     = 50
}

provider "aws" {
  region = "eu-west-2"
}

provider "aws" {
  alias  = "us-east-1"
  region = "us-east-1"
}

data "aws_iam_roles" "developer" {
  name_regex  = "^AWSReservedSSO_developer_role_.*$"
  path_prefix = "/aws-reserved/sso.amazonaws.com/eu-west-2/"
}

module "account_baseline" {
  source = "../modules/account_baseline"

  providers = {
    aws.us-east-1 = aws.us-east-1
  }
}

module "networking" {
  source                       = "../modules/networking"
  vpc_cidr_block               = "10.1.0.0/16"
  environment_name             = local.environment_name
  number_of_availability_zones = 2
  number_of_isolated_subnets   = 2 # RDS requires there to be 2 subnets in different AZs even when multi-AZ is disabled

  vpc_flow_cloudwatch_log_expiration_days = local.cloudwatch_log_expiration_days
}

module "evals" {
  source = "../modules/evals"

  environment_name       = local.environment_name
  vpc_id                 = module.networking.vpc.id
  vpc_cidr_block         = module.networking.vpc.cidr_block
  availability_zone      = module.networking.private_subnets[0].availability_zone
  private_route_table_id = module.networking.private_route_table_id
  ecs_cluster_name       = module.ecs.ecs_cluster_name
  alarm_email_addresses  = var.alarm_email_addresses
  # No silver container image has been built yet. The silver image ticket builds it. Until then
  # a started task fails when ECS cannot pull this tag.
  silver_image_tag = "not-built"

  azure_apim_tenant_id_parameter_arn     = module.secrets.azure_apim_tenant_id_arn
  azure_apim_client_id_parameter_arn     = module.secrets.azure_apim_client_id_arn
  azure_apim_client_secret_parameter_arn = module.secrets.azure_apim_client_secret_arn
  azure_apim_scope_parameter_arn         = module.secrets.azure_apim_scope_arn
  secrets_kms_key_arn                    = module.secrets.secrets_kms_key_arn
  assets_uploader_principal_arn          = one(data.aws_iam_roles.developer.arns)
}

module "frontdoor" {
  source = "../modules/frontdoor"

  providers = {
    aws.us-east-1 = aws.us-east-1
  }

  ssl_certs_created = var.ssl_certs_created
  environment_name  = local.environment_name
  public_subnet_ids = module.networking.public_subnets[*].id
  vpc_id            = module.networking.vpc.id
  frontend_port     = local.frontend_port
  cloudfront_domain_names = [
    local.app_host,
  ]
  load_balancer_domain_name      = local.load_balancer_domain_name
  cloudfront_certificate_arn     = module.certificates.cloudfront_certificate_arn
  load_balancer_certificate_arn  = module.certificates.load_balancer_certificate_arn
  cloudwatch_log_expiration_days = local.cloudwatch_log_expiration_days

  use_aws_shield_advanced = true
  maintenance_mode_on     = var.maintenance_mode_on
  enable_oidc_auth        = true
  ip_allowlist = [
    # Softwire
    "31.221.86.178/32",
    "167.98.33.82/32",
    "87.224.105.250/32",
    "87.224.116.242/32",
    "45.150.142.210/32",
    # MHCLG
    "4.158.35.41/32",
  ]

  app_host                                = local.app_host
  internal_access_oidc_client_id_name     = module.secrets.internal_access_oidc_client_id_name
  internal_access_oidc_client_secret_name = module.secrets.internal_access_oidc_client_secret_name

}

module "certificates" {
  source = "../modules/certificates"

  providers = {
    aws.us-east-1 = aws.us-east-1
  }

  cloudfront_domain_name    = local.app_host
  load_balancer_domain_name = local.load_balancer_domain_name
}

module "ecr" {
  source = "../modules/ecr"

  environment_name      = local.environment_name
  image_retention_count = 10
}

module "github_actions_access" {
  source = "../modules/github_actions_access"

  environment_name                   = local.environment_name
  deployment_branch                  = "development"
  allow_plan_from_pull_requests      = true
  push_frontend_ecr_image_policy_arn = module.ecr.push_frontend_ecr_image_policy_arn
  push_backend_ecr_image_policy_arn  = module.ecr.push_backend_ecr_image_policy_arn
  push_worker_ecr_image_policy_arn   = module.ecr.push_worker_ecr_image_policy_arn
  app_config_deploy_policy_arn       = module.app_config.deploy_policy_arn
}

module "secrets" {
  source = "../modules/secrets"

  environment_name = local.environment_name

  frontend_task_execution_role_arn = module.ecs.frontend_execution_task_arn
  frontend_task_execution_role_id  = module.ecs.frontend_execution_task_id
  backend_task_execution_role_arn  = module.ecs.backend_execution_task_arn
  backend_task_execution_role_id   = module.ecs.backend_execution_task_id
  worker_task_execution_role_arn   = module.ecs.worker_execution_task_arn
  worker_task_execution_role_id    = module.ecs.worker_execution_task_id

}

module "bastion" {
  source = "../modules/bastion"

  bastion_subnet_ids = module.networking.private_subnets[*].id
  environment_name   = local.environment_name
  main_vpc_id        = module.networking.vpc.id
  vpc_cidr_block     = module.networking.vpc.cidr_block

  bastion_ssm_patch_cloudwatch_log_expiration_days = local.cloudwatch_log_expiration_days
}

module "database" {
  source = "../modules/rds"

  environment_name        = local.environment_name
  database_username       = local.database_username
  database_password       = module.secrets.database_password.result
  database_port           = local.database_port
  allocated_storage       = local.database_allocated_storage
  backup_retention_period = 7
  db_subnet_group_name    = module.networking.db_subnet_group_name
  instance_class          = "db.t4g.small"
  multi_az                = local.multi_az
  vpc_id                  = module.networking.vpc.id
  backend_task_role_name  = module.ecs.backend_task_role_name
  worker_task_role_name   = module.ecs.worker_task_role_name
  bastion_group_id        = module.bastion.security_group_id
}

module "sqs" {
  source           = "../modules/sqs"
  environment_name = local.environment_name

  worker_task_role_name  = module.ecs.worker_task_role_name
  backend_task_role_name = module.ecs.backend_task_role_name
}

module "ecs" {
  source = "../modules/ecs"

  environment_name            = local.environment_name
  frontend_task_desired_count = 1
  backend_task_desired_count  = 1
  worker_task_desired_count   = 1
  frontend_port               = local.frontend_port
  backend_port                = local.backend_port

  database_port     = local.database_port
  database_host     = module.database.database_url
  database_name     = module.database.database_name
  database_username = local.database_username

  lb_target_group_arn  = module.frontdoor.load_balancer.target_group_arn
  lb_security_group_id = module.frontdoor.load_balancer.security_group_id
  db_security_group_id = module.database.rds_security_group_id
  bastion_sg_id        = module.bastion.security_group_id
  environment          = "development"
  data_s3_bucket_name  = module.uploads_bucket.bucket_name
  private_subnet_ids   = module.networking.private_subnets[*].id
  vpc_id               = module.networking.vpc.id
  app_url              = local.app_host

  app_config_application_id           = module.app_config.application_id
  app_config_environment_id           = module.app_config.environment_id
  app_config_configuration_profile_id = module.app_config.configuration_profile_id
  app_config_read_policy_arn          = module.app_config.read_policy_arn

  frontend_image_name = "${module.ecr.ecr_frontend_repository_url}:${var.image_tag}"
  backend_image_name  = "${module.ecr.ecr_backend_repository_url}:${var.image_tag}"
  worker_image_name   = "${module.ecr.ecr_worker_repository_url}:${var.image_tag}"

  llm_queue_name                      = module.sqs.llm_queue_name
  llm_deadletter_queue_name           = module.sqs.llm_deadletter_queue_name
  transcription_queue_name            = module.sqs.transcription_queue_name
  transcription_deadletter_queue_name = module.sqs.transcription_deadletter_queue_name

  max_llm_processes           = local.max_llm_proccesses
  max_transcription_processes = local.max_transcription_processes
  alb_arn                     = module.frontdoor.load_balancer.arn
  oidc_issuer                 = module.frontdoor.oidc_issuer
  oidc_client_id_name         = module.secrets.internal_access_oidc_client_id_name
  aws_region                  = local.aws_region
  lb_listener_exists          = var.ssl_certs_created

  azure_apim_tenant_id_arn        = module.secrets.azure_apim_tenant_id_arn
  azure_apim_url                  = "https://api.azc.test.communities.gov.uk/localtranscribe/"
  azure_apim_client_id_arn        = module.secrets.azure_apim_client_id_arn
  azure_apim_client_secret_arn    = module.secrets.azure_apim_client_secret_arn
  azure_apim_scope_arn            = module.secrets.azure_apim_scope_arn
  azure_apim_subscription_key_arn = module.secrets.azure_apim_subscription_key_arn
  sentry_dsn_arn                  = module.secrets.sentry_dsn_arn

  govnotify_api_key_arn                            = module.secrets.govnotify_api_key_arn
  govnotify_invite_template_id_arn                 = module.secrets.govnotify_invite_template_id_arn
  govnotify_invite_no_organisation_template_id_arn = module.secrets.govnotify_invite_no_organisation_template_id_arn
}

module "uploads_bucket" {
  source = "../modules/uploads_bucket"

  app_host                      = local.app_host
  environment_name              = local.environment_name
  access_s3_log_expiration_days = local.access_s3_log_expiration_days
  force_destroy                 = false
  worker_task_role_name         = module.ecs.worker_task_role_name
  backend_task_role_name        = module.ecs.backend_task_role_name
}

module "app_config" {
  source = "../modules/app_config"

  environment_name = local.environment_name
}

module "monitoring" {
  source = "../modules/monitoring"

  providers = {
    aws.us-east-1 = aws.us-east-1
  }

  environment_name                    = local.environment_name
  cloudwatch_log_expiration_days      = local.cloudwatch_log_expiration_days
  alarm_email_addresses               = var.alarm_email_addresses
  alb_name                            = module.frontdoor.load_balancer.name
  alb_arn_suffix                      = module.frontdoor.load_balancer.arn_suffix
  alb_target_group_arn_suffix         = module.frontdoor.load_balancer.target_group_arn_suffix
  ecs_cluster_name                    = module.ecs.ecs_cluster_name
  ecs_service_names                   = [module.ecs.frontend_service_name, module.ecs.backend_service_name, module.ecs.worker_service_name]
  ecs_cluster_arn                     = module.ecs.ecs_cluster_arn
  database_allocated_storage          = local.database_allocated_storage
  database_identifier                 = module.database.database_identifier
  waf_acl_name                        = module.frontdoor.waf_acl_name
  llm_deadletter_queue_name           = module.sqs.llm_deadletter_queue_name
  transcription_deadletter_queue_name = module.sqs.transcription_deadletter_queue_name
  backend_log_group_name              = module.ecs.backend_log_group_name
  worker_log_group_name               = module.ecs.worker_log_group_name

}
