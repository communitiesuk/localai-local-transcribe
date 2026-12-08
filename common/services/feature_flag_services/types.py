"""Provider-agnostic types for feature flag evaluation, loosely inspired by the OpenFeature spec
(https://openfeature.dev/specification/sections/providers).
"""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import StrEnum
from typing import Any


class ResolutionReason(StrEnum):
    """Why a flag resolved to the value it did."""

    STATIC = "STATIC"  # same value regardless of evaluation context
    ERROR = "ERROR"  # resolution failed; value is the caller-supplied default
    DISABLED = "DISABLED"  # flag exists but is explicitly disabled


class ErrorCode(StrEnum):
    """Why resolution failed, when `reason` is `ERROR`."""

    FLAG_NOT_FOUND = "FLAG_NOT_FOUND"
    GENERAL = "GENERAL"


@dataclass(frozen=True)
class EvaluationContext:
    """Optional contextual data a provider may use to evaluate a flag differently per caller.
    https://openfeature.dev/docs/reference/concepts/evaluation-context/

    Unused by `AppConfigProvider` (AppConfig flags aren't targeted per-request), included 
    for future-proofing.
    """

    targeting_key: str | None = None
    attributes: dict[str, Any] = field(default_factory=dict)


@dataclass(frozen=True)
class FlagResolution[T]:
    """The outcome of resolving a single flag, loosely modelled on OpenFeature's `ResolutionDetails`."""

    value: T
    reason: ResolutionReason = ResolutionReason.STATIC
    error_code: ErrorCode | None = None
    error_message: str | None = None


class FeatureFlagProviderError(Exception):
    """Base exception for feature flag provider failures."""


class ProviderNotConfiguredError(FeatureFlagProviderError):
    """Raised when a provider's required settings/credentials are missing for this environment."""
