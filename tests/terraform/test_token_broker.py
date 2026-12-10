from __future__ import annotations

import importlib.util
import json
from pathlib import Path
from types import ModuleType
from unittest.mock import MagicMock

import pytest

TOKEN_BROKER_PATH = Path("terraform/modules/evals/lambda/token_broker.py")


def _load_token_broker() -> ModuleType:
    spec = importlib.util.spec_from_file_location("token_broker", TOKEN_BROKER_PATH)
    if spec is None or spec.loader is None:
        msg = "Could not load token broker Lambda"
        raise RuntimeError(msg)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


@pytest.fixture
def token_broker(monkeypatch):
    parameter_arn_prefix = "arn:aws:ssm:eu-west-2:123456789012:parameter"
    parameter_names = {
        "AZURE_APIM_TENANT_ID": "tenant",
        "AZURE_APIM_CLIENT_ID": "client-id",
        "AZURE_APIM_CLIENT_SECRET_PARAMETER": f"{parameter_arn_prefix}/apim/client-secret",
        "AZURE_APIM_SCOPE": "api://gateway/.default",
    }
    for name, value in parameter_names.items():
        monkeypatch.setenv(name, value)

    module = _load_token_broker()
    ssm = MagicMock()
    ssm.get_parameter.return_value = {"Parameter": {"Value": "client-secret"}}
    monkeypatch.setattr(module.boto3, "client", MagicMock(return_value=ssm))
    return module


def _entra_response(token: str, expires_in: int = 3600) -> MagicMock:
    response = MagicMock()
    response.read.return_value = json.dumps({"access_token": token, "expires_in": expires_in}).encode()
    response.__enter__.return_value = response
    response.__exit__.return_value = False
    return response


def test_handler_fetches_and_caches_token(token_broker, monkeypatch):
    monkeypatch.setattr(token_broker.time, "time", MagicMock(return_value=1_000))
    urlopen = MagicMock(return_value=_entra_response("entra-token"))
    monkeypatch.setattr(token_broker.urllib.request, "urlopen", urlopen)

    first = token_broker.handler({}, None)
    second = token_broker.handler({}, None)

    assert first == {"access_token": "entra-token", "expires_at": 4_600}
    assert second == first
    urlopen.assert_called_once()


def test_handler_renews_token_before_expiry(token_broker, monkeypatch):
    now = MagicMock(side_effect=[1_000, 1_000, 4_301, 4_301])
    monkeypatch.setattr(token_broker.time, "time", now)
    urlopen = MagicMock(side_effect=[_entra_response("first-token"), _entra_response("second-token")])
    monkeypatch.setattr(token_broker.urllib.request, "urlopen", urlopen)

    first = token_broker.handler({}, None)
    second = token_broker.handler({}, None)

    assert first["access_token"] == "first-token"  # noqa: S105
    assert second["access_token"] == "second-token"  # noqa: S105
    assert urlopen.call_count == 2


def test_handler_force_refreshes_cached_token(token_broker, monkeypatch):
    monkeypatch.setattr(token_broker.time, "time", MagicMock(return_value=1_000))
    urlopen = MagicMock(side_effect=[_entra_response("first-token"), _entra_response("second-token")])
    monkeypatch.setattr(token_broker.urllib.request, "urlopen", urlopen)

    first = token_broker.handler({}, None)
    second = token_broker.handler({"force_refresh": True}, None)

    assert first["access_token"] == "first-token"  # noqa: S105
    assert second["access_token"] == "second-token"  # noqa: S105
    assert urlopen.call_count == 2


def test_handler_fails_when_client_secret_is_missing(token_broker):
    ssm = token_broker.boto3.client.return_value
    ssm.get_parameter.return_value = {}

    with pytest.raises(RuntimeError, match="client secret parameter did not contain a value"):
        token_broker.handler({}, None)


def test_token_broker_invoke_policy_is_attached_to_silver_task_role():
    token_broker_terraform = Path("terraform/modules/evals/token_broker.tf").read_text()

    assert 'resource "aws_iam_role_policy_attachment" "invoke_token_broker"' in token_broker_terraform
    assert "role       = local.silver_task_role_name" in token_broker_terraform
    assert "policy_arn = aws_iam_policy.invoke_token_broker.arn" in token_broker_terraform
