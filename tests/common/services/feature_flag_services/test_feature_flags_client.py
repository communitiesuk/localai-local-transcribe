from unittest.mock import AsyncMock

import pytest

from common.services.feature_flag_services.client import FeatureFlagsClient
from common.services.feature_flag_services.types import ErrorCode, FlagResolution, ResolutionReason


@pytest.fixture
def mock_provider(mocker):
    provider = mocker.MagicMock()
    provider.resolve_boolean = AsyncMock()
    provider.get_all_flags = AsyncMock()
    return provider


@pytest.mark.asyncio
async def test_get_boolean_returns_resolved_value(mock_provider) -> None:
    mock_provider.resolve_boolean.return_value = FlagResolution(value=True, reason=ResolutionReason.STATIC)
    client = FeatureFlagsClient(mock_provider)

    result = await client.get_boolean("offline_recordings", default_value=False)

    assert result is True
    mock_provider.resolve_boolean.assert_called_once_with("offline_recordings", False, None)


@pytest.mark.asyncio
async def test_get_boolean_returns_default_on_error_resolution(mock_provider) -> None:
    mock_provider.resolve_boolean.return_value = FlagResolution(
        value=False, reason=ResolutionReason.ERROR, error_code=ErrorCode.FLAG_NOT_FOUND
    )
    client = FeatureFlagsClient(mock_provider)

    result = await client.get_boolean("unknown_flag", default_value=False)

    assert result is False


@pytest.mark.asyncio
async def test_get_boolean_details_returns_full_resolution(mock_provider) -> None:
    expected = FlagResolution(value=True, reason=ResolutionReason.STATIC)
    mock_provider.resolve_boolean.return_value = expected
    client = FeatureFlagsClient(mock_provider)

    result = await client.get_boolean_details("offline_recordings")

    assert result is expected


@pytest.mark.asyncio
async def test_get_all_flags_delegates_to_provider(mock_provider) -> None:
    mock_provider.get_all_flags.return_value = {"values": {}}
    client = FeatureFlagsClient(mock_provider)

    result = await client.get_all_flags()

    assert result == {"values": {}}
    mock_provider.get_all_flags.assert_called_once_with()
