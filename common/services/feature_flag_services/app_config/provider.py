"""AppConfigProvider: implements `FeatureFlagProvider` using AWS AppConfig.

Reads via the appconfig-agent ECS sidecar, which polls AppConfig and serves the latest
configuration locally - matching the AWS.AppConfig.FeatureFlags JSON shape (see
terraform/modules/app_config/feature_flags).

For local development, see `LocalProvider` (common/services/feature_flag_services/local/provider.py)
instead, which reads the local feature flags file straight from disk.
"""

from __future__ import annotations

from typing import Any

import httpx

from common.services.feature_flag_services.types import (
    ErrorCode,
    FlagResolution,
    ProviderNotConfiguredError,
    ResolutionReason,
)
from common.settings import get_settings

APPCONFIG_AGENT_PORT = 2772


class AppConfigProvider:
    """Implements `FeatureFlagProvider` by reading from AWS AppConfig via the appconfig-agent."""

    name = "app_config"

    async def resolve_boolean(
        self,
        flag_key: str,
        default_value: bool,
    ) -> FlagResolution[bool]:
        config = await self._get_config()

        flag = config.get(flag_key)
        if flag is None:
            return FlagResolution(
                value=default_value,
                reason=ResolutionReason.ERROR,
                error_code=ErrorCode.FLAG_NOT_FOUND,
                error_message=f"Flag '{flag_key}' not found in AppConfig configuration",
            )

        enabled = bool(flag.get("enabled", default_value))
        return FlagResolution(value=enabled, reason=ResolutionReason.STATIC if enabled else ResolutionReason.DISABLED)

    async def get_all_flags(self) -> dict[str, Any]:
        """Return the full AppConfig configuration document."""
        config: dict[str, Any] = await self._get_config()
        return config

    async def _get_config(self) -> Any:
        settings = get_settings()

        if (
            not settings.APP_CONFIG_APPLICATION_ID
            or not settings.APP_CONFIG_ENVIRONMENT_ID
            or not settings.APP_CONFIG_CONFIGURATION_PROFILE_ID
        ):
            msg = "AppConfig is not configured for this environment (APP_CONFIG_* settings are unset)"
            raise ProviderNotConfiguredError(msg)

        return await self._get_config_via_agent(
            settings.APP_CONFIG_APPLICATION_ID,
            settings.APP_CONFIG_ENVIRONMENT_ID,
            settings.APP_CONFIG_CONFIGURATION_PROFILE_ID,
        )

    @staticmethod
    async def _get_config_via_agent(application_id: str, environment_id: str, configuration_profile_id: str) -> Any:
        url = (
            f"http://localhost:{APPCONFIG_AGENT_PORT}/applications/{application_id}"
            f"/environments/{environment_id}/configurations/{configuration_profile_id}"
        )
        async with httpx.AsyncClient() as client:
            response = await client.get(url)
            response.raise_for_status()
            return response.json()
