locals {
  eval_images = toset(["transcription", "summarisation"])
  eval_tasks = {
    transcription = {
      image         = "transcription"
      memory        = 4096
      entrypoint    = "evals.transcription.src.s3_entrypoint"
      read_objects  = ["*/audio.*", "*/silver-transcript.txt", "datasets/*"]
      list_prefixes = null
      snapshots     = true
    }
    summarisation = {
      image         = "summarisation"
      memory        = 8192
      entrypoint    = "evals.summarisation.src.s3_entrypoint"
      read_objects  = ["*/silver-transcript.txt"]
      list_prefixes = null
      snapshots     = false
    }
    bias = {
      image         = "summarisation"
      memory        = 8192
      entrypoint    = "evals.summarisation.src.bias_s3_entrypoint"
      read_objects  = ["counterfactuals/*", "models/*"]
      list_prefixes = ["counterfactuals/*", "models/*"]
      snapshots     = true
    }
  }
  eval_task_names = {
    for name in keys(local.eval_tasks) : name => "${var.environment_name}-evals-${name}"
  }
  eval_task_environment = {
    ASSETS_BUCKET          = module.evals_bucket["assets"].bucket
    OUTPUTS_BUCKET         = module.evals_bucket["outputs"].bucket
    RESULTS_BUCKET         = module.evals_bucket["results"].bucket
    AWS_REGION             = data.aws_region.current.region
    ENVIRONMENT            = var.environment_name
    AZURE_APIM_AUTH_METHOD = "client_secret_lambda"
    AZURE_APIM_URL         = var.evals_azure_apim_url
    AZURE_APIM_API_VERSION = "2024-10-21"
    FAST_LLM_PROVIDER      = "azure_apim"
    FAST_LLM_MODEL_NAME    = "gpt-5-nano"
    BEST_LLM_PROVIDER      = "azure_apim"
    BEST_LLM_MODEL_NAME    = "gpt5-1"

    # Shared product settings are validated on import. These tasks do not use the
    # web application, database or queues.
    APP_URL                             = "http://localhost"
    POSTGRES_HOST                       = "localhost"
    POSTGRES_PORT                       = "5432"
    POSTGRES_DB                         = "unused"
    POSTGRES_USER                       = "unused"
    TRANSCRIPTION_QUEUE_NAME            = "unused"
    TRANSCRIPTION_DEADLETTER_QUEUE_NAME = "unused"
    LLM_QUEUE_NAME                      = "unused"
    LLM_DEADLETTER_QUEUE_NAME           = "unused"

    # Libraries need writable cache directories with a read-only container root.
    XDG_CACHE_HOME = "/tmp/.cache"
  }
}

resource "aws_ecr_repository" "eval" {
  for_each             = local.eval_images
  name                 = local.eval_task_names[each.key]
  image_tag_mutability = "IMMUTABLE"

  encryption_configuration {
    encryption_type = "KMS"
  }

  image_scanning_configuration {
    scan_on_push = true
  }
}

resource "aws_ecr_lifecycle_policy" "eval" {
  for_each   = aws_ecr_repository.eval
  repository = each.value.name
  policy = jsonencode({
    rules = [{
      rulePriority = 1
      description  = "Keep the last 10 images"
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

module "eval_log_group" {
  for_each           = local.eval_task_names
  source             = "../encrypted_log_group"
  log_group_name     = each.value
  log_retention_days = 365
}

resource "aws_iam_role" "eval_execution" {
  for_each           = local.eval_task_names
  name               = "${each.value}-execution"
  assume_role_policy = data.aws_iam_policy_document.silver_task_assume.json
}

data "aws_iam_policy_document" "eval_execution" {
  for_each = local.eval_tasks

  statement {
    sid       = "GetImageRegistryToken"
    actions   = ["ecr:GetAuthorizationToken"]
    resources = ["*"]
  }

  statement {
    sid       = "PullEvalImage"
    actions   = ["ecr:BatchGetImage", "ecr:GetDownloadUrlForLayer", "ecr:BatchCheckLayerAvailability"]
    resources = [aws_ecr_repository.eval[each.value.image].arn]
  }

  statement {
    sid       = "WriteTaskLogs"
    actions   = ["logs:CreateLogStream", "logs:PutLogEvents"]
    resources = ["${module.eval_log_group[each.key].log_group_arn}:*"]
  }
}

resource "aws_iam_role_policy" "eval_execution" {
  for_each = aws_iam_role.eval_execution
  name     = each.value.name
  role     = each.value.id
  policy   = data.aws_iam_policy_document.eval_execution[each.key].json
}

resource "aws_iam_role" "eval_task" {
  for_each           = local.eval_task_names
  name               = "${each.value}-task"
  assume_role_policy = data.aws_iam_policy_document.silver_task_assume.json
}

data "aws_iam_policy_document" "eval_task" {
  for_each = local.eval_tasks

  # Recording folders sit at the bucket root. Transcription and summarisation
  # list the bucket, then check verification tags on the audio objects.
  statement {
    sid       = "ListAssets"
    actions   = ["s3:ListBucket"]
    resources = [local.assets_bucket_arn]

    dynamic "condition" {
      for_each = each.value.list_prefixes == null ? [] : [each.value.list_prefixes]
      content {
        test     = "StringLike"
        variable = "s3:prefix"
        values   = condition.value
      }
    }
  }

  dynamic "statement" {
    for_each = each.value.list_prefixes == null ? [1] : []
    content {
      sid       = "ReadAudioVerificationTags"
      actions   = ["s3:GetObjectTagging"]
      resources = ["${local.assets_bucket_arn}/*/audio.*"]
    }
  }

  statement {
    sid       = "ReadAssetObjects"
    actions   = ["s3:GetObject"]
    resources = [for object_path in each.value.read_objects : "${local.assets_bucket_arn}/${object_path}"]
  }

  statement {
    sid     = "WriteRunOutputsAndResults"
    actions = ["s3:PutObject", "s3:AbortMultipartUpload"]
    resources = [
      "${module.evals_bucket["outputs"].bucket_arn}/${each.key}/*",
      "${module.evals_bucket["results"].bucket_arn}/${each.key}/*",
    ]
  }

  statement {
    sid       = "UseEvalsKeyViaS3"
    actions   = ["kms:Decrypt", "kms:GenerateDataKey"]
    resources = [aws_kms_key.evals.arn]
    condition {
      test     = "StringEquals"
      variable = "kms:ViaService"
      values   = ["s3.${data.aws_region.current.region}.amazonaws.com"]
    }
  }
}

resource "aws_iam_role_policy" "eval_task" {
  for_each = aws_iam_role.eval_task
  name     = each.value.name
  role     = each.value.id
  policy   = data.aws_iam_policy_document.eval_task[each.key].json
}

resource "aws_iam_role_policy_attachment" "eval_invoke_token_broker" {
  for_each   = aws_iam_role.eval_task
  role       = each.value.name
  policy_arn = aws_iam_policy.invoke_token_broker.arn
}

resource "aws_ecs_task_definition" "eval" {
  for_each                 = local.eval_tasks
  family                   = local.eval_task_names[each.key]
  cpu                      = 2048
  memory                   = each.value.memory
  network_mode             = "awsvpc"
  requires_compatibilities = ["FARGATE"]
  execution_role_arn       = aws_iam_role.eval_execution[each.key].arn
  task_role_arn            = aws_iam_role.eval_task[each.key].arn

  volume {
    name = "tmp"
  }

  container_definitions = jsonencode([
    {
      name                   = local.eval_task_names[each.key]
      essential              = true
      image                  = "${aws_ecr_repository.eval[each.value.image].repository_url}:${var.evals_image_tags[each.value.image]}"
      user                   = "1000:1000"
      readonlyRootFilesystem = true
      command                = ["python", "-m", each.value.entrypoint]

      environment = [
        for name, value in merge(
          local.eval_task_environment,
          { EVALS_CODE_VERSION = var.evals_image_tags[each.value.image] },
          each.value.snapshots ? { EVALS_ASSETS_BUCKET = module.evals_bucket["assets"].bucket } : {},
        ) : { name = name, value = value }
      ]

      # The image must declare a /tmp volume writable by the container user.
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
          awslogs-group         = module.eval_log_group[each.key].name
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
