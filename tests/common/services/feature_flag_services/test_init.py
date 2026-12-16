from common.services.feature_flag_services import get_feature_flags_client
from common.services.feature_flag_services.app_config import AppConfigProvider
from common.services.feature_flag_services.local import LocalProvider


def _mock_settings(mocker, environment: str):
    settings = mocker.MagicMock()
    settings.ENVIRONMENT = environment
    mocker.patch("common.services.feature_flag_services.get_settings", return_value=settings)


def test_get_feature_flags_client_uses_local_provider_in_local_environment(mocker) -> None:
    _mock_settings(mocker, "local")

    client = get_feature_flags_client("app_config")

    assert isinstance(client._provider, LocalProvider)  # noqa: SLF001


def test_get_feature_flags_client_uses_requested_provider_outside_local_environment(mocker) -> None:
    _mock_settings(mocker, "production")

    client = get_feature_flags_client("app_config")

    assert isinstance(client._provider, AppConfigProvider)  # noqa: SLF001
