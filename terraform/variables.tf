variable "region" {
  description = "DAZN region for the bucket (eu-central-1, us-east-1 or ap-northeast-1)"
  type        = string
  default     = "eu-central-1"

  validation {
    condition     = contains(["eu-central-1", "us-east-1", "ap-northeast-1"], var.region)
    error_message = "Region must be one of the DAZN regions: eu-central-1, us-east-1, ap-northeast-1."
  }
}

variable "aws_account_id" {
  description = "AWS account this stack may be applied to (provider refuses any other)"
  type        = string

  validation {
    condition     = can(regex("^[0-9]{12}$", var.aws_account_id))
    error_message = "aws_account_id must be a 12-digit AWS account ID."
  }
}

variable "bucket_name" {
  description = "Name of the evidence bucket"
  type        = string
  default     = "dazn-ap-evidence"
}

variable "randylabs_role_arn" {
  description = "RandyLabs IAM role allowed to list the bucket and upload under the RandyLabs/ prefix"
  type        = string
  default     = "arn:aws:iam::211469999676:role/dazn-s3-access"
}

variable "randylabs_prefix" {
  description = "Folder (key prefix) RandyLabs may write to"
  type        = string
  default     = "RandyLabs/"
}

# --- RFC-005 required tags ---

variable "owner" {
  description = "Owner tag: team or person responsible"
  type        = string
}

variable "git_repo" {
  description = "GitRepo tag: repository holding this Terraform"
  type        = string
}

variable "environment" {
  description = "Environment tag"
  type        = string
  default     = "prod"
}

variable "application" {
  description = "Application tag"
  type        = string
  default     = "antipiracy-evidence"
}
