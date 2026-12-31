output "eval_image_repositories" {
  value = {
    for name, repository in aws_ecr_repository.eval : name => {
      arn = repository.arn
      url = repository.repository_url
    }
  }
  description = "Registry details for the two evals images"
}

output "eval_task_definitions" {
  value = {
    for name, task in aws_ecs_task_definition.eval : name => {
      family             = task.family
      arn                = task.arn
      execution_role_arn = task.execution_role_arn
      task_role_arn      = task.task_role_arn
    }
  }
  description = "Task definitions and roles for transcription, summarisation and bias"
}
