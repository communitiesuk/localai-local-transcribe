from unittest.mock import AsyncMock

import pytest

from common.services.feature_flag_services.app_config import AppConfigProvider
from common.services.feature_flag_services.types import ErrorCode, ProviderNotConfiguredError, ResolutionReason

FEATURE_FLAGS_CONTENT = {
    "flags": {"offline_recordings": {"name": "offline_recordings"}},
    "values": {"offline_recordings": {"enabled": True}},
    "version": "1",
}


@pytest.fixture
def mock_settings(mocker):
    settings = mocker.MagicMock()
    settings.ENVIRONMENT = "local"
    settings.APP_CONFIG_APPLICATION_ID = None
    settings.APP_CONFIG_ENVIRONMENT_ID = None
    settings.APP_CONFIG_CONFIGURATION_PROFILE_ID = None
    mocker.patch("common.services.feature_flag_services.app_config.provider.get_settings", return_value=settings)
    return settings


@pytest.fixture
def mock_local_file(mocker):
    return mocker.patch(
        "common.services.feature_flag_services.app_config.provider.AppConfigProvider._get_config_from_file",
        return_value=FEATURE_FLAGS_CONTENT,
    )


@pytest.mark.asyncio
async def test_resolve_boolean_returns_enabled_value_from_local_file(
    mock_settings,  # noqa: ARG001
    mock_local_file,  # noqa: ARG001
) -> None:
    provider = AppConfigProvider()

    resolution = await provider.resolve_boolean("offline_recordings", default_value=False)

    assert resolution.value is True
    assert resolution.reason == ResolutionReason.STATIC
    assert resolution.error_code is None


@pytest.mark.asyncio
async def test_resolve_boolean_returns_default_and_error_when_flag_not_found(
    mock_settings,  # noqa: ARG001
    mock_local_file,  # noqa: ARG001
) -> None:
    provider = AppConfigProvider()

    resolution = await provider.resolve_boolean("nonexistent_flag", default_value=True)

    assert resolution.value is True
    assert resolution.reason == ResolutionReason.ERROR
    assert resolution.error_code == ErrorCode.FLAG_NOT_FOUND


@pytest.mark.asyncio
async def test_get_all_flags_returns_full_config_from_local_file(
    mock_settings,  # noqa: ARG001
    mock_local_file,  # noqa: ARG001
) -> None:
    provider = AppConfigProvider()

    config = await provider.get_all_flags()

    assert config == FEATURE_FLAGS_CONTENT


@pytest.mark.asyncio
async def test_resolve_boolean_raises_when_non_local_and_app_config_unconfigured(mock_settings) -> None:
    mock_settings.ENVIRONMENT = "production"
    provider = AppConfigProvider()

    with pytest.raises(ProviderNotConfiguredError):
        await provider.resolve_boolean("offline_recordings", default_value=False)


@pytest.mark.asyncio
async def test_resolve_boolean_reads_via_agent_when_non_local_and_configured(mocker, mock_settings) -> None:
    mock_settings.ENVIRONMENT = "production"
    mock_settings.APP_CONFIG_APPLICATION_ID = "app-1"
    mock_settings.APP_CONFIG_ENVIRONMENT_ID = "env-1"
    mock_settings.APP_CONFIG_CONFIGURATION_PROFILE_ID = "profile-1"
    mock_get_via_agent = mocker.patch(
        "common.services.feature_flag_services.app_config.provider.AppConfigProvider._get_config_via_agent",
        new_callable=AsyncMock,
        return_value=FEATURE_FLAGS_CONTENT,
    )
    provider = AppConfigProvider()

    resolution = await provider.resolve_boolean("offline_recordings", default_value=False)

    assert resolution.value is True
    mock_get_via_agent.assert_called_once_with("app-1", "env-1", "profile-1")
