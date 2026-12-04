"""Facade over a `FeatureFlagProvider`, exposing a simple API to application code."""

from __future__ import annotations

from typing import Any

from common.services.feature_flag_services.base import FeatureFlagProvider
from common.services.feature_flag_services.types import EvaluationContext, FlagResolution


class FeatureFlagsClient:
    def __init__(self, provider: FeatureFlagProvider) -> None:
        self._provider = provider

    async def get_boolean(
        self, flag_key: str, default_value: bool = False, context: EvaluationContext | None = None
    ) -> bool:
        """Return `flag_key`'s resolved boolean value, or `default_value` if resolution fails."""
        resolution = await self._provider.resolve_boolean(flag_key, default_value, context)
        return resolution.value

    async def get_boolean_details(
        self, flag_key: str, default_value: bool = False, context: EvaluationContext | None = None
    ) -> FlagResolution[bool]:
        """Return the full resolution details (value, reason, error) for `flag_key`."""
        return await self._provider.resolve_boolean(flag_key, default_value, context)

    async def get_all_flags(self) -> dict[str, Any]:
        """Return the full, provider-specific feature flags configuration document."""
        return await self._provider.get_all_flags()
