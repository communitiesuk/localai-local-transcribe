# Holds the image for the silver transcript task. Tags cannot be overwritten, and images
# are encrypted and scanned on push, the same as the product repositories. Nothing pushes
# to it yet. AIILG-1310 builds and pushes the image.
resource "aws_ecr_repository" "silver" {
  name                 = "${var.environment_name}-evals-silver"
  image_tag_mutability = "IMMUTABLE"

  encryption_configuration {
    encryption_type = "KMS"
  }

  image_scanning_configuration {
    scan_on_push = true
  }
}
