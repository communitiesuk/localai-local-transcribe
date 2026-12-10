import pytest

from common.services.feature_flag_services.local import LocalProvider
from common.services.feature_flag_services.types import ErrorCode, ResolutionReason

FEATURE_FLAGS_CONTENT = {
    "flags": {"offline_recordings": {"name": "offline_recordings"}},
    "values": {"offline_recordings": {"enabled": True}},
    "version": "1",
}


@pytest.fixture
def mock_local_file(mocker):
    return mocker.patch(
        "common.services.feature_flag_services.local.provider.LocalProvider._get_config_from_file",
        return_value=FEATURE_FLAGS_CONTENT,
    )


@pytest.mark.asyncio
async def test_resolve_boolean_returns_enabled_value_from_local_file(
    mock_local_file,  # noqa: ARG001
) -> None:
    provider = LocalProvider()

    resolution = await provider.resolve_boolean("offline_recordings", default_value=False)

    assert resolution.value is True
    assert resolution.reason == ResolutionReason.STATIC
    assert resolution.error_code is None


@pytest.mark.asyncio
async def test_resolve_boolean_returns_default_and_error_when_flag_not_found(
    mock_local_file,  # noqa: ARG001
) -> None:
    provider = LocalProvider()

    resolution = await provider.resolve_boolean("nonexistent_flag", default_value=True)

    assert resolution.value is True
    assert resolution.reason == ResolutionReason.ERROR
    assert resolution.error_code == ErrorCode.FLAG_NOT_FOUND


@pytest.mark.asyncio
async def test_get_all_flags_returns_full_config_from_local_file(
    mock_local_file,  # noqa: ARG001
) -> None:
    provider = LocalProvider()

    config = await provider.get_all_flags()

    assert config == FEATURE_FLAGS_CONTENT
