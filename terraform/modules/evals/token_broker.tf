locals {
  token_broker_function_name = "${var.environment_name}-evals-apim-token-broker"
}

# The broker deliberately does not run in the VPC. It needs outbound access to Microsoft
# Entra, while eval tasks use the private Lambda VPC endpoint to invoke it.
module "token_broker_log_group" {
  source             = "../encrypted_log_group"
  log_group_name     = "/aws/lambda/${local.token_broker_function_name}"
  log_retention_days = 365
}

data "archive_file" "token_broker" {
  type        = "zip"
  source_file = "${path.module}/lambda/token_broker.py"
  output_path = "${path.module}/lambda/token_broker.zip"
}

resource "aws_lambda_function" "token_broker" {
  function_name                  = local.token_broker_function_name
  filename                       = data.archive_file.token_broker.output_path
  source_code_hash               = data.archive_file.token_broker.output_base64sha256
  handler                        = "token_broker.handler"
  runtime                        = "python3.12"
  timeout                        = 15
  reserved_concurrent_executions = 1
  role                           = aws_iam_role.token_broker.arn
  kms_key_arn                    = aws_kms_key.evals.arn

  environment {
    variables = {
      AZURE_APIM_TENANT_ID_PARAMETER     = var.azure_apim_tenant_id_parameter_arn
      AZURE_APIM_CLIENT_ID_PARAMETER     = var.azure_apim_client_id_parameter_arn
      AZURE_APIM_CLIENT_SECRET_PARAMETER = var.azure_apim_client_secret_parameter_arn
      AZURE_APIM_SCOPE_PARAMETER         = var.azure_apim_scope_parameter_arn
    }
  }

  depends_on = [aws_iam_role_policy.token_broker, module.token_broker_log_group]
}

data "aws_iam_policy_document" "token_broker_assume" {
  statement {
    actions = ["sts:AssumeRole"]
    principals {
      type        = "Service"
      identifiers = ["lambda.amazonaws.com"]
    }
  }
}

resource "aws_iam_role" "token_broker" {
  name               = local.token_broker_function_name
  assume_role_policy = data.aws_iam_policy_document.token_broker_assume.json
}

data "aws_iam_policy_document" "token_broker" {
  statement {
    sid     = "ReadAPIMClientCredentials"
    actions = ["ssm:GetParameters"]
    resources = [
      var.azure_apim_tenant_id_parameter_arn,
      var.azure_apim_client_id_parameter_arn,
      var.azure_apim_client_secret_parameter_arn,
      var.azure_apim_scope_parameter_arn,
    ]
  }

  statement {
    sid       = "DecryptAPIMClientCredentials"
    actions   = ["kms:Decrypt"]
    resources = [var.secrets_kms_key_arn]
    condition {
      test     = "StringEquals"
      variable = "kms:ViaService"
      values   = ["ssm.${data.aws_region.current.region}.amazonaws.com"]
    }
  }

  statement {
    sid       = "DecryptLambdaEnvironment"
    actions   = ["kms:Decrypt"]
    resources = [aws_kms_key.evals.arn]
    condition {
      test     = "StringEquals"
      variable = "kms:ViaService"
      values   = ["lambda.${data.aws_region.current.region}.amazonaws.com"]
    }
  }

  statement {
    sid = "WriteFunctionLogs"
    actions = [
      "logs:CreateLogStream",
      "logs:PutLogEvents",
    ]
    resources = ["${module.token_broker_log_group.log_group_arn}:*"]
  }
}

resource "aws_iam_role_policy" "token_broker" {
  name   = local.token_broker_function_name
  role   = aws_iam_role.token_broker.id
  policy = data.aws_iam_policy_document.token_broker.json
}

# Attach this policy only to eval task roles. It grants no access to the SSM parameters
# or their KMS key, so tasks can obtain short-lived tokens but cannot read the client secret.
data "aws_iam_policy_document" "invoke_token_broker" {
  statement {
    actions   = ["lambda:InvokeFunction"]
    resources = [aws_lambda_function.token_broker.arn]
  }
}

resource "aws_iam_policy" "invoke_token_broker" {
  name        = "${var.environment_name}-evals-apim-token-broker-invoke"
  description = "Allow eval tasks to request short-lived AI Gateway access tokens"
  policy      = data.aws_iam_policy_document.invoke_token_broker.json
}

resource "aws_iam_role_policy_attachment" "invoke_token_broker" {
  role       = aws_iam_role.silver_task.name
  policy_arn = aws_iam_policy.invoke_token_broker.arn
}
