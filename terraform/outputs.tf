output "bucket_name" {
  value = module.evidence_bucket.s3_bucket_id
}

output "bucket_arn" {
  value = module.evidence_bucket.s3_bucket_arn
}

output "bucket_region" {
  value = module.evidence_bucket.s3_bucket_region
}

output "randylabs_upload_path" {
  description = "Share this with RandyLabs"
  value       = "s3://${module.evidence_bucket.s3_bucket_id}/${var.randylabs_prefix}"
}
