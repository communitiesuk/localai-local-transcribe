locals {
  appconfig_agent_port = 2772
  # https://gallery.ecr.aws/aws-appconfig/aws-appconfig-agent
  appConfig_agent_image = "public.ecr.aws/aws-appconfig/aws-appconfig-agent:2.0.247456"


  # ECS Exec (the embedded SSM Core Agent) requires write access to these paths at runtime.
  # This is NOT officially documented/supported by AWS alongside readonlyRootFilesystem - see
  # https://github.com/aws/containers-roadmap/issues/2824 and
  # https://github.com/aws/containers-roadmap/issues/1359. These paths are community-reverse-engineered,
  # not AWS-confirmed or version-pinned, and could silently break on a future ECS/SSM agent update.
  ecs_exec_tmpfs_mounts = var.allow_exec ? [
    {
      containerPath = "/managed-agents"
      sourceVolume  = "managed-agents"
      readOnly      = false
    },
    {
      containerPath = "/var/lib/amazon/ssm"
      sourceVolume  = "var-lib-amazon-ssm"
      readOnly      = false
    },
    {
      containerPath = "/var/log/amazon/ssm"
      sourceVolume  = "var-log-amazon-ssm"
      readOnly      = false
    },
  ] : []

  shared_worker_backend_environment_variables = [
    {
      name  = "ENVIRONMENT"
      value = var.environment
      }, {
      name  = "USE_ELASTICMQ"
      value = "false"
      }, {
      name  = "DATA_S3_BUCKET"
      value = var.data_s3_bucket_name
      }, {
      name  = "PORT"
      value = tostring(var.backend_port)
      }, {
      name  = "REPO"
      value = "local-transcribe"
      }, {
      name  = "APP_URL"
      value = var.app_url
      }, {
      name  = "DOCKER_BUILDER_CONTAINER"
      value = "local-transcribe"
      }, {
      name  = "POSTGRES_HOST"
      value = var.database_host
      }, {
      name  = "POSTGRES_PORT"
      value = tostring(var.database_port)
      }, {
      name  = "POSTGRES_USER"
      value = tostring(var.database_username)
      }, {
      name  = "POSTGRES_DB"
      value = var.database_name
      }, {
      name  = "TRANSCRIPTION_QUEUE_NAME"
      value = var.transcription_queue_name
      }, {
      name  = "TRANSCRIPTION_DEADLETTER_QUEUE_NAME"
      value = var.transcription_deadletter_queue_name
      }, {
      name  = "LLM_QUEUE_NAME"
      value = var.llm_queue_name
      }, {
      name  = "LLM_DEADLETTER_QUEUE_NAME"
      value = var.llm_deadletter_queue_name
      }, {
      name  = "TRANSCRIPTION_SERVICES"
      value = "[\"azure_stt_synchronous\"]"
      }, {
      name  = "MAX_TRANSCRIPTION_PROCESSES"
      value = tostring(var.max_transcription_processes)
      }, {
      name  = "MAX_LLM_PROCESSES"
      value = tostring(var.max_llm_processes)
      }, {
      name  = "FAST_LLM_PROVIDER"
      value = "azure_apim"
      }, {
      name  = "FAST_LLM_MODEL_NAME"
      value = "gpt-5-nano"
      }, {
      name  = "BEST_LLM_PROVIDER"
      value = "azure_apim"
      }, {
      name  = "BEST_LLM_MODEL_NAME"
      value = "gpt5-1"
      }, {
      name  = "ALB_ARN"
      value = var.alb_arn
      }, {
      name  = "OIDC_ISSUER"
      value = var.oidc_issuer
      }, {
      name  = "AWS_REGION"
      value = var.aws_region
      }, {
      name  = "AWS_ACCOUNT_ID"
      value = data.aws_caller_identity.current.account_id
      }, {
      name  = "AZURE_APIM_AUTH_METHOD"
      value = "client_secret"
      }, {
      name  = "AZURE_APIM_URL"
      value = var.azure_apim_url
      }, {
      name  = "AZURE_APIM_API_VERSION"
      value = "2024-10-21"
    },
  ]
  # SENTRY_DSN is appended last so that environments which pass sentry_dsn_arn keep the exact
  # list order they had before it became optional - a reordered secrets list forces a new task
  # definition revision and hence a rolling redeploy of every service.
  shared_worker_backend_secrets = concat([
    {
      name      = "AZURE_APIM_TENANT_ID"
      valueFrom = var.azure_apim_tenant_id_arn
    },
    {
      name      = "AZURE_APIM_CLIENT_ID"
      valueFrom = var.azure_apim_client_id_arn
    },
    {
      name      = "AZURE_APIM_CLIENT_SECRET"
      valueFrom = var.azure_apim_client_secret_arn
    },
    {
      name      = "AZURE_APIM_SCOPE"
      valueFrom = var.azure_apim_scope_arn
    },
    {
      name      = "AZURE_APIM_SUBSCRIPTION_KEY"
      valueFrom = var.azure_apim_subscription_key_arn
    },
    {
      name      = "OIDC_CLIENT_ID"
      valueFrom = var.oidc_client_id_name
    },
    # AZURE_BLOB_CONNECTION_STRING and AZURE_TRANSCRIPTION_CONTAINER_NAME needed here for batch adapter - see AIILG-528
    ], var.sentry_dsn_arn == null ? [] : [{
      name      = "SENTRY_DSN"
      valueFrom = var.sentry_dsn_arn
  }])
  backend_secrets = concat(
    local.shared_worker_backend_secrets,
    [
      {
        name      = "GOVNOTIFY_API_KEY"
        valueFrom = var.govnotify_api_key_arn
      },
      {
        name      = "GOVNOTIFY_INVITE_TEMPLATE_ID"
        valueFrom = var.govnotify_invite_template_id_arn
      },
      {
        name      = "GOVNOTIFY_INVITE_NO_ORGANISATION_TEMPLATE_ID"
        valueFrom = var.govnotify_invite_no_organisation_template_id_arn
      },
    ]
  )
  frontend_environment_variables = [
    {
      name  = "ENVIRONMENT"
      value = var.environment
      }, {
      name  = "APP_NAME"
      value = "local-transcribe-frontend"
      }, {
      name  = "PORT"
      value = tostring(var.frontend_port)
      }, {
      name  = "REPO"
      value = "local-transcribe"
      }, {
      name  = "BACKEND_HOST"
      value = "http://${aws_service_discovery_service.backend_service_discovery_service.name}.${aws_service_discovery_private_dns_namespace.private_dns_namespace.name}:${var.backend_port}"
      }, {
      name  = "ALB_ARN"
      value = var.alb_arn
      }, {
      name  = "OIDC_ISSUER"
      value = var.oidc_issuer
    },
  ]
  # NEXT_PUBLIC_SENTRY_DSN is appended last, for the same reason as SENTRY_DSN above.
  frontend_secrets = concat([
    {
      name      = "OIDC_CLIENT_ID"
      valueFrom = var.oidc_client_id_name
    },
    ], var.sentry_dsn_arn == null ? [] : [{
      name      = "NEXT_PUBLIC_SENTRY_DSN"
      valueFrom = var.sentry_dsn_arn
  }])
}

resource "aws_ecs_task_definition" "frontend" {
  family                   = "frontend-${var.environment_name}"
  cpu                      = var.frontend_task_cpu
  execution_role_arn       = aws_iam_role.ecs_task_execution.arn
  memory                   = var.frontend_task_memory
  network_mode             = "awsvpc"
  requires_compatibilities = ["FARGATE"]
  task_role_arn            = aws_iam_role.frontend_ecs_task.arn

  container_definitions = jsonencode([
    {
      name      = "frontend"
      essential = true
      image     = var.frontend_image_name
      user      = "1001:1001"

      portMappings = [
        {
          protocol      = "tcp"
          containerPort = var.frontend_port
          hostPort      = var.frontend_port
        }
      ]

      logConfiguration = {
        logDriver = "awslogs"
        options = {
          awslogs-group         = module.frontend_log_group.name
          awslogs-region        = var.aws_region
          awslogs-stream-prefix = var.environment_name
          mode                  = "non-blocking"
          max-buffer-size       = "4m"
          # See this analysis of how to choose a buffer size in non-blocking mode: https://github.com/moby/moby/issues/45999.
        }
      }

      environment = local.frontend_environment_variables
      secrets     = local.frontend_secrets

      healthCheck = {
        command     = ["CMD-SHELL", "wget -qO- http://$(hostname -i):${var.frontend_port}/health || exit 1"]
        interval    = 60
        retries     = 3
        startPeriod = 60
        timeout     = 5
      }
    }
  ])

  runtime_platform {
    operating_system_family = "LINUX"
    cpu_architecture        = "ARM64"
  }
}

resource "aws_ecs_task_definition" "backend" {
  family                   = "backend-${var.environment_name}"
  cpu                      = var.backend_task_cpu
  execution_role_arn       = aws_iam_role.ecs_task_execution.arn
  memory                   = var.backend_task_memory #MiB
  network_mode             = "awsvpc"
  requires_compatibilities = ["FARGATE"]
  task_role_arn            = aws_iam_role.backend_ecs_task.arn


  container_definitions = jsonencode([
    {
      name      = "backend"
      essential = true
      image     = var.backend_image_name
      user      = "1000:1000"

      portMappings = [
        {
          protocol      = "tcp"
          containerPort = var.backend_port
          hostPort      = var.backend_port
        }
      ]

      logConfiguration = {
        logDriver = "awslogs"
        options = {
          awslogs-group         = module.backend_log_group.name
          awslogs-region        = var.aws_region
          awslogs-stream-prefix = var.environment_name
          mode                  = "non-blocking"
          max-buffer-size       = "4m"
          # See this analysis of how to choose a buffer size in non-blocking mode: https://github.com/moby/moby/issues/45999.
        }
      }

      environment = concat(local.shared_worker_backend_environment_variables, [
        {
          name  = "EMAIL_SERVICE"
          value = var.email_service
        },
        {
          name  = "APP_NAME"
          value = "local-transcribe-backend"
        },
        {
          name  = "APP_CONFIG_APPLICATION_ID"
          value = var.app_config_application_id
        },
        {
          name  = "APP_CONFIG_ENVIRONMENT_ID"
          value = var.app_config_environment_id
        },
        {
          name  = "APP_CONFIG_CONFIGURATION_PROFILE_ID"
          value = var.app_config_configuration_profile_id
        }
      ])

      secrets = local.backend_secrets

      healthCheck = {
        command     = ["CMD-SHELL", "curl --fail http://localhost:${var.backend_port}/healthcheck"]
        interval    = 60
        retries     = 3
        startPeriod = 30
        timeout     = 5
      },
      "dependsOn" : [
        {
          "containerName" : "appconfig-agent",
          "condition" : "START"
        }
      ]
    },
    {
      name              = "appconfig-agent"
      essential         = false
      image             = local.appConfig_agent_image
      user              = "1000:1000"
      cpu               = 128
      memoryReservation = 256

      portMappings = [
        {
          protocol      = "tcp"
          containerPort = local.appconfig_agent_port
        }
      ],
      environment = [
        { "name" = "SERVICE_REGION", "value" = var.aws_region },
        { "name" = "POLL_INTERVAL", "value" = "5m" },
        { "name" = "HTTP_PORT", "value" = tostring(local.appconfig_agent_port) },
        {
          "name"  = "PREFETCH_LIST"
          "value" = "${var.app_config_application_id}:${var.app_config_environment_id}:${var.app_config_configuration_profile_id}"
        }
      ]

      logConfiguration = {
        logDriver = "awslogs"
        options = {
          awslogs-group         = module.backend_log_group.name
          awslogs-region        = var.aws_region
          awslogs-stream-prefix = "${var.environment_name}-appconfig-agent"
          mode                  = "non-blocking"
          max-buffer-size       = "4m"
        }
      }

      healthCheck = {
        command     = ["CMD-SHELL", "curl --fail http://localhost:${local.appconfig_agent_port}/applications/${var.app_config_application_id}/environments/${var.app_config_environment_id}/configurations/${var.app_config_configuration_profile_id} || exit 1"]
        interval    = 60
        retries     = 3
        startPeriod = 30
        timeout     = 5
      }
    }
  ])

  runtime_platform {
    operating_system_family = "LINUX"
    cpu_architecture        = "ARM64"
  }
}

resource "aws_ecs_task_definition" "worker" {
  family                   = "worker-${var.environment_name}"
  cpu                      = var.worker_task_cpu
  execution_role_arn       = aws_iam_role.ecs_task_execution.arn
  memory                   = var.worker_task_memory #MiB
  network_mode             = "awsvpc"
  requires_compatibilities = ["FARGATE"]
  task_role_arn            = aws_iam_role.worker_ecs_task.arn

  volume {
    name = "tmp"
  }

  dynamic "volume" {
    for_each = var.allow_exec ? ["managed-agents", "var-lib-amazon-ssm", "var-log-amazon-ssm"] : []
    content {
      name = volume.value
    }
  }

  container_definitions = jsonencode([
    {
      name                   = "worker"
      essential              = true
      image                  = var.worker_image_name
      user                   = "1000:1000"
      readonlyRootFilesystem = true

      # https://docs.aws.amazon.com/AmazonECS/latest/developerguide/bind-mounts.html
      mountPoints = concat(local.ecs_exec_tmpfs_mounts, [
        {
          containerPath = "/tmp"
          sourceVolume  = "tmp"
          readOnly      = false
        }
      ])


      logConfiguration = {
        logDriver = "awslogs"
        options = {
          awslogs-group         = module.worker_log_group.name
          awslogs-region        = var.aws_region
          awslogs-stream-prefix = var.environment_name
          mode                  = "non-blocking"
          max-buffer-size       = "4m"
          # See this analysis of how to choose a buffer size in non-blocking mode: https://github.com/moby/moby/issues/45999.
        }
      }

      environment = concat(local.shared_worker_backend_environment_variables, [
        {
          name  = "APP_NAME"
          value = "local-transcribe-worker"
        },
      ])

      secrets = local.shared_worker_backend_secrets

      healthCheck = {
        command     = ["CMD-SHELL", "python worker/healthcheck.py"]
        interval    = 60
        retries     = 3
        startPeriod = 60
        timeout     = 5
      }
    }
  ])

  runtime_platform {
    operating_system_family = "LINUX"
    cpu_architecture        = "ARM64"
  }
}
