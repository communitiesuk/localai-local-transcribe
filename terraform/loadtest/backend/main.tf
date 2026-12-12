terraform {
  required_version = "~>1.14.0"

  required_providers {
    aws = {
      source  = "hashicorp/aws"
      version = "= 6.68.0"
    }
  }

  # This block creates the bucket it points at - see the README's "Bootstrapping the Terraform backend"
  backend "s3" {
    bucket       = "local-transcribe-tfstate-loadtest"
    use_lockfile = true
    encrypt      = true
    key          = "local-transcribe-state-infra-loadtest"
    region       = "eu-west-2"
  }
}

provider "aws" {
  region = "eu-west-2"
}

module "terraform_backend" {
  source           = "../../modules/terraform_backend"
  environment_name = "loadtest"
}
