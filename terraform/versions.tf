terraform {
  required_version = ">= 1.5.7"

  required_providers {
    aws = {
      source  = "hashicorp/aws"
      version = ">= 5.0"
    }
  }

  # State backend: values come from config/<env>/config.remote
  # via `terraform init -backend-config=...` in the pipeline.
  backend "s3" {}
}

provider "aws" {
  region = var.region

  # Refuse to run if the credentials belong to any other AWS account.
  allowed_account_ids = [var.aws_account_id]

  # RFC-005 required tags, applied to every resource in this stack.
  default_tags {
    tags = {
      Owner       = var.owner
      ManagedBy   = "terraform"
      GitRepo     = var.git_repo
      Environment = var.environment
      Application = var.application
    }
  }
}
