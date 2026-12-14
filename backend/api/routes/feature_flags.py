import logging
from typing import Any

import httpx
from fastapi import APIRouter, HTTPException, status

from backend.api.dependencies import PendingTouUserDep
from common.services.feature_flag_services import ProviderNotConfiguredError, get_feature_flags_client
from common.settings import get_settings
from common.types import FeatureFlagResponse

logger = logging.getLogger(__name__)
feature_flags_router = APIRouter(tags=["Feature flags"])


@feature_flags_router.get("/feature-flags")
async def get_feature_flags(_user: PendingTouUserDep) -> Any:
    """Return the full AppConfig feature flags configuration document."""
    settings = get_settings()
    client = get_feature_flags_client(settings.FEATURE_FLAG_PROVIDER_NAME)
    try:
        return await client.get_all_flags()
    except ProviderNotConfiguredError as exc:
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
    _user: PendingTouUserDep,
) -> FeatureFlagResponse:
    """Return whether the named feature flag is enabled."""
    settings = get_settings()
    client = get_feature_flags_client(settings.FEATURE_FLAG_PROVIDER_NAME)
    try:
        enabled = await client.get_boolean(flag_name)
    except ProviderNotConfiguredError as exc:
        logger.error("Feature flags not configured: %s", exc)
        raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail=str(exc)) from exc
    except httpx.HTTPError:
        logger.exception("Failed to retrieve feature flag '%s' from the appconfig-agent.", flag_name)
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Unable to retrieve feature flag configuration.",
        ) from None

    return FeatureFlagResponse(enabled=enabled)
