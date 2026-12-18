resource "aws_kms_key" "uploads_bucket_encryption_key" {
  description             = "Uploads bucket encryption key"
  enable_key_rotation     = true
  rotation_period_in_days = 180

  # Prevent deleting the key as it would render the uploads bucket unreadable
  lifecycle {
    prevent_destroy = true
  }
}

