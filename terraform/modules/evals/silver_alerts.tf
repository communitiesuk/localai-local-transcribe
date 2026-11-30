# Receives the alerts about the silver transcript task. Annotators will need the alert that
# a draft is ready, and engineers need the alert that the task failed. The recipients are
# not always the same people, so this is a separate topic from the scan alerts.
# The messages name a recording, so the topic is encrypted with the evals key.
# The name is a local so the key policy can name the topic without depending on it. The topic
# depends on the key, so naming the topic resource there would create a cycle.
locals {
  silver_alerts_topic_name = "${var.environment_name}-evals-silver-alerts"
}

resource "aws_sns_topic" "silver_alerts" {
  name              = local.silver_alerts_topic_name
  kms_master_key_id = aws_kms_key.evals.arn
}

# Refuses any publish that does not use an encrypted connection.
data "aws_iam_policy_document" "silver_alerts" {
  statement {
    sid       = "DenyInsecureTransport"
    effect    = "Deny"
    actions   = ["sns:Publish"]
    resources = [aws_sns_topic.silver_alerts.arn]

    principals {
      type        = "*"
      identifiers = ["*"]
    }

    condition {
      test     = "Bool"
      variable = "aws:SecureTransport"
      values   = ["false"]
    }
  }

  # EventBridge publishes the task failure alert. AWS does not support a source condition
  # for EventBridge publishing to an encrypted topic, so the key policy limits it to this topic.
  statement {
    sid       = "AllowEventBridgePublish"
    effect    = "Allow"
    actions   = ["sns:Publish"]
    resources = [aws_sns_topic.silver_alerts.arn]

    principals {
      type        = "Service"
      identifiers = ["events.amazonaws.com"]
    }
  }
}

resource "aws_sns_topic_policy" "silver_alerts" {
  arn    = aws_sns_topic.silver_alerts.arn
  policy = data.aws_iam_policy_document.silver_alerts.json
}

resource "aws_sns_topic_subscription" "silver_alerts_email" {
  topic_arn = aws_sns_topic.silver_alerts.arn
  protocol  = "email"
  endpoint  = var.alarm_email_address
}

# Fires when a silver task stops without starting, for example when the image cannot be
# pulled, or when a container exits with a non-zero code. A task that finishes normally
# exits with code 0 and does not match.
resource "aws_cloudwatch_event_rule" "silver_task_failed" {
  name = "${var.environment_name}-evals-silver-task-failed"
  event_pattern = jsonencode({
    source      = ["aws.ecs"]
    detail-type = ["ECS Task State Change"]
    detail = {
      clusterArn        = ["arn:aws:ecs:${data.aws_region.current.region}:${data.aws_caller_identity.current.account_id}:cluster/${var.ecs_cluster_name}"]
      taskDefinitionArn = [{ prefix = "arn:aws:ecs:${data.aws_region.current.region}:${data.aws_caller_identity.current.account_id}:task-definition/${local.silver_task_family}:" }]
      lastStatus        = ["STOPPED"]
      "$or" = [
        { stopCode = ["TaskFailedToStart"] },
        { containers = { exitCode = [{ "anything-but" = 0 }] } },
      ]
    }
  })
}

# The message names the task and the reason ECS gives for stopping it. It does not name the
# recording, which stays in the task logs.
resource "aws_cloudwatch_event_target" "silver_task_failed" {
  rule = aws_cloudwatch_event_rule.silver_task_failed.name
  arn  = aws_sns_topic.silver_alerts.arn

  input_transformer {
    input_paths = {
      task   = "$.detail.taskArn"
      reason = "$.detail.stoppedReason"
    }
    input_template = "\"The silver transcript task <task> stopped with the failure reason <reason>\""
  }
}
