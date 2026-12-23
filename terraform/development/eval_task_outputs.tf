output "eval_image_repositories" {
  value       = module.evals.eval_image_repositories
  description = "Registry details for building and publishing the evals images"
}

output "eval_task_definitions" {
  value       = module.evals.eval_task_definitions
  description = "Task definitions and roles for running transcription, summarisation and bias"
}
