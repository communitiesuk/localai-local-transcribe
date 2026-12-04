# Feature flags (AppConfig)

Reading AppConfig feature flag values from the backend, via the provider-agnostic interface in
`common/services/feature_flag_services/`:

- In deployed environments (ECS), reads via the `appconfig-agent` sidecar over HTTP.
- Locally, reads `terraform/modules/app_config/feature_flags/feature_flags_local.json` straight off
  disk instead - no sidecar, AWS credentials, or `APP_CONFIG_*` settings required. Note this
  reflects your local working copy of the file, not necessarily what's actually deployed.

## Architecture

See `common/services/feature_flag_services/base.py` for the `FeatureFlagProvider` interface and
`common/services/feature_flag_services/client.py` for the `FeatureFlagsClient` facade used by
application code. `AppConfigProvider` (`common/services/feature_flag_services/app_config/provider.py`) is
the only provider implemented so far, selected via `settings.FEATURE_FLAG_PROVIDER_NAME`.

## Usage

A CLI entrypoint is also provided for manual testing without needing to run the full backend:

```bash
poetry run python -m backend.api.feature_flags.main                     # full config JSON
poetry run python -m backend.api.feature_flags.main {target_flag}  # single flag's enabled value
```
