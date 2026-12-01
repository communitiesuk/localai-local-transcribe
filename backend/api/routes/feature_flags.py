import logging
from typing import Any

import httpx
from fastapi import APIRouter, HTTPException, status

from backend.api.dependencies import PendingTouUserDep
from backend.api.feature_flags.client import (
    FeatureFlagsNotConfiguredError,
    get_feature_flag_enabled,
    get_feature_flags_config,
)
from common.types import FeatureFlagResponse

logger = logging.getLogger(__name__)
feature_flags_router = APIRouter(tags=["Feature flags"])


@feature_flags_router.get("/feature-flags")
async def get_feature_flags(user: PendingTouUserDep) -> Any:  # noqa: ARG001
    """Return the full AppConfig feature flags configuration document."""
    try:
        return await get_feature_flags_config()
    except FeatureFlagsNotConfiguredError as exc:
        logger.error("Feature flags not configured: %s", exc)
        raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail=str(exc)) from exc
    except httpx.HTTPError:
        logger.exception("Failed to retrieve feature flags from the appconfig-agent.")
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Unable to retrieve feature flag configuration.",
        ) from None


@feature_flags_router.get("/feature-flags/{flag_name}")
async def get_feature_flag(
    flag_name: str,
    user: PendingTouUserDep,  # noqa: ARG001
) -> FeatureFlagResponse:
    """Return whether the named feature flag is enabled."""
    try:
        enabled = await get_feature_flag_enabled(flag_name)
    except FeatureFlagsNotConfiguredError as exc:
        logger.error("Feature flags not configured: %s", exc)
        raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail=str(exc)) from exc
    except httpx.HTTPError:
        logger.exception("Failed to retrieve feature flag '%s' from the appconfig-agent.", flag_name)
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Unable to retrieve feature flag configuration.",
        ) from None

    return FeatureFlagResponse(enabled=enabled)
