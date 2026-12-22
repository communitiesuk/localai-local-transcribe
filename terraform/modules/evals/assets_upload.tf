data "aws_iam_policy_document" "assets_uploader_assume" {
  statement {
    actions = ["sts:AssumeRole"]

    principals {
      type        = "AWS"
      identifiers = ["arn:aws:iam::${data.aws_caller_identity.current.account_id}:root"]
    }
  }
}

# A developer assumes this role for the one-off upload of pinned model weights and public
# datasets. The developer's own IAM or Identity Center policy must allow sts:AssumeRole.
resource "aws_iam_role" "assets_uploader" {
  name               = "${var.environment_name}-evals-assets-uploader"
  description        = "Upload pinned models and public datasets to the evals assets bucket"
  assume_role_policy = data.aws_iam_policy_document.assets_uploader_assume.json
}

data "aws_iam_policy_document" "assets_upload" {
  statement {
    sid       = "ListModelAndDatasetPrefixes"
    actions   = ["s3:ListBucket"]
    resources = [local.assets_bucket_arn]

    condition {
      test     = "StringLike"
      variable = "s3:prefix"
      values = [
        "models",
        "models/*",
        "datasets",
        "datasets/*",
      ]
    }
  }

  statement {
    sid = "UploadModelsAndDatasets"
    actions = [
      "s3:AbortMultipartUpload",
      "s3:GetObject",
      "s3:ListMultipartUploadParts",
      "s3:PutObject",
    ]
    resources = [
      "${local.assets_bucket_arn}/models/*",
      "${local.assets_bucket_arn}/datasets/*",
    ]
  }

  statement {
    sid = "UseEvalsKey"
    actions = [
      "kms:Decrypt",
      "kms:DescribeKey",
      "kms:Encrypt",
      "kms:GenerateDataKey*",
    ]
    resources = [aws_kms_key.evals.arn]

    condition {
      test     = "StringEquals"
      variable = "kms:ViaService"
      values   = ["s3.${data.aws_region.current.region}.amazonaws.com"]
    }
  }
}

resource "aws_iam_role_policy" "assets_upload" {
  name   = "${var.environment_name}-evals-assets-upload"
  role   = aws_iam_role.assets_uploader.id
  policy = data.aws_iam_policy_document.assets_upload.json
}
