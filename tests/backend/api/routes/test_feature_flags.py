# ruff: noqa: ARG001
from unittest.mock import AsyncMock, MagicMock, patch

import httpx
import pytest

from common.services.feature_flag_services import ProviderNotConfiguredError
from tests.utils import get_test_client

SAMPLE_CONFIG = {
    "flags": {"test-flag": {"name": "test-flag"}},
    "values": {"test-flag": {"enabled": True}},
    "version": "1",
}


def _mock_feature_flags_client(**overrides):
    client = MagicMock()
    client.get_all_flags = AsyncMock(return_value=SAMPLE_CONFIG)
    client.get_boolean = AsyncMock(return_value=True)
    for name, mock in overrides.items():
        setattr(client, name, mock)
    return client


@pytest.mark.asyncio
async def test_get_feature_flags_returns_full_config(override_user):
    client = _mock_feature_flags_client()
    with patch("backend.api.routes.feature_flags.get_feature_flags_client", return_value=client):
        async with get_test_client() as ac:
            response = await ac.get("/feature-flags")

    assert response.status_code == 200
    assert response.json() == SAMPLE_CONFIG


@pytest.mark.asyncio
async def test_get_feature_flags_returns_503_when_not_configured(override_user):
    client = _mock_feature_flags_client(
        get_all_flags=AsyncMock(side_effect=ProviderNotConfiguredError("not configured"))
    )
    with patch("backend.api.routes.feature_flags.get_feature_flags_client", return_value=client):
        async with get_test_client() as ac:
            response = await ac.get("/feature-flags")

    assert response.status_code == 503


@pytest.mark.asyncio
async def test_get_feature_flags_returns_503_when_agent_unreachable(override_user):
    client = _mock_feature_flags_client(get_all_flags=AsyncMock(side_effect=httpx.ConnectError("connection refused")))
    with patch("backend.api.routes.feature_flags.get_feature_flags_client", return_value=client):
        async with get_test_client() as ac:
            response = await ac.get("/feature-flags")

    assert response.status_code == 503


@pytest.mark.asyncio
async def test_get_single_feature_flag_returns_enabled_state(override_user):
    client = _mock_feature_flags_client(get_boolean=AsyncMock(return_value=True))
    with patch("backend.api.routes.feature_flags.get_feature_flags_client", return_value=client):
        async with get_test_client() as ac:
            response = await ac.get("/feature-flags/test-flag")

    assert response.status_code == 200
    assert response.json() == {"enabled": True}


@pytest.mark.asyncio
async def test_get_single_feature_flag_returns_503_when_not_configured(override_user):
    client = _mock_feature_flags_client(get_boolean=AsyncMock(side_effect=ProviderNotConfiguredError("not configured")))
    with patch("backend.api.routes.feature_flags.get_feature_flags_client", return_value=client):
        async with get_test_client() as ac:
            response = await ac.get("/feature-flags/test-flag")

    assert response.status_code == 503


@pytest.mark.asyncio
async def test_get_single_feature_flag_returns_503_when_agent_unreachable(override_user):
    client = _mock_feature_flags_client(get_boolean=AsyncMock(side_effect=httpx.ConnectError("connection refused")))
    with patch("backend.api.routes.feature_flags.get_feature_flags_client", return_value=client):
        async with get_test_client() as ac:
            response = await ac.get("/feature-flags/test-flag")

    assert response.status_code == 503


@pytest.mark.asyncio
async def test_get_feature_flags_allows_user_pending_tou_acceptance(override_user, mock_pending_tou_user):
    client = _mock_feature_flags_client()
    with patch("backend.api.routes.feature_flags.get_feature_flags_client", return_value=client):
        async with get_test_client() as ac:
            response = await ac.get("/feature-flags")

    assert response.status_code == 200
    assert response.json() == SAMPLE_CONFIG
