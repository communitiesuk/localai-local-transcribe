# Local Transcribe

> [!IMPORTANT]
> Incubation Project: This project is in active development and a work in progress.

Local Transcribe is an application that is designed to simplify the transcription and minuting of meetings in the public sector. Built with modern web technologies and AI-powered transcription and summarisation services, Local Transcribe transforms how government organisations handle meeting documentation by automating the conversion of audio recordings into structured, professional minutes.

## Key Features

**AI-Powered Transcription**: Local Transcribe integrates with multiple transcription services including Azure Speech-to-Text via Azure APIM, automatically selecting the most appropriate service based on audio duration and quality. The system handles various audio formats and automatically converts them to optimize transcription accuracy.

**Professional Meeting Templates**: The application includes specialized templates tailored for different types of government meetings, including Cabinet meetings, planning committees, care assessments, and general-purpose meetings. Each template follows specific formatting standards and style guides required for official documentation.

**Intelligent Minute Generation**: Beyond simple transcription, Local Transcribe uses AI to structure conversations into professional minute formats, applying proper grammar, tense conversion, and formatting rules specific to government documentation standards.

**Multi-Format Audio Support**: Upload recordings in various formats - the system automatically handles conversion and optimization for the best transcription results. Support for mono and multi-channel audio ensures compatibility with different recording setups.

**Data Retention**: Configurable data retention policies ensure compliance with government data handling requirements, with special provisions for different departments' retention policies.

**Real-Time Processing**: Asynchronous processing architecture ensures efficient handling of large audio files, with job status tracking and progress monitoring throughout the transcription and minute generation process.

Local Transcribe streamlines the traditionally time-intensive process of creating meeting minutes, allowing public sector organizations to focus on decision-making rather than documentation overhead.

## Development

### Run the app locally

We use containers to emulate the cloud environment in which Local Transcribe is usually deployed.

1. [Install Docker](https://docs.docker.com/desktop/setup/install/mac-install/).
2. Make a copy of the `.env.example` file and name it `.env`.
3. Run `docker compose up --build`.
4. In the root directory, run `make seed`. This adds the user and organisation you need in order to sign in, and it is safe to run again later. It uses Poetry, so set that up first if you have not already, see [Backend](#backend) below.

This will build and run 5 containers:

1. Frontend app hosted at http://localhost:3000
2. Backend api available at http://localhost:8080
3. Worker service, which process transcriptions and does not have a public facing url
4. Postgres database hosted at http:localhost:5432. Connect with credentials in `.env`
5. ElasticMQ to simulate AWS SQS

Running `docker compose up --watch` will sync local file changes to the docker containers and restart them as appropriate.
Changes made to the frontend aren't always reflected, so when developing locally follow the steps in the [set up your development environment](#set-up-your-development-environment) section below.
Note that `docker compose down` will revert the containers to their base state. See [this issue](https://github.com/docker/compose/issues/11102)

The frontend, backend and worker containers run as non-root users: UID/GID
`1001:1001`, `1000:1000` and `1000:1000`, respectively.

The backend and worker share `./.data` as `/static`. On Linux hosts, prepare
this bind mount before the first start and repair ownership after files have
been created by a previous root-running container:

```bash
mkdir -p .data
sudo chown -R 1000:1000 .data
```

Do not apply this to a database directory.

### Notes

- User authentication and authorisation are turned off for local development. Every request is authorised as the same user, which is defined in `common/auth.py`. That user still has to exist in the database, because the app does not create accounts on login, so a new database leaves you locked out until `make seed` adds it.
- Versioned prompts are tracked for developers via an internal `prompt_version`. If you change a versioned prompt or its prompt-building code, bump the relevant version and mention it in the PR template.

### Set up your development environment

Viewing the app deployed in the container won't consistently update with your local changes. You can view your changes by running the frontend and backend outside of the container. To configure and run the environment locally:

##### Backend
1. [Install Poetry](https://python-poetry.org/docs/).
2. In the root directory, run `poetry install`.
3. Select the generated python interpreter
    - If using VS Code, open the command palette (`Command+Shift+P`), click 'Python: Select Interpreter' and select the 'minute-xxxxxxxxxx' env file Poetry has just created.
4. Start the backend with `make run_backend`.

##### Frontend
1. [Install node](https://github.com/nvm-sh/nvm?tab=readme-ov-file#installing-and-updating).
2. cd into the `./frontend` directory.
3. Run `npm install`.
4. Start the frontend by running `npm run dev`, and access it from `localhost:3000`

#### Docker
Run the other services through docker by running `docker compose up db worker`

### LLM and Transcription Services

If you have access to a supported LLM and Transcription provider, you will need to fill in the associated `.env` variables and configure `common/settings.py` accordingly. For example, to use transcription and LLM services via Azure APIM, update the following values:

##### In `.env`

- Transcription + LLM: `AZURE_APIM_URL`, `AZURE_APIM_API_VERSION`, `AZURE_APIM_ACCESS_TOKEN`, and `AZURE_APIM_SUBSCRIPTION_KEY`.

Note:

- These APIM values can be found on the [Azure APIM Portal](https://portal.api.azc.test.communities.gov.uk/), including:
  - AZURE_APIM_URL in the format `https://{{host}}.gov.uk/{{product_name}}/`
  - AZURE_APIM_API_VERSION in the format `yyyy-mm-dd`
- The `AZURE_APIM_ACCESS_TOKEN` is short lived and so must be regenerated every 2 hours. Run `./get-apim-token.sh` from the project root to fetch a fresh token and update `.env` automatically.

##### In `common/settings.py`:

- Update `FAST_LLM_PROVIDER`, `FAST_LLM_MODEL_NAME`, `BEST_LLM_PROVIDER`, and `BEST_LLM_MODEL_NAME` correspondingly.

This should be sufficient for local development. Keys related to 'AWS', 'Google cloud', and 'other' (Sentry) are not required. After updating `.env`, restart the Docker container to apply changes

## Project structure

#### `frontend/`

The frontend uses Next.js. Calls to the API are made from the client-side and proxied api using Next's middleware. All API calling code is auto-generated by [Hey API](https://heyapi.dev/), the config for this can be found in `frontend/openapi-ts.config.ts`. It uses the api running locally to get the openapi.json, so to regenerate the types run the docker compose, and then run `npm run openapi-ts` in `frontend/`. CI generates the spec from the backend and fails if it does not match the committed `frontend/openapi.json`, so a backend change that alters the API has to include the regenerated file.

#### `backend/`

The backend uses FastAPI and is responsible for making initial database writes and sending long running processes to a queue (typically SQS)

#### `worker/`

The worker reads from the queue and executes transcription/file conversion/llm calls, and updates the database with the results

## Deployment

### Turn off production

With repository write access, open [Actions → Enable Maintenance Mode and Apply - Production](https://github.com/communitiesuk/localai-local-transcribe/actions/workflows/enable-maintenance-mode.yml).
Choose **Run workflow**, select **production**, type `DANGER`, give a non-sensitive reason and run it.
No local tools or AWS login are needed. Check [the site](https://local-transcribe.communities.gov.uk) from the UK
and confirm the production Slack channel received the message. If only Slack failed, share the run summary manually.

**Keep the site offline:** pause production deploys, including any already queued. Have a repository admin set
**Settings → Secrets and variables → Actions → Variables → `PROD_MAINTENANCE_MODE_ON`** to `true`
before starting another deployment. The emergency workflow changes CloudFront, not this variable.
An unset variable defaults to `false`. To reopen, set it to `false` and run **deploy** from the
**production** branch with **production** selected.

**One-time setup:** release the workflow and deployment changes to both `development` (default branch)
and `production`. Verify the existing Actions secrets `PROD_AWS_ACCOUNT_ID`, `PROD_ALARM_EMAIL_ADDRESSES`
and `SLACK_WEBHOOK_PROD` are available and the webhook posts to the intended incident channel.
Create the repository variable `PROD_MAINTENANCE_MODE_ON` with value `false` while the site is live.
The workflow reuses the production branch's AWS OIDC role; no new credentials or GitHub environment are needed.

#### Requirements

1. [Install the AWS CLI](https://docs.aws.amazon.com/cli/latest/userguide/getting-started-install.html).
2. [Install Terraform](https://developer.hashicorp.com/terraform/install).

#### AWS access

Set up your AWS SSO profile by running:

```bash
aws configure sso --profile <your-profile>
```

I recommend using a profile name that includes the account name, e.g. `staging-developer_role-929514686841` to avoid confusion if you have access to multiple accounts.

Enter the following when prompted:
- SSO start URL: shared with you separately
- SSO region: `eu-west-2`
- SSO Session: choose a name, e.g. `local-transcribe-dev`
- SSO Registration scopes: `sso:account:access` (this might be the default)
- Account ID: the development account ID, also shared with you separately
- Role: the developer role you have been assigned (likely 'developer_role')
- Profile name: choose a name, e.g. `developer_role_staging` or `developer_role-929514686841`

Then log in using your MHCLG super user account (`suxxxxxxx@mhclg.onmicrosoft.com`) and set the profile as the default for your session:

```bash
aws sso login --profile <your-profile>
export AWS_PROFILE=<your-profile>
```

#### Build and push helper script

> [!WARNING] You must run this on an ARM64 host machine (e.g. Apple silicon) to build images for the correct architecture. Running on an x86 machine will build images that are incompatible with our AWS environment.

The `build-and-push.sh` script builds Docker images, pushes them to ECR, and runs `terraform plan`/`apply` against the target environment:

Ask in slack for the current alarm email address to use in development, and then run:

```bash
export TF_VAR_alarm_email_addresses='{"primary":"the_email_address_you_just_got_from_slack"}'
./build-and-push.sh [--environment development] [--tag <tag>] [frontend] [backend] [worker]
```

- `--environment` defaults to `development`; `--tag` defaults to the current git short SHA
- Optionally list one or more services to build (default: all three)

#### Terraform (development)

> [!WARNING]
> Ad-hoc Terraform runs can cause the state to drift out of sync with deployments from the development branch. Only run these commands when necessary, and always review the plan carefully before applying, it might be helpful to review with someone else too if you're unsure or anything looks risky.

To run Terraform commands directly against the development environment:

```bash
export TF_VAR_alarm_email_addresses='{"primary":"alerts@example.com"}'
cd terraform/development
terraform init
terraform plan [-var="image_tag=<tag>"]
```
Then review the plan output carefully to check for any unexpected changes. If everything looks good, apply the changes with:
```bash
terraform apply [-var="image_tag=<tag>"]
```

> [!WARNING]
> Don't exit `terraform plan` with `CTRL+C` or by closing the terminal window, as this can cause the state to become locked. If this happens, run `terraform force-unlock` with the lock ID provided in the error message.

This uses an S3 remote backend — AWS credentials with access to the `local-transcribe-tfstate-development` bucket are required. Yours should have been included in the permissions for the developer role you were assigned.

##### Troubleshooting

If you see the following error when running `terraform plan`

```
terraform plan 
╷
│ Error: No valid credential sources found
```

You probably don't have your AWS profile selected, try running `aws sso login --profile <your-profile>` and then `export AWS_PROFILE=<your-profile>`.

#### Setting up a new environment from scratch

Follow the [instructions above](#aws-access) to set up your AWS cli.
Make sure to set an appropriate profile name and `export AWS_PROFILE=<your profile>` before proceeding.

Run `aws sts get-caller-identity` to confirm you're using the correct account. The 'account number' should match the account ID for the environment you're trying to set up.

##### Bootstrapping the Terraform backend

1. Create `terraform/<env>/` and `terraform/<env>/backend/` by copying from `terraform/development/`, replacing all instances of `development` with your environment name and updating the domain names in `main.tf`.
2. In `terraform/<env>/backend/main.tf`, comment out the `backend "s3"` block near the top of the file.
3. `cd` into `terraform/<env>/backend` and run `terraform init` followed by `terraform apply`. The plan should show the creation of an S3 bucket called `local-transcribe-tfstate-<env>`. If everything looks correct, run `terraform apply`.
4. Once the bucket exists in the AWS console, uncomment the `backend "s3"` block and run `terraform init` again. You will be prompted to migrate the local state to the remote backend.
5. After the migration is complete, run `terraform plan` to confirm that everything is working correctly. The plan should show no changes.
6. Delete the `terraform.tfstate` and `terraform.tfstate.backup` files from the local `terraform/<env>/backend/` directory, as these are no longer needed.

##### Setting up initial networking and requesting SSL certificates

1. In the new environment's `variables.tf` set `ssl_certs_created` defaulting to `false`
2. `cd` into `terraform/<env>` and run `terraform init`, then:

```bash
terraform apply -target module.networking -target module.frontdoor -target module.certificates
```

Note: This may take up to around 10 minutes to complete.

If there is an error about unable to create some resources, try running the command again.
This is likely due to some race conditions in the module creation order we still have yet to work out.

3. Use the values in the terraform output to complete the DNS change request to MHCLG (see below).

##### Requesting DNS changes from MHCLG

Use the terraform output to complete a copy of the 'DNS Change Request Form -v2.xlsx' file in the root of the repository as follows:

- For each item in the `cloudfront_certificate_validation` and `load_balancer_certificate_validation` blocks of the output, add a row to the table where:
  - 'Change Type' is 'Add'
  - 'Requested by' is your name
  - 'Record Type' is the value from `resource_record_type`
  - 'Domain' is either `test.communities.gov.uk` or `service.gov.uk`, whichever appears as part of the value in `domain_name`
  - 'Name' is the value from `resource_record_name`
  - 'Content' is the value from `resource_record_value`
  - 'TTL' is '1 hr'
  - 'Proxy status' is 'DNS only'
  - 'Additional comment or Reason for this change' is 'Setting up environment for Local Transcribe'
- For each item in the `cloudfront_certificate_validation` block, add an additional row where:
  - 'Change Type' is 'Add'
  - 'Requested by' is your name
  - 'Record Type' is 'CNAME'
  - 'Domain' is either `test.communities.gov.uk` or `service.gov.uk`, whichever appears as part of the value in `domain_name`
  - 'Name' is the value from `domain_name`
  - 'Content' is the value from `cloudfront_dns_name`
  - 'TTL' is '1 hr'
  - 'Proxy status' is 'DNS only'
  - 'Additional comment or Reason for this change' is 'Setting up environment for Local Transcribe'
- For each item in the `load_balancer_certificate_validation` block, add an additional row where:
  - 'Change Type' is 'Add'
  - 'Requested by' is your name
  - 'Record Type' is 'CNAME'
  - 'Domain' is either `test.communities.gov.uk` or `service.gov.uk`, whichever appears as part of the value in `domain_name`
  - 'Name' is the value from `domain_name`
  - 'Content' is the value from `load_balancer_dns_name`
  - 'TTL' is '1 hr'
  - 'Proxy status' is 'DNS only'
  - 'Additional comment or Reason for this change' is 'Setting up environment for Local Transcribe'

Note that DNS changes typically take around a week to be processed.

Once the spreadsheet is completed, create a ServiceNow request with MHCLG using the general 'Request' option with the following details:

- 'What is it that you require?' → "Creation of DNS records"
- 'Why do you require it?' → "We are setting up the environment for Local Transcribe in AWS. As part of this we need DNS records for the sub-domains and associated certificates."
- Attach the completed spreadsheet to the request.

##### Setting up the rest of the environment

###### 1. Check certificate validation
Once MHCLG have made the DNS changes you should check if the certificates have been validated.

Log into the AWS console and navigate to Certificate Manager in the region you're deploying to. Check that the certificates with the domain
names matching the terraform output have a status of 'Issued' — this means they have been validated. There should be one certificate in
`eu-west-2` for the load balancer, and one in `us-east-1` for cloudfront.

If you see 'Issued' continue to the next steps, the certificates have been successfully validated.

If you see 'Failed' it might be because it's been over 72 hours since you did the deployment. If that's the case you need to trigger a new deployment.
Run `terraform apply -target module.networking -target module.frontdoor -target module.certificates` to trigger the certificate creation again.
Note this is somewhat deterministic, so it should create the same certificates and you won't need to send a new DNS change request. After a couple of minutes,
the certificates should become 'issued' in the AWS console.

###### 2. Deploy the rest of the infrastructure

After the certificates have been validated:

Update `variables.tf` to set `ssl_certs_created` to `true` to avoid having to pass this variable in future runs.

then run:

```bash
terraform apply -var ssl_certs_created=true -var='alarm_email_addresses={"primary":"<email>"}'
```

This will create all remaining resources including ECS services, the RDS database, SQS queues, and Secrets Manager secrets. The secrets will be created but not populated — you will need to populate them manually via the AWS console before the service will function correctly.

If you get an error about resources not existing when you run this command, try running it again. This is likely due to some race conditions in the module creation order we still have yet to work out.

###### 3. Populate secrets

Navigate to SSM Parameter Store in the AWS console and update the following parameters:

| Parameter | Where to find                                                                                                                  |
|-----------|--------------------------------------------------------------------------------------------------------------------------------|
| `/local-transcribe/azure/apim_tenant_id` | Securely stored ask the team, originally provided by the APIM team.                                                            |
| `/local-transcribe/azure/apim_client_id` | Securely stored ask the team, originally provided by the APIM team.                                                            |
| `/local-transcribe/azure/apim_client_secret` | Securely stored ask the team, originally provided by the APIM team.                                                            |
| `/local-transcribe/azure/apim_scope` | should take the value `api://api.azc.test.communities.gov.uk/.default` at least for non-prod environments.                     |
| `/local-transcribe/azure/apim_subscription_key` | Corresponds to subscription within a product in APIM, find on the [APIM site](https://portal.api.azc.test.communities.gov.uk). |

###### 4. Set up Internal Access (OIDC)

The ALB authenticates users against GDS Internal Access (`sso.service.security.gov.uk`) and injects a signed `x-amzn-oidc-data` header that the app verifies.

Register a client in Internal Access with:

- `redirect_urls`: `https://<app-host>/oauth2/idpresponse` (the CloudFront alias, e.g. `https://development.local-transcribe.test.communities.gov.uk/oauth2/idpresponse` — the path is fixed by ALB)
- `allowed_domains`: `communities.gov.uk`
- `prompt`: leave unset

> [!WARNING]
> Do not set `prompt` to `none` — ALB expects the IdP to show a login page, so first-time logins will fail.

Store the credentials in SSM via the AWS console, updating the `SecureString` values for:

- `/local-transcribe/oidc_secrets/client_id`
- `/local-transcribe/oidc_secrets/client_secret`

Set `enable_oidc_auth = true` in the environment's `terraform/<env>/main.tf` and apply.

> [!NOTE]
> If OIDC is being enabled on an environment that was previously deployed without it, CloudFront may still be serving cached unauthenticated HTML — unauthenticated users will see the app shell on first visit and only get redirected to Internal Access after interacting with the page. Invalidate the cache to fix:
> ```bash
> aws cloudfront create-invalidation --distribution-id <DISTRIBUTION_ID> --paths "/*"
> ```

> [!NOTE]
> If the client ID or secret are updated in SSM after the deployment that enabled Internal Access, the ALB rule and ECS tasks won't pick up the new values. Taint them and redeploy:
> ```bash
> terraform taint 'module.frontdoor.aws_lb_listener_rule.authentication[0]'
> terraform taint module.ecs.aws_ecs_task_definition.frontend
> terraform taint module.ecs.aws_ecs_task_definition.backend
> terraform taint module.ecs.aws_ecs_task_definition.worker
> ```
> You'll need to do this if you see a client_id - unknown error in the URL bar when being redirected to Internal Access, or an unauthorised error when reaching Local Transcribe — there are likely other failure modes too.

###### 5. Enable Database IAM authentication

We now need to enable IAM authentication for the database user, this is the mechanism by which the ECS tasks will connect to the database.

We will be connecting to the database via the bastion and then granting the `rds_iam` role to the database user.


Using the AWS CLI (see [AWS Access](#aws-access)), authenticate and then use the AWS console to find the:
- Running bastion instance ID (`EC2 > Instances`)
- RDS endpoint (`Aurora and RDS > Databases > <our database> > Connectivity & Security > Endpoints > Endpoint`)
- DB name (`Aurora and RDS > Databases > <our database> > Configuration > DB name`)
- Database username is a terraform variable. (see e.g. `development/main.tf`)
- Database password from Secrets Manager (`AWS Secrets Manager > <database password secret>`)

Using this information you can start an SSM session tunnelling to the database using the command, replacing any $variable with the values you found:

```bash
aws ssm start-session \
  --region "eu-west-2" \
  --target "$BASTION_INSTANCE_ID" \
  --document-name AWS-StartPortForwardingSessionToRemoteHost \
  --parameters "{\"host\":[\"$RDS_ENDPOINT\"],\"portNumber\":[\"5432\"],\"localPortNumber\":[\"5432\"]}" &
```

(The `&` at the end runs the command in the background so you can continue using the terminal)

This opens a proxy on port 5432 on local machine to the database. Then continue connecting via

```bash
psql -h 127.0.0.1 -U $DB_USERNAME -d $DB_NAME 
```

and enter the password when prompted. This should drop you to a postgres shell e.g.

```
localtranscribedb=>
```

You now need to grant the `rds_iam` role to the database user. Run the following command in the postgres shell:

```sql
GRANT rds_iam TO $DB_USERNAME;
```

where as before you substitute `$DB_USERNAME` with the username you found in SSM parameter store.

> [!WARNING]
> Enabling IAM authentication disables password authentication for the database user. Only IAM auth will work from now on.

After IAM authentication is enabled, you can use `./connect-to-aws-db.sh` to make further connections to the database without having to manually set up the SSM session and psql connection.
You'll need to have the AWS CLI installed and configured with the correct profile, and have the `psql` command available in your path.

###### 6. Push images

Run the `build-and-push.sh` script as described above to build and push the latest images to ECR, and trigger a deployment.

Ensure you're using the correct AWS profile.

```bash
export TF_VAR_alarm_email_addresses='{"primary":"email_address_to_recieve alarms"}'
./build-and-push.sh --environment <env>
```

###### 7. Verify deployment

Visit the site, it should be working. You can also check the ECS service to see if the tasks are running correctly.

If there are issues uploading a meeting recording this might be a CORs issue, check the network tab in the browser dev tools to see if there are any errors with the S3 upload call.
Redeploying the S3 bucket and uploads bucket modules might fix this use the command
```bash
terraform apply -target module.s3_bucket_uploads -target module.s3_bucket
```
from the environment. Waiting a couple of hours also seemed to resolve this on its own.

#### Architecture diagram

Local Transcribe was developed to run on AWS and/or Azure, with abstractions available for message queues and cloud storage.

<img src="local_transcribe_cloud_architecture.png" height="800" alt="Local Transcribe architecture diagram"/>

#### Database Schema

<img src="local_transcribe_database_schema.png" height="800" alt="Local Transcribe database schema" />

#### Sentry setup (optional)

To set up sentry for telemetry, create an account at [sentry.io](sentry.io).

- Navigate to the `projects` page
- Click `Create project`
- Select `FASTAPI` as project type
- Click create
- On the following page, in the `Configure SDK`, copy the value for `dsn=` **KEEP THIS SECRET**
- Navigate to the SSM parameter store entry for your deployed application
- Replace `SENTRY_DSN` value with the value you copied

## Testing

To run unit tests:

```bash
make test
```

For transcription service evaluation, see [evals/transcription/README.md](evals/transcription/README.md).

### Testing paid APIs and LLM prompt evaluations

A special set of tests are available to evaluate paid calls to LLM providers. Since we don't want to run this all the
time, we enable these with:

```bash
ALLOW_TESTS_TO_ACCESS_PAID_APIS=1
```

is in your `.env` file.

In order to run some tests, you will need some preprocessed transcript `.json` files. These should be located in
the top level `.data` dir in the repo. Within this directory, different subdirectories are routed to
different tests (see [test_queues_e2e.py](tests/test_queues_e2e.py) for an example).

## Adding custom templates

You can add your own templates by implementing either the `SimpleTemplate` or `SectionTemplate` protocols (see [here](backend/templates/types.py))
Simply put them in the [templates](backend/templates) directory, and they will automatically be discovered when the backend starts.

## Type Checking

```bash
poetry install --with dev

poetry run mypy .
# check entire project

poetry run mypy path/to/file.py
# check a specific file
```

mypy analyses type hints to catch type-related bugs before runtime. Run it before committing (further validation occurs during the CI/CD process) changes.
