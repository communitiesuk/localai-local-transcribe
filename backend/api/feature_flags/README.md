# Feature flags (AppConfig)

Reading feature flag values from the backend, via the provider-agnostic interface in
`common/services/feature_flag_services/`:

- In deployed environments (ECS), reads via AWS AppConfig's `appconfig-agent` sidecar over HTTP
  (`AppConfigProvider`).
- Locally, always reads `terraform/modules/app_config/feature_flags/feature_flags_local.json`
  straight off disk instead (`LocalProvider`). Note this reflects your local working copy of the file, not necessarily what's actually deployed. 
  `LocalProvider` is selected automatically whenever `settings.ENVIRONMENT` is `local`, regardless of `FEATURE_FLAG_PROVIDER_NAME`.

## Architecture

See `common/services/feature_flag_services/base.py` for the `FeatureFlagProvider` interface and
`common/services/feature_flag_services/client.py` for the `FeatureFlagsClient` facade used by
application code. 

### Current providers

- `AppConfigProvider` (`common/services/feature_flag_services/app_config/provider.py`) - backed by
  AWS AppConfig, selected via `settings.FEATURE_FLAG_PROVIDER_NAME`.
- `LocalProvider` (`common/services/feature_flag_services/local/provider.py`) - reads the local
  feature flags file from disk; provider-agnostic and always used in the
  local environment.


## Usage

A CLI entrypoint is also provided for manual testing without needing to run the full backend:

```bash
poetry run python -m backend.api.feature_flags.main                     # full config JSON
poetry run python -m backend.api.feature_flags.main {target_flag}  # single flag's enabled value
```
