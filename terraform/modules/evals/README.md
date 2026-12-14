# Evals infrastructure

This Terraform module provides AWS storage and the first steps of the evaluation-data
pipeline. The module is currently wired into the development environment only. The silver
transcript task, annotation process and scheduled evaluation runs are being added in
separate work; where those later steps are described below, they are marked as planned.

## A recording's journey

1. **Upload to quarantine.** A council recording is uploaded to the private `quarantine`
   bucket, normally through a presigned upload URL. The module creates the bucket but does
   not create the upload endpoint or issue URLs. The expected object key is
   `council-YYYY-MM-DD/audio.<extension>`.
2. **Scan for malware.** GuardDuty scans each new object version and tags it with the scan
   result. An EventBridge rule sends the result to the promotion Lambda. GuardDuty's own
   bucket-validation object is ignored.
3. **Handle the scan result.** If the result is not `NO_THREATS_FOUND`, the Lambda sends an
   email alert and leaves the object in quarantine. A clean object with an unexpected key
   is also left in quarantine and reported, with the expected key format in the alert.
4. **Promote a clean recording.** For a clean object with an expected key, the Lambda
   copies that exact object version to `assets`, into a recording-specific folder, and
   requests the silver transcript task with the copied object's key. The folder suffix is
   derived from the object version, so retries use the same destination. The source version
   is deleted from quarantine only after the copy and task-start request succeed. If
   promotion fails, Lambda retries twice; after the final failure its failure destination
   sends an alert, and the source remains in quarantine. The task definition is separate
   work (see AIILG-1305 below).
5. **Create a draft transcript (planned/in separate work).** The silver task is intended to
   read the one recording from `assets`, run the silver transcript pipeline, write its
   draft files back under that recording's folder, and notify when the draft is ready. The
   task should run in the private evals subnet and use outbound HTTPS to reach the AI
   Gateway. Its task definition and failure alert are tracked by
   [AIILG-1305](https://mhclgdigital.atlassian.net/browse/AIILG-1305); the pipeline entry
   point and draft-ready notification are tracked by
   [AIILG-1309](https://mhclgdigital.atlassian.net/browse/AIILG-1309). The task image/build
   is tracked by [AIILG-1355](https://mhclgdigital.atlassian.net/browse/AIILG-1355).
6. **Annotate and verify (outside this module).** An annotator is expected to correct the
   draft and mark the recording as verified and annotated. Annotation workbook generation
   and reconciliation are tracked by
   [AIILG-1174](https://mhclgdigital.atlassian.net/browse/AIILG-1174). This Terraform module
   does not provide an annotation UI or implement the verification state.
7. **Run evaluations and save results (planned/in separate work).** Scheduled evaluation
   runs are expected to select verified, annotated recordings, write per-run artefacts to
   `outputs`, and store aggregated metrics in `results`. The evaluation work is tracked by
   [AIILG-1356](https://mhclgdigital.atlassian.net/browse/AIILG-1356); this module does not
   yet define the schedule or evaluation jobs.

### Alerts

- **A scan is not clean, or a clean upload has an unexpected key:** the promotion Lambda
  publishes the scan result, object key and (for an unexpected key) guidance to the
  encrypted scan-alert SNS topic, which emails the configured alert address.
- **Promotion keeps failing:** Lambda makes two automatic retries. If they are exhausted,
  its asynchronous failure destination publishes to the same scan-alert topic.
- **The silver task fails:** its task definition and email alert are part of
  [AIILG-1305](https://mhclgdigital.atlassian.net/browse/AIILG-1305), not the Terraform
  files currently in this module.

The buckets are private, require TLS, have versioning and access logging, and use the evals
customer-managed KMS key for data encryption. Data-object noncurrent versions expire after
14 days; access-log bucket noncurrent versions expire after 365 days. The task subnet is
private, has no public IPs, and uses the existing private route table so tasks can reach
the AI Gateway through the NAT gateway. The task security group allows HTTPS egress and
has no inbound rules.

## Module files

| File | What it creates or configures | Why |
|---|---|---|
| `main.tf` | Terraform version and AWS/archive provider requirements. | Ensures the module uses compatible Terraform features and packages the Lambda source. |
| `variables.tf` | Inputs for environment, VPC/subnet routing, ECS cluster and alert email. | Connects this module to the environment's shared infrastructure without hard-coding those values. |
| `buckets.tf` | Four data buckets (`quarantine`, `assets`, `outputs`, `results`) using the shared S3 bucket module. | Separates incoming recordings, trusted assets, individual run outputs and aggregate results. |
| `kms.tf` | A rotating customer-managed KMS key, alias and key policy. | Encrypts the data buckets and prevents accidental key deletion or replacement. |
| `subnet.tf` | One private `/24` subnet and its association with the existing private route table. | Isolates evaluation tasks while allowing outbound access via the NAT gateway. |
| `malware.tf` | GuardDuty malware protection, scan EventBridge rule, promotion Lambda, its IAM role and log group, task security group, and encrypted scan-alert SNS topic/email subscription. | Scans quarantine uploads, promotes clean files, starts the silver task, and reports scan or promotion failures. |
| `lambda/promote.py` | Lambda handler that validates scan results and upload keys, copies clean object versions to `assets`, starts the silver task, deletes the quarantine version after success, and publishes alerts. | Implements the per-recording promotion behavior triggered by the scan event. |
| `outputs.tf` | The evals subnet, KMS key ARN, and names/ARNs for all four buckets. | Makes shared resources available to the environment root and future modules. |

## Decisions and review notes

- The evaluation schedule, selection mechanism for verified/annotated recordings, and the
  outputs/results contract are not defined by the Terraform in this module. Confirm these
  details with the owner of [AIILG-1356](https://mhclgdigital.atlassian.net/browse/AIILG-1356)
  before relying on a particular schedule or data layout.
- The task and transcript-pipeline steps above describe intended behavior from their
  linked tickets; they are not all provisioned by the module files present here. In
  particular, the silver-task infrastructure change is still being reviewed in
  [PR #806](https://github.com/communitiesuk/localai-local-transcribe/pull/806).
- During review, please confirm any details not evident from the module, especially how
  the annotation workflow records the verified/annotated state and how that state will be
  consumed by scheduled evaluations.