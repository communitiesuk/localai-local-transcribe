resource "aws_kms_key" "uploads_bucket_encryption_key" {
  description         = "Uploads bucket encryption key"
  enable_key_rotation = true
}

