import asyncio
import io
import json
import time
from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from common.apim_auth import (
    AWSLambdaTokenProvider,
    AzureClientSecretCredentialTokenProvider,
    verify_apim_bearer_token,
)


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
async def test_get_token_returns_cached_token_without_re_fetching(provider):
    first_token = await provider.get_token()
    second_token = await provider.get_token()

    assert first_token == second_token == "fake-token"  # noqa: S105
    provider._azure_credential.get_token.assert_called_once_with("https://example.com/.default")  # noqa: SLF001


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


@pytest.mark.asyncio
async def test_verify_apim_bearer_token_logs_success_without_token(caplog):
    provider = AsyncMock()
    provider.get_token.return_value = "secret-token"

    with (
        patch("common.apim_auth.get_aws_lambda_token_provider", return_value=provider) as get_provider,
        caplog.at_level("INFO"),
    ):
        await verify_apim_bearer_token("token-broker")

    get_provider.assert_called_once_with("token-broker")
    provider.get_token.assert_awaited_once()
    assert "APIM AUTH SUCCESS: bearer token established" in caplog.text
    assert "secret-token" not in caplog.text
