# Analytics events export

Full export of the first-party `analytics_event` and `organisation` tables - every event type, from the first event up to the end of the last full UTC day. Writes `analytics_events_<timestamp>.csv` and `organisations_<timestamp>.csv` into `reporting/analytics_events/output/`, where `<timestamp>` is the UTC run time as `YYYY-MM-DD_HH-MM` (shared by both files from the same run).

## Columns

`analytics_events_<timestamp>.csv`: `id, occurred_datetime (UTC), event_type, evaluation_id, organisation_id, recording_id, source_id, event_metadata`.

`event_metadata` is the raw JSONB column serialised as text, blank when the event has no metadata. It is exported whole rather than flattened into a column per key, so keys added to `AnalyticsEventMetadata` (`common/database/postgres_models.py`) show up in the export without a change here. Which keys an event carries depends on its type - see that class for the full set.

A run with no events in range writes a header-only `analytics_events_<timestamp>.csv` rather than failing, so both files are always produced.

Note that this replaces the earlier flattened `edit_type, recording_source, template_id, transcription_id, audio_duration_seconds` columns, so anything reading exports from before AIILG-1248 by column position or name needs updating.

`organisations_<timestamp>.csv`: `organisation_id, organisation_name`.

## Running

Uses the same database connection settings as `reporting/aggregate_analytics` (`common/database/database_credentials.py`, `POSTGRES_*`, `ENVIRONMENT`). From the repository root, for local Postgres (docker compose), with `POSTGRES_*` in the root `.env`:

```bash
poetry run python -m reporting.analytics_events
```

For an AWS environment, log in first, then use the wrapper. It opens the tunnel (`connect-to-aws-db.sh --tunnel-only`), sets `ENVIRONMENT` (default: `production`), `POSTGRES_*`, `POSTGRES_HOSTADDR`, `POSTGRES_IAM_PORT` and `RDS_CA_BUNDLE_PATH` for the run, then closes the tunnel. Needs the `aws` CLI and `session-manager-plugin`:

```bash
aws sso login --profile <your-profile>
export AWS_PROFILE=<your-profile>
reporting/analytics_events/run-with-tunnel.sh
```

This exports real user/organisation data (first-party analytics events, not sample data) - treat the output CSVs accordingly and avoid committing them.

### From AWS CloudShell

`run-in-cloudshell.sh` exports the same two CSVs from AWS CloudShell, so nothing has to be installed on your own machine and no SSO login or `AWS_PROFILE` is involved. Useful if you only occasionally need an export, or don't have the local Python toolchain set up.

#### 1. Open CloudShell in the right account and region

In the console, switch to the account for the environment you want (`production` unless you pass `--environment`), then set the region picker to `eu-west-2` *before* opening CloudShell. Both matter: the bastion and database are in `eu-west-2`, and CloudShell's persistent home directory is per-region, so opening it elsewhere gives you a different, empty home each time.

`aws sts get-caller-identity` confirms which account and role you landed in.

#### 2. Clone this repository

It's a public repository, so this needs no credentials, SSH key or access token:

```bash
git clone --depth 1 --branch analytics/cloudshell-data-extract https://github.com/communitiesuk/localai-local-transcribe.git
cd localai-local-transcribe
```

The `--branch` is needed because this script isn't on `development` yet - a plain clone gives you a tree without `run-in-cloudshell.sh`. Drop it once `analytics/cloudshell-data-extract` has merged.

#### 3. Run the export

```bash
reporting/analytics_events/run-in-cloudshell.sh
```

The first run spends around 30 seconds installing `session-manager-plugin` and the postgresql client (CloudShell gives you passwordless `sudo`). It then opens the tunnel, writes both CSVs into `output/`, closes the tunnel and prints the two absolute paths.

#### 4. Download the CSVs, then delete them

Use Actions -> Download file with one of the absolute paths the script printed, one file per dialog. Then clear the output:

```bash
reporting/analytics_events/clear-output.sh
```

Worth doing rather than leaving for later: the CloudShell home directory persists for around 120 days, so real user data left there outlives your session by months.

#### Re-running later

The home directory survives, so the clone is still in place - `git pull` then run the script again. The session-manager-plugin rpm stays cached under `~/.cache/local-transcribe/`, but CloudShell resets `/usr/bin` between sessions, so the script reinstalls it each time. That takes a few seconds and no download.

#### Notes

Permissions are the same ones `run-with-tunnel.sh` needs - `ec2:DescribeInstances`, `rds:DescribeDBInstances`, `rds-db:connect` as `dbuser/postgres`, and `ssm:StartSession` on the bastion through the port-forwarding document. If the local wrapper works for you against an environment, this does too, provided the role you switch to in the console carries the same policies as the profile you use locally.

The script uses `psql` rather than the Python export because CloudShell can't run the latter: `pyproject.toml` pins Python `>=3.14` and CloudShell ships 3.9 with no poetry, and `database.py` imports `common.settings`, whose required fields (`APP_URL`, the queue names) are unrelated to the export and would have to be faked in a `.env`. Driving the same two `.sql` files through `\copy` avoids all of that and keeps the two exports identical in content. `reporting/aggregate_analytics` has no CloudShell equivalent: it calls the Plausible API and writes JSON, so it stays on the Python path.

Two framing differences from the Python export, both invisible to any CSV reader but visible in a byte-for-byte diff: `COPY` writes LF line endings rather than CRLF, and writes empty strings as `""` rather than leaving them bare.

## Clearing output

```bash
reporting/analytics_events/clear-output.sh
```

Deletes the contents of `reporting/analytics_events/output/` (the directory itself is left in place).
