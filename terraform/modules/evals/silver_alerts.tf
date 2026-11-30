# Receives the alerts about the silver transcript task. Annotators will need the alert that
# a draft is ready, and engineers need the alert that the task failed. The recipients are
# not always the same people, so this is a separate topic from the scan alerts.
# The messages name a recording, so the topic is encrypted with the evals key.
resource "aws_sns_topic" "silver_alerts" {
  name              = "${var.environment_name}-evals-silver-alerts"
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
