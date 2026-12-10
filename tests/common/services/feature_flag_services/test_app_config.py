from unittest.mock import AsyncMock

import pytest

from common.services.feature_flag_services.app_config import AppConfigProvider
from common.services.feature_flag_services.types import ProviderNotConfiguredError

RESOLVED_AGENT_CONTENT = {"offline_recordings": {"enabled": True}}


@pytest.fixture
def mock_settings(mocker):
    settings = mocker.MagicMock()
    settings.APP_CONFIG_APPLICATION_ID = "app-1"
    settings.APP_CONFIG_ENVIRONMENT_ID = "env-1"
    settings.APP_CONFIG_CONFIGURATION_PROFILE_ID = "profile-1"
    mocker.patch("common.services.feature_flag_services.app_config.provider.get_settings", return_value=settings)
    return settings


@pytest.mark.asyncio
async def test_resolve_boolean_raises_when_app_config_unconfigured(mock_settings) -> None:
    mock_settings.APP_CONFIG_APPLICATION_ID = None
    provider = AppConfigProvider()

    with pytest.raises(ProviderNotConfiguredError):
        await provider.resolve_boolean("offline_recordings", default_value=False)


@pytest.mark.asyncio
async def test_resolve_boolean_reads_via_agent_when_configured(mocker, mock_settings) -> None:  # noqa: ARG001
    mock_get_via_agent = mocker.patch(
        "common.services.feature_flag_services.app_config.provider.AppConfigProvider._get_config_via_agent",
        new_callable=AsyncMock,
        return_value=RESOLVED_AGENT_CONTENT,
    )
    provider = AppConfigProvider()

    resolution = await provider.resolve_boolean("offline_recordings", default_value=False)

    assert resolution.value is True
    mock_get_via_agent.assert_called_once_with("app-1", "env-1", "profile-1")


@pytest.mark.asyncio
async def test_get_all_flags_reads_via_agent_when_configured(mocker, mock_settings) -> None:  # noqa: ARG001
    mocker.patch(
        "common.services.feature_flag_services.app_config.provider.AppConfigProvider._get_config_via_agent",
        new_callable=AsyncMock,
        return_value=RESOLVED_AGENT_CONTENT,
    )
    provider = AppConfigProvider()

    config = await provider.get_all_flags()

    assert config == RESOLVED_AGENT_CONTENT
