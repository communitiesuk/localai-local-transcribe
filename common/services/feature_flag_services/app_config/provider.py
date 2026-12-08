"""AppConfigProvider: implements `FeatureFlagProvider` using AWS AppConfig.

In deployed environments, reads via the appconfig-agent ECS sidecar, which polls AppConfig and
serves the latest configuration locally - matching the AWS.AppConfig.FeatureFlags JSON shape
(see terraform/modules/app_config/feature_flags.json).

Locally, reads the feature_flags.json file straight off disk instead - no sidecar, AWS
credentials, or APP_CONFIG_* settings are needed. This reflects the local working copy of the
file rather than whatever is actually deployed.
"""

from __future__ import annotations

import asyncio
import json
from pathlib import Path
from typing import Any

import httpx

from common.services.feature_flag_services.types import (
    ErrorCode,
    EvaluationContext,
    FlagResolution,
    ProviderNotConfiguredError,
    ResolutionReason,
)
from common.settings import get_settings

APPCONFIG_AGENT_PORT = 2772

# common/services/feature_flag_services/app_config/provider.py -> common/ -> repo root
REPO_ROOT = Path(__file__).resolve().parent.parent.parent.parent.parent
DEFAULT_FEATURE_FLAGS_FILE = (
    REPO_ROOT / "terraform" / "modules" / "app_config" / "feature_flags" / "feature_flags_local.json"
)


class AppConfigProvider:
    """Implements `FeatureFlagProvider` by reading from AWS AppConfig (or a local file copy)."""

    name = "app_config"

    async def resolve_boolean(
        self,
        flag_key: str,
        default_value: bool,
        context: EvaluationContext | None = None,  # noqa: ARG002
    ) -> FlagResolution[bool]:
        config = await self._get_config()

        flag = config.get("values", {}).get(flag_key)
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

        if settings.ENVIRONMENT.lower() == "local":
            return await asyncio.to_thread(self._get_config_from_file)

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

    @staticmethod
    def _get_config_from_file() -> Any:
        return json.loads(DEFAULT_FEATURE_FLAGS_FILE.read_text())
