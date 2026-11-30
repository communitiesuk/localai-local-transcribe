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

# Kept for the same 365 days as the product task logs, and encrypted with its own key.
module "silver_log_group" {
  source             = "../encrypted_log_group"
  log_group_name     = "${var.environment_name}-evals-silver"
  log_retention_days = 365
}

data "aws_iam_policy_document" "silver_task_assume" {
  statement {
    actions = ["sts:AssumeRole"]
    principals {
      type        = "Service"
      identifiers = ["ecs-tasks.amazonaws.com"]
    }
  }
}

# Used by ECS itself to start the task. It pulls this repository's image and writes the
# task logs. The product execution role grants the same use of the log group key.
resource "aws_iam_role" "silver_execution" {
  name               = local.silver_execution_role_name
  assume_role_policy = data.aws_iam_policy_document.silver_task_assume.json
}

data "aws_iam_policy_document" "silver_execution" {
  statement {
    sid       = "GetImageRegistryToken"
    actions   = ["ecr:GetAuthorizationToken"]
    resources = ["*"]
  }

  statement {
    sid = "PullSilverImage"
    actions = [
      "ecr:BatchGetImage",
      "ecr:GetDownloadUrlForLayer",
    ]
    resources = [aws_ecr_repository.silver.arn]
  }

  statement {
    sid = "WriteTaskLogs"
    actions = [
      "logs:CreateLogStream",
      "logs:PutLogEvents",
    ]
    resources = ["${module.silver_log_group.log_group_arn}:*"]
  }

  statement {
    sid = "UseLogGroupKey"
    actions = [
      "kms:Encrypt",
      "kms:ReEncrypt*",
      "kms:Decrypt",
      "kms:GenerateDataKey*",
      "kms:Describe*",
    ]
    resources = [module.silver_log_group.kms_key_arn]
    condition {
      test     = "StringEquals"
      variable = "kms:ViaService"
      values   = ["logs.${data.aws_region.current.region}.amazonaws.com"]
    }
  }
}

resource "aws_iam_role_policy" "silver_execution" {
  name   = local.silver_execution_role_name
  role   = aws_iam_role.silver_execution.id
  policy = data.aws_iam_policy_document.silver_execution.json
}

# Used by the code inside the container. It reads the recording and writes the draft
# transcript into assets, and publishes the alert that the draft is ready.
resource "aws_iam_role" "silver_task" {
  name               = local.silver_task_role_name
  assume_role_policy = data.aws_iam_policy_document.silver_task_assume.json
}

data "aws_iam_policy_document" "silver_task" {
  statement {
    sid = "ReadAndWriteAssets"
    actions = [
      "s3:GetObject",
      "s3:PutObject",
    ]
    resources = ["${local.assets_bucket_arn}/*"]
  }

  statement {
    sid = "UseEvalsKeyForAssets"
    actions = [
      "kms:Decrypt",
      "kms:GenerateDataKey",
    ]
    resources = [aws_kms_key.evals.arn]
    condition {
      test     = "StringLike"
      variable = "kms:ViaService"
      values   = ["s3.${data.aws_region.current.region}.amazonaws.com"]
    }
  }

  statement {
    sid       = "PublishSilverAlert"
    actions   = ["sns:Publish"]
    resources = [aws_sns_topic.silver_alerts.arn]
  }

  statement {
    sid = "UseEvalsKeyForAlerts"
    actions = [
      "kms:Decrypt",
      "kms:GenerateDataKey",
    ]
    resources = [aws_kms_key.evals.arn]
    condition {
      test     = "StringLike"
      variable = "kms:ViaService"
      values   = ["sns.${data.aws_region.current.region}.amazonaws.com"]
    }
  }
}

resource "aws_iam_role_policy" "silver_task" {
  name   = local.silver_task_role_name
  role   = aws_iam_role.silver_task.id
  policy = data.aws_iam_policy_document.silver_task.json
}
