output "evals_private_subnet" {
  value       = aws_subnet.evals_private
  description = "Private subnet that evals tasks run in"
  depends_on  = [aws_route_table_association.evals_private]
}

output "evals_kms_key_arn" {
  value       = aws_kms_key.evals.arn
  description = "Arn of the customer-managed key that encrypts the evals data buckets"
}

output "evals_buckets" {
  value = {
    for name, bucket in module.evals_bucket : name => {
      name = bucket.bucket
      arn  = bucket.bucket_arn
    }
  }
  description = "Name and arn of each evals data bucket, keyed by quarantine, assets, outputs and results"
}

output "apim_token_broker_function_name" {
  value       = aws_lambda_function.token_broker.function_name
  description = "Lambda function eval tasks invoke to obtain a short-lived AI Gateway access token"
}

output "apim_token_broker_invoke_policy_arn" {
  value       = aws_iam_policy.invoke_token_broker.arn
  description = "IAM policy to attach to eval task roles that need AI Gateway access"
}

output "apim_token_broker_environment" {
  value = {
    AZURE_APIM_AUTH_METHOD = "client_secret_lambda"
  }
  description = "Environment settings for client-secret authentication through the token broker"
}
