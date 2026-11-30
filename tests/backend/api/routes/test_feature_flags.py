from unittest.mock import AsyncMock, patch

import httpx
import pytest

from backend.api.feature_flags.client import FeatureFlagsNotConfiguredError
from tests.utils import get_test_client

SAMPLE_CONFIG = {
    "flags": {"test-flag": {"name": "test-flag"}},
    "values": {"test-flag": {"enabled": True}},
    "version": "1",
}


@pytest.mark.asyncio
async def test_get_feature_flags_returns_full_config():
    with patch(
        "backend.api.routes.feature_flags.get_feature_flags_config",
        AsyncMock(return_value=SAMPLE_CONFIG),
    ):
        async with get_test_client() as ac:
            response = await ac.get("/feature-flags")

    assert response.status_code == 200
    assert response.json() == SAMPLE_CONFIG


@pytest.mark.asyncio
async def test_get_feature_flags_returns_503_when_not_configured():
    with patch(
        "backend.api.routes.feature_flags.get_feature_flags_config",
        AsyncMock(side_effect=FeatureFlagsNotConfiguredError("not configured")),
    ):
        async with get_test_client() as ac:
            response = await ac.get("/feature-flags")

    assert response.status_code == 503


@pytest.mark.asyncio
async def test_get_feature_flags_returns_503_when_agent_unreachable():
    with patch(
        "backend.api.routes.feature_flags.get_feature_flags_config",
        AsyncMock(side_effect=httpx.ConnectError("connection refused")),
    ):
        async with get_test_client() as ac:
            response = await ac.get("/feature-flags")

    assert response.status_code == 503


@pytest.mark.asyncio
async def test_get_single_feature_flag_returns_enabled_state():
    with patch(
        "backend.api.routes.feature_flags.get_feature_flag_enabled",
        AsyncMock(return_value=True),
    ):
        async with get_test_client() as ac:
            response = await ac.get("/feature-flags/test-flag")

    assert response.status_code == 200
    assert response.json() == {"enabled": True}


@pytest.mark.asyncio
async def test_get_single_feature_flag_returns_503_when_not_configured():
    with patch(
        "backend.api.routes.feature_flags.get_feature_flag_enabled",
        AsyncMock(side_effect=FeatureFlagsNotConfiguredError("not configured")),
    ):
        async with get_test_client() as ac:
            response = await ac.get("/feature-flags/test-flag")

    assert response.status_code == 503


@pytest.mark.asyncio
async def test_get_single_feature_flag_returns_503_when_agent_unreachable():
    with patch(
        "backend.api.routes.feature_flags.get_feature_flag_enabled",
        AsyncMock(side_effect=httpx.ConnectError("connection refused")),
    ):
        async with get_test_client() as ac:
            response = await ac.get("/feature-flags/test-flag")

    assert response.status_code == 503
