locals {
  bucket_arn = "arn:aws:s3:::${var.bucket_name}"
}

# Bucket policy from the request: RandyLabs can list the bucket and upload
# only under RandyLabs/. They cannot read, download or delete objects.
data "aws_iam_policy_document" "randylabs" {
  statement {
    sid       = "RandyLabsList"
    effect    = "Allow"
    actions   = ["s3:ListBucket", "s3:GetBucketLocation"]
    resources = [local.bucket_arn]

    principals {
      type        = "AWS"
      identifiers = [var.randylabs_role_arn]
    }
  }

  statement {
    sid       = "RandyLabsWrite"
    effect    = "Allow"
    actions   = ["s3:PutObject", "s3:PutObjectAcl"]
    resources = ["${local.bucket_arn}/${var.randylabs_prefix}*"]

    principals {
      type        = "AWS"
      identifiers = [var.randylabs_role_arn]
    }
  }
}

module "evidence_bucket" {
  source  = "terraform-aws-modules/s3-bucket/aws"
  version = "~> 4.0"

  bucket = var.bucket_name

  # Private bucket.
  block_public_acls       = true
  block_public_policy     = true
  ignore_public_acls      = true
  restrict_public_buckets = true

  # DAZN owns every object, even ones RandyLabs uploads. ACLs are disabled,
  # so RandyLabs must not send any ACL header other than bucket-owner-full-control.
  control_object_ownership = true
  object_ownership         = "BucketOwnerEnforced"

  # SSE-S3 so the external role needs no KMS key permissions.
  server_side_encryption_configuration = {
    rule = {
      apply_server_side_encryption_by_default = {
        sse_algorithm = "AES256"
      }
    }
  }

  # Keep previous versions of evidence if a file is overwritten.
  versioning = {
    enabled = true
  }

  attach_policy                         = true
  policy                                = data.aws_iam_policy_document.randylabs.json
  attach_deny_insecure_transport_policy = true # HTTPS only
}
