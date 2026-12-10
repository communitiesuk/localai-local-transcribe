import asyncio
import io
import json
import time
from unittest.mock import AsyncMock, MagicMock

import pytest

from common import apim_auth
from common.apim_auth import AWSLambdaTokenProvider, AzureClientSecretCredentialTokenProvider


@pytest.fixture
def provider():
    token_provider = AzureClientSecretCredentialTokenProvider(
        tenant_id="tenant", client_id="client", client_secret="secret", scope="https://example.com/.default"
    )

    # Mock the Azure Credential provider used within AzureClientSecretCredentialTokenProvider
    token_provider._azure_credential = AsyncMock()  # noqa: SLF001
    token_provider._azure_credential.get_token = AsyncMock(return_value=MagicMock(token="fake-token"))  # noqa: SLF001
    return token_provider


@pytest.mark.asyncio
async def test_get_token_fetches_token_on_first_call(provider):
    token = await provider.get_token()

    assert token == "fake-token"  # noqa: S105
    provider._azure_credential.get_token.assert_called_once_with("https://example.com/.default")  # noqa: SLF001


@pytest.mark.asyncio
async def test_get_token_returns_cached_token_without_re_fetching(provider):
    await provider.get_token()
    await provider.get_token()

    provider._azure_credential.get_token.assert_called_once()  # noqa: SLF001


@pytest.mark.asyncio
async def test_invalidate_token_causes_refetch(provider):
    provider._azure_credential.get_token = AsyncMock(  # noqa: SLF001
        side_effect=[MagicMock(token="token-1"), MagicMock(token="token-2")]
    )

    await provider.get_token()
    await provider.invalidate_token()
    token = await provider.get_token()

    assert token == "token-2"  # noqa: S105
    assert provider._azure_credential.get_token.call_count == 2  # noqa: SLF001


@pytest.mark.asyncio
async def test_concurrent_get_token_calls_only_fetch_once(provider):
    tokens = await asyncio.gather(provider.get_token(), provider.get_token())

    assert all(t == "fake-token" for t in tokens)
    provider._azure_credential.get_token.assert_called_once()  # noqa: SLF001


@pytest.mark.asyncio
async def test_lambda_provider_fetches_and_caches_token():
    lambda_client = MagicMock()
    lambda_client.invoke.return_value = {
        "Payload": io.BytesIO(
            json.dumps({"access_token": "broker-token", "expires_at": int(time.time()) + 3600}).encode()
        )
    }
    provider = AWSLambdaTokenProvider("token-broker", lambda_client)

    first_token = await provider.get_token()
    second_token = await provider.get_token()

    assert first_token == "broker-token"  # noqa: S105
    assert second_token == "broker-token"  # noqa: S105
    lambda_client.invoke.assert_called_once()


@pytest.mark.asyncio
async def test_lambda_provider_refetches_after_invalidation():
    lambda_client = MagicMock()
    lambda_client.invoke.side_effect = [
        {
            "Payload": io.BytesIO(
                json.dumps({"access_token": "stale-token", "expires_at": int(time.time()) + 3600}).encode()
            )
        },
        {
            "Payload": io.BytesIO(
                json.dumps({"access_token": "fresh-token", "expires_at": int(time.time()) + 3600}).encode()
            )
        },
    ]
    provider = AWSLambdaTokenProvider("token-broker", lambda_client)

    await provider.get_token()
    await provider.invalidate_token()

    assert await provider.get_token() == "fresh-token"
    assert lambda_client.invoke.call_count == 2
    second_payload = lambda_client.invoke.call_args_list[1].kwargs["Payload"]
    assert json.loads(second_payload) == {"force_refresh": True}


def test_build_provider_computes_lambda_function_name(monkeypatch):
    settings = MagicMock(
        AZURE_APIM_AUTH_METHOD="client_secret_lambda",
        ENVIRONMENT="development",
    )
    provider = MagicMock()
    monkeypatch.setattr(apim_auth, "get_settings", MagicMock(return_value=settings))
    get_provider = MagicMock(return_value=provider)
    monkeypatch.setattr(apim_auth, "get_aws_lambda_token_provider", get_provider)

    assert apim_auth.build_apim_token_provider() is provider
    get_provider.assert_called_once_with("development-evals-apim-token-broker")
