"""Provider-agnostic interface for resolving feature flags, loosely inspired by the OpenFeature
provider spec (https://openfeature.dev/specification/sections/providers) but simplified: boolean
resolution only.
"""

from __future__ import annotations

from typing import Any, Protocol

from common.services.feature_flag_services.types import EvaluationContext, FlagResolution


class FeatureFlagProvider(Protocol):
    name: str

    async def resolve_boolean(
        self, flag_key: str, default_value: bool, context: EvaluationContext | None = None
    ) -> FlagResolution[bool]: ...

    async def get_all_flags(self) -> dict[str, Any]: ...
