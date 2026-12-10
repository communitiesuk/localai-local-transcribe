"""LocalProvider: implements `FeatureFlagProvider` by reading feature flags straight from the
local working copy of feature_flags_local.json, bypassing any remote feature flag service reflecting
the local copy of the file rather than a deployed environment's.
"""

from __future__ import annotations

import asyncio
import json
from pathlib import Path
from typing import Any

from common.services.feature_flag_services.types import (
    ErrorCode,
    FlagResolution,
    ResolutionReason,
)

REPO_ROOT = Path(__file__).resolve().parent.parent.parent.parent.parent
DEFAULT_FEATURE_FLAGS_FILE = (
    REPO_ROOT / "terraform" / "modules" / "app_config" / "feature_flags" / "feature_flags_local.json"
)


class LocalProvider:
    """Implements `FeatureFlagProvider` by reading `feature_flags_local.json` straight from disk."""

    name = "local"

    async def resolve_boolean(
        self,
        flag_key: str,
        default_value: bool,
    ) -> FlagResolution[bool]:
        config = await self._get_config()

        flag = config.get("values", {}).get(flag_key)
        if flag is None:
            return FlagResolution(
                value=default_value,
                reason=ResolutionReason.ERROR,
                error_code=ErrorCode.FLAG_NOT_FOUND,
                error_message=f"Flag '{flag_key}' not found in local feature flags file",
            )

        enabled = bool(flag.get("enabled", default_value))
        return FlagResolution(value=enabled, reason=ResolutionReason.STATIC if enabled else ResolutionReason.DISABLED)

    async def get_all_flags(self) -> dict[str, Any]:
        """Return the full local feature flags configuration document."""
        config: dict[str, Any] = await self._get_config()
        return config

    async def _get_config(self) -> Any:
        return await asyncio.to_thread(self._get_config_from_file)

    @staticmethod
    def _get_config_from_file() -> Any:
        return json.loads(DEFAULT_FEATURE_FLAGS_FILE.read_text())
