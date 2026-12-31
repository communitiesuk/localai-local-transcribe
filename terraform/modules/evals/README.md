# Evals Infrastructure: Terraform Module 

 

## Overview 

 

This Terraform module provisions AWS infrastructure to support the Local Transcribe AI evaluation pipeline. 

 

The infrastructure provides: 

 

- Private networking for evaluation tasks. 

- Secure S3 storage for recordings, transcripts and evaluation results. 

- Encryption using AWS Key Management Service (KMS). 

- Malware scanning for uploaded recordings. 

- Automated processing of clean recordings. 

- Monitoring and alerts for processing failures. 

 

The module is currently configured for the development environment. 

 

The silver transcript pipeline, annotation workflow and scheduled evaluations are being developed separately. These are identified as planned functionality where applicable. 

 

## Requirements 

 

- Terraform 1.14.x 

- HashiCorp AWS provider 

- HashiCorp Archive provider version 2.7.1 

 

## Module Files 

 

| File | Purpose | 

|---|---| 

| `main.tf` | Defines Terraform version and provider requirements. | 

| `variables.tf` | Defines inputs required by the module. | 

| `buckets.tf` | Configures S3 buckets for evaluation data. | 

| `kms.tf` | Configures encryption keys and permissions. | 

| `subnet.tf` | Creates the private evals subnet and route table association. | 

| `malware.tf` | Configures malware scanning, Lambda processing, permissions and alerts. | 

| `lambda/promote.py` | Handles malware scan results and the promotion of clean recordings. | 

| `outputs.tf` | Exposes infrastructure information to other Terraform configurations. | 

 

## Networking 

 

### Private Subnet 

 

The module creates a dedicated private subnet within the existing development VPC. 

 

The subnet is separate from the application's existing private subnets, allowing evaluation workloads to be managed independently. 

 

The subnet: 

 

- Uses an available IP address range within the existing VPC. 

- Has a `/24` CIDR block. 

- Is created in the configured availability zone. 

- Is associated with the existing private route table. 

 

### Route Table Association 

 

The subnet uses the existing private route table. 

 

This provides outbound connectivity through the NAT Gateway, allowing evaluation tasks to communicate with the AI Gateway. 

 

### Security Group 

 

The module configures a security group for evaluation tasks. 

 

The security group: 

 

- Has no inbound rules. 

- Allows outbound HTTPS traffic on port 443. 

- Supports communication with the AI Gateway through the NAT Gateway. 

 

**Note:** The outbound rule permits HTTPS traffic to any IPv4 address. It does not independently restrict connections to the AI Gateway. 

 

## S3 Storage 

 

The module configures four S3 buckets. 

 

| Bucket | Purpose | 

|---|---| 

| `quarantine` | Temporarily stores uploaded recordings before malware scanning is completed. | 

| `assets` | Stores approved recordings and reference material used for evaluations. | 

| `outputs` | Stores transcripts and other files generated during evaluation runs. | 

| `results` | Stores aggregated evaluation metrics. | 

 

Separating the buckets helps manage access permissions and distinguish sensitive recordings from evaluation results. 

 

### Storage Security 

 

The configuration is intended to protect stored data through: 

 

- Private S3 buckets. 

- Encryption using AWS KMS. 

- Versioning. 

- Access logging. 

- Secure HTTPS connections. 

- Lifecycle rules for older object versions. 

 

The exact retention settings and access policies should be checked against `buckets.tf` and `kms.tf`. 

 

## Malware Scanning and File Promotion 

 

The evals infrastructure uses AWS GuardDuty Malware Protection 

to scan recordings uploaded to the quarantine S3 bucket. 

 

An AWS Lambda function (`lambda/promote.py`) processes the 

scan results and manages the promotion of clean recordings. 

 

### Workflow 

 

1. A recording is uploaded to the quarantine S3 bucket. 

 

2. AWS GuardDuty scans the uploaded recording for malware. 

 

3. Amazon EventBridge receives the scan result and invokes 

the promotion Lambda function. 

 

4. The Lambda checks the scan result and validates the 

recording's object key. 

 

5. If the scan result is `NO_THREATS_FOUND` and the object 

key is valid, Lambda copies the recording into the 

assets S3 bucket. 

 

6. Lambda requests an ECS Fargate task to generate a 

silver transcript. 

 

7. After the copy and task-start request succeed, Lambda 

deletes the original object version from quarantine. 

 

### Recording Naming Convention 

 

Uploaded recordings must follow this format: 

 

`council-YYYY-MM-DD/audio.<extension>` 

 

For example: 

 

`council-2026-12-14/audio.mp3` 

 

When a recording is promoted, Lambda creates a 

recording-specific folder in the assets bucket. 

 

For example: 

 

`council-2026-12-14-a1b2c3d4/audio.mp3` 

 

The eight-character suffix is generated from a hash 

of the S3 object version ID. 

 

This ensures that different uploads can have separate 

folders and retries use the same destination. 

 

### Handling Scan Results 

 

| Condition | Behaviour | 

|---|---| 

| Clean recording with a valid key | Copy to assets and request silver transcription. | 

| Scan result is not `NO_THREATS_FOUND` | Keep the recording in quarantine and send an SNS alert. | 

| Unexpected object key | Keep the recording in quarantine and send an alert explaining the required format. | 

| Copy or task-start failure | Raise an error so asynchronous Lambda retries can occur. | 

 

### Silver Transcript Task 

 

After a recording is copied into the assets bucket, 

Lambda requests an ECS Fargate task. 

 

The task is configured to: 

 

- Run in the private evals subnet. 

- Use the dedicated evals security group. 

- Run without a public IP address. 

- Receive the recording's S3 object key through the 

`RECORDING_OBJECT_KEY` environment variable. 

 

The ECS task definition and transcription pipeline 

are managed through separate implementation work. 

 

### Monitoring and Alerts 

 

Amazon SNS provides email notifications for: 

 

- Malware scan results that are not clean. 

- Unexpected recording object keys. 

- Promotion failures after automatic retries. 

 

Lambda is configured to retry failed asynchronous 

invocations up to two times. 

 

After retries are exhausted, the failure destination 

sends the event to the encrypted SNS alert topic. 

 

### Security 

 

The promotion process includes the following controls: 

 

- GuardDuty scans recordings before promotion. 

- IAM permissions restrict access to AWS resources. 

- S3 objects are encrypted using AWS KMS. 

- Lambda copies the recording directly between S3 buckets 

without downloading the audio. 

- The silver task runs without a public IP address. 

- Lambda logs are retained for 365 days. 

 

### Related Tickets 

 

- [AIILG-1305: Silver transcript task](https://mhclgdigital.atlassian.net/browse/AIILG-1305) 

- [AIILG-1309: Pipeline entry point and notification](https://mhclgdigital.atlassian.net/browse/AIILG-1309) 

- [AIILG-1355: Task image and build](https://mhclgdigital.atlassian.net/browse/AIILG-1355) 

 

## Annotation and Verification 

 

**Status: Outside this Terraform module** 

 

Once a draft transcript has been generated, an annotator is expected to review and correct it. 

 

The corrected transcript can then be used as a reference when evaluating AI-generated transcripts. 

 

This module does not implement the annotation process or manage the verification status of recordings. 

 

Related work: 

 

- [AIILG-1174: Annotation workflow](https://mhclgdigital.atlassian.net/browse/AIILG-1174) 

 

## Scheduled Evaluations 

 

**Status: Planned / separate implementation work** 

 

The evaluation pipeline is intended to process verified recordings and compare AI-generated outputs against reference material. 

 

Evaluation runs are expected to: 

 

1. Select recordings that have completed the annotation process. 

2. Run the evaluation pipeline. 

3. Generate evaluation outputs. 

4. Calculate performance metrics. 

5. Store outputs and results in the appropriate S3 buckets. 

 

The schedule, recording selection process and results format are not defined by this Terraform module. 

 

Related work: 

 

- [AIILG-1356: Evaluation pipeline](https://mhclgdigital.atlassian.net/browse/AIILG-1356) 

 

## Dependencies 

 

The module depends on existing AWS infrastructure, including: 

 

- A VPC and its CIDR block. 

- An availability zone. 

- An existing private route table. 

- NAT Gateway connectivity. 

- An ECS cluster. 

- An alert email address. 

 

The promotion Lambda also references the silver transcript task definition and its IAM roles. 

 

These task resources must be available for the complete transcription workflow to operate. 

 

## Review Notes 

 

Before relying on the complete evaluation workflow, confirm: 

 

- That the silver transcript task has been deployed. 

- How recordings are marked as verified and annotated. 

- How scheduled evaluations select recordings. 

- The expected structure of evaluation outputs and results. 

- That the documented behaviour matches the deployed AWS configuration. 

 

Related pull request: 

 

- [PR #806: Silver transcript infrastructure](https://github.com/communitiesuk/localai-local-transcribe/pull/806) 