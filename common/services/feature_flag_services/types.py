"""Provider-agnostic types for feature flag evaluation, loosely inspired by the OpenFeature spec
(https://openfeature.dev/specification/sections/providers).
"""

from __future__ import annotations

from dataclasses import dataclass
from enum import StrEnum


class ResolutionReason(StrEnum):
    """Why a flag resolved to the value it did."""

    STATIC = "STATIC"  # same value regardless of context
    ERROR = "ERROR"  # resolution failed;
    DISABLED = "DISABLED"  # flag exists but is explicitly disabled


class ErrorCode(StrEnum):
    """Why resolution failed, when `reason` is `ERROR`."""

    FLAG_NOT_FOUND = "FLAG_NOT_FOUND"
    GENERAL = "GENERAL"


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
