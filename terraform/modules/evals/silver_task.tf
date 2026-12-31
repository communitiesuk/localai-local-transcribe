# Holds the container image for the silver transcript task. Tags cannot be overwritten, and
# images are encrypted and scanned on push, the same as the product repositories. Nothing
# pushes to it yet. The silver image ticket builds and pushes the image.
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

# Tags cannot be overwritten, so each build adds an image. This keeps the last 10, the same
# number the product repositories keep.
resource "aws_ecr_lifecycle_policy" "silver" {
  repository = aws_ecr_repository.silver.name
  policy = jsonencode({
    rules = [{
      rulePriority = 1
      description  = "keep the last 10 images"
      action = {
        type = "expire"
      }
      selection = {
        tagStatus   = "any"
        countType   = "imageCountMoreThan"
        countNumber = 10
      }
    }]
  })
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
    sid       = "ReadAssets"
    actions   = ["s3:GetObject"]
    resources = ["${local.assets_bucket_arn}/*"]
  }

  statement {
    sid = "ManageBatchTranscriptionAudio"
    actions = [
      "s3:DeleteObject",
      "s3:PutObject",
    ]
    resources = ["${local.assets_bucket_arn}/silver-transcripts/*"]
  }

  statement {
    sid       = "WriteRecordingDrafts"
    actions   = ["s3:PutObject"]
    resources = ["${local.assets_bucket_arn}/*/draft/*"]
  }

  # Lets the task check whether a recording already has a draft folder before it starts.
  # Without this permission S3 answers "access denied" for a missing key as well as for a
  # forbidden one, so the check could not tell the two apart. No recording folder or file
  # name can be listed. The model and dataset prefixes are also listed so the task can
  # download pinned snapshots.
  statement {
    sid       = "ListAllowedAssets"
    actions   = ["s3:ListBucket"]
    resources = [local.assets_bucket_arn]
    condition {
      test     = "StringLike"
      variable = "s3:prefix"
      values = [
        "*/draft/",
        "models",
        "models/*",
        "datasets",
        "datasets/*",
      ]
    }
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

# A task that starts, transcribes one recording, and stops. It has no service, so nothing
# keeps it running. The promotion Lambda starts it with the object key of the recording.
# The size and the read-only root filesystem match the product worker, which does the same
# audio conversion.
resource "aws_ecs_task_definition" "silver" {
  family                   = local.silver_task_family
  cpu                      = 2048
  memory                   = 4096
  network_mode             = "awsvpc"
  requires_compatibilities = ["FARGATE"]
  execution_role_arn       = aws_iam_role.silver_execution.arn
  task_role_arn            = aws_iam_role.silver_task.arn

  volume {
    name = "tmp"
  }

  container_definitions = jsonencode([
    {
      name                   = local.silver_container_name
      essential              = true
      image                  = "${aws_ecr_repository.silver.repository_url}:${var.silver_image_tag}"
      user                   = "1000:1000"
      readonlyRootFilesystem = true
      command                = ["python", "-m", "common.apim_auth"]

      # The names the entrypoint needs to find the assets bucket and to publish the "draft
      # ready" message. The Lambda only passes the key of the recording.
      environment = [
        { name = "ASSETS_BUCKET", value = module.evals_bucket["assets"].bucket },
        { name = "DATA_S3_BUCKET", value = module.evals_bucket["assets"].bucket },
        { name = "EVALS_ASSETS_BUCKET", value = module.evals_bucket["assets"].bucket },
        { name = "ALERT_TOPIC_ARN", value = aws_sns_topic.silver_alerts.arn },
        { name = "AWS_REGION", value = data.aws_region.current.region },
        { name = "APIM_TOKEN_BROKER_FUNCTION_NAME", value = aws_lambda_function.token_broker.function_name },
      ]

      mountPoints = [
        {
          containerPath = "/tmp"
          sourceVolume  = "tmp"
          readOnly      = false
        }
      ]

      logConfiguration = {
        logDriver = "awslogs"
        options = {
          awslogs-group         = module.silver_log_group.name
          awslogs-region        = data.aws_region.current.region
          awslogs-stream-prefix = var.environment_name
          mode                  = "non-blocking"
          max-buffer-size       = "4m"
        }
      }
    }
  ])

  runtime_platform {
    operating_system_family = "LINUX"
    cpu_architecture        = "ARM64"
  }
}
