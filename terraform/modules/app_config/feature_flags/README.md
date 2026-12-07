# Feature flags

This directory holds the per-environment AppConfig feature flag definitions
(`feature_flags_<environment>.json`), each with a `flags` map (name +
description) and a matching `values` map (`enabled: true/false`).

## Naming convention

Flag names should follow `<action_verb>_<feature>`, e.g.:

- `disable_offline_recordings`
- `use_login_ui_v2`

Pick an action verb that describes what the flag does when **enabled**
(`disable`, `enable`, `render`, `hide`, etc.), followed by the feature it
affects. This makes the flag's effect clear from its name alone, without
needing to check whether `enabled: true` turns something on or off.
