# Feature flags

This directory holds the per-environment AppConfig feature flag definitions
(`feature_flags_<environment>.json`), each with a `flags` map (name +
description) and a matching `values` map (`enabled: true/false`).

## Naming convention

Flag names should follow `<feature>_<intent>`, e.g.:

- `offline_recordings_enabled`
- `login_ui_v2_enabled`

Lead with the feature, followed by the intent it's gated on (`enabled`,
`hidden`, `rendered`, etc.). Naming it this way
means `enabled: true` always reads as "this feature is on", with no
double negatives to navigate.
