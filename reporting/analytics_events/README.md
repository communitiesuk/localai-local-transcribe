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

If you'd rather not run the export from your own machine:

```bash
reporting/analytics_events/run-in-cloudshell.sh
```

CloudShell can't run the Python export - `pyproject.toml` pins Python `>=3.14` and CloudShell ships 3.9 with no poetry, and `database.py` imports `common.settings`, whose required fields (`APP_URL`, the queue names) are unrelated to the export and would have to be faked in a `.env`. So this wrapper drives the same two `.sql` files through `psql`'s `\copy` instead, producing the same columns and the same filenames. `reporting/aggregate_analytics` has no equivalent: it calls the Plausible API and writes JSON, so it stays on the Python path.

Open CloudShell in the same region as the bastion and database (`eu-west-2`, which is also where CloudShell's persistent home directory lives), then clone this repository there. No `aws sso login` or `AWS_PROFILE` is needed - CloudShell already holds the role you switched to in the console. `psql` and `session-manager-plugin` are installed on first use and cached under `$HOME`; CloudShell resets `/usr/bin` between sessions, so the script reinstalls them each time, which takes a few seconds.

Retrieve the CSVs with Actions -> Download file, one at a time, using the absolute paths the script prints. Then run `clear-output.sh`: the CloudShell home directory persists for around 120 days, so the export outlives the session unless you delete it.

Two framing differences from the Python export, both invisible to any CSV reader but visible in a byte-for-byte diff: `COPY` writes LF line endings rather than CRLF, and writes empty strings as `""` rather than leaving them bare.

## Clearing output

```bash
reporting/analytics_events/clear-output.sh
```

Deletes the contents of `reporting/analytics_events/output/` (the directory itself is left in place).
