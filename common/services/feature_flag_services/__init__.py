"""Provider-agnostic feature flag evaluation, loosely inspired by the OpenFeature spec
(https://openfeature.dev/specification/sections/providers)
"""

from __future__ import annotations

from common.services.feature_flag_services.app_config import AppConfigProvider
from common.services.feature_flag_services.base import FeatureFlagProvider
from common.services.feature_flag_services.client import FeatureFlagsClient
from common.services.feature_flag_services.local import LocalProvider
from common.services.feature_flag_services.types import (
    ErrorCode,
    FeatureFlagProviderError,
    FlagResolution,
    ProviderNotConfiguredError,
    ResolutionReason,
)
from common.settings import get_settings

feature_flag_providers: dict[str, type[FeatureFlagProvider]] = {
    AppConfigProvider.name: AppConfigProvider,
    LocalProvider.name: LocalProvider,
}


def get_feature_flags_client(provider_name: str) -> FeatureFlagsClient:
    """Return a `FeatureFlagsClient` for `provider_name`.
    Defaults to `LocalProvider` in the local environment.
    """
    settings = get_settings()
    selected_provider_name = LocalProvider.name if settings.ENVIRONMENT.lower() == "local" else provider_name

    provider_cls = feature_flag_providers.get(selected_provider_name)
    if not provider_cls:
        msg = f"Invalid feature flag provider name: {selected_provider_name}"
        raise ValueError(msg)

    provider: FeatureFlagProvider = provider_cls()
    return FeatureFlagsClient(provider)


__all__ = [
    "ErrorCode",
    "FeatureFlagProvider",
    "FeatureFlagProviderError",
    "FeatureFlagsClient",
    "FlagResolution",
    "ProviderNotConfiguredError",
    "ResolutionReason",
    "get_feature_flags_client",
]
