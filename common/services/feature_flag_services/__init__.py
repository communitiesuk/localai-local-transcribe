"""Provider-agnostic feature flag evaluation, loosely inspired by the OpenFeature spec
(https://openfeature.dev/specification/sections/providers) - simplified to this codebase's needs
(boolean resolution only, no hooks/events) and currently backed solely by AWS AppConfig.
"""

from __future__ import annotations

from common.services.feature_flag_services.app_config import AppConfigProvider
from common.services.feature_flag_services.base import FeatureFlagProvider
from common.services.feature_flag_services.client import FeatureFlagsClient
from common.services.feature_flag_services.types import (
    ErrorCode,
    EvaluationContext,
    FeatureFlagProviderError,
    FlagResolution,
    ProviderNotConfiguredError,
    ResolutionReason,
)

feature_flag_providers: dict[str, type[FeatureFlagProvider]] = {
    AppConfigProvider.name: AppConfigProvider,
}


def get_feature_flags_client(provider_name: str) -> FeatureFlagsClient:
    provider_cls = feature_flag_providers.get(provider_name)
    if not provider_cls:
        msg = f"Invalid feature flag provider name: {provider_name}"
        raise ValueError(msg)

    provider: FeatureFlagProvider = provider_cls()
    return FeatureFlagsClient(provider)


__all__ = [
    "ErrorCode",
    "EvaluationContext",
    "FeatureFlagProvider",
    "FeatureFlagProviderError",
    "FeatureFlagsClient",
    "FlagResolution",
    "ProviderNotConfiguredError",
    "ResolutionReason",
    "get_feature_flags_client",
]
