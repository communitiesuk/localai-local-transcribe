import sys
from unittest.mock import AsyncMock, MagicMock

import httpx
import pytest

from backend.api.feature_flags.main import main
from common.services.feature_flag_services import ProviderNotConfiguredError


def _mock_client(**overrides):
    client = MagicMock()
    client.get_all_flags = AsyncMock(return_value={"flags": {}, "values": {}})
    client.get_boolean = AsyncMock(return_value=True)
    for name, mock in overrides.items():
        setattr(client, name, mock)
    return client


def test_main_prints_full_config_when_no_flag_name_given(mocker, capsys, monkeypatch):
    monkeypatch.setattr(sys, "argv", ["main.py"])
    client = _mock_client()
    mocker.patch("backend.api.feature_flags.main.get_feature_flags_client", return_value=client)

    main()

    client.get_all_flags.assert_awaited_once()
    assert "flags" in capsys.readouterr().out


def test_main_logs_single_flag_value(mocker, caplog, monkeypatch):
    monkeypatch.setattr(sys, "argv", ["main.py", "offline_recordings"])
    client = _mock_client(get_boolean=AsyncMock(return_value=True))
    mocker.patch("backend.api.feature_flags.main.get_feature_flags_client", return_value=client)

    with caplog.at_level("INFO"):
        main()

    client.get_boolean.assert_awaited_once_with("offline_recordings")
    assert "offline_recordings: True" in caplog.text


def test_main_exits_with_error_when_provider_not_configured(mocker, monkeypatch):
    monkeypatch.setattr(sys, "argv", ["main.py"])
    client = _mock_client(get_all_flags=AsyncMock(side_effect=ProviderNotConfiguredError("not configured")))
    mocker.patch("backend.api.feature_flags.main.get_feature_flags_client", return_value=client)

    with pytest.raises(SystemExit) as exc_info:
        main()

    assert exc_info.value.code == 1


def test_main_exits_with_error_when_agent_unreachable(mocker, monkeypatch):
    monkeypatch.setattr(sys, "argv", ["main.py"])
    client = _mock_client(get_all_flags=AsyncMock(side_effect=httpx.ConnectError("connection refused")))
    mocker.patch("backend.api.feature_flags.main.get_feature_flags_client", return_value=client)

    with pytest.raises(SystemExit) as exc_info:
        main()

    assert exc_info.value.code == 1
