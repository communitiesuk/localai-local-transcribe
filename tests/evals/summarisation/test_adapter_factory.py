from __future__ import annotations

import asyncio

import pytest

from common.apim_auth import AzureClientSecretCredentialTokenProvider, AzureStaticTokenProvider
from evals.summarisation.src.common.adapter_factory import build_azure_apim_adapter, build_bedrock_apim_adapter


@pytest.mark.parametrize(
    ("url", "api_version", "key", "expected_error"),
    [
        ("", "2024-01-01", "key", "AZURE_APIM_URL is required"),
        ("https://example.com", "", "key", "AZURE_APIM_API_VERSION is required"),
        ("https://example.com", "2024-01-01", "", "AZURE_APIM_SUBSCRIPTION_KEY is required"),
    ],
)
def test_build_azure_apim_adapter_raises_when_missing_env_var(monkeypatch, url, api_version, key, expected_error):
    monkeypatch.setenv("AZURE_APIM_URL", url)
    monkeypatch.setenv("AZURE_APIM_API_VERSION", api_version)
    monkeypatch.setenv("AZURE_APIM_AUTH_METHOD", "static_token")
    monkeypatch.setenv("AZURE_APIM_ACCESS_TOKEN", "token")
    monkeypatch.setenv("AZURE_APIM_SUBSCRIPTION_KEY", key)

    with pytest.raises(ValueError, match=expected_error):
        build_azure_apim_adapter()


def test_build_azure_apim_adapter_raises_when_static_token_missing(monkeypatch):
    monkeypatch.setenv("AZURE_APIM_URL", "https://example.com")
    monkeypatch.setenv("AZURE_APIM_API_VERSION", "2024-01-01")
    monkeypatch.setenv("AZURE_APIM_AUTH_METHOD", "static_token")
    monkeypatch.setenv("AZURE_APIM_ACCESS_TOKEN", "")
    monkeypatch.setenv("AZURE_APIM_SUBSCRIPTION_KEY", "key")

    with pytest.raises(ValueError, match="AZURE_APIM_ACCESS_TOKEN is required"):
        build_azure_apim_adapter()


def test_build_azure_apim_adapter_uses_client_secret_provider(monkeypatch):
    """A task in AWS has no fixed access token, so the judge signs in with the client secret."""
    monkeypatch.setenv("AZURE_APIM_URL", "https://api.example.com/openai/")
    monkeypatch.setenv("AZURE_APIM_API_VERSION", "2024-02-15-preview")
    monkeypatch.setenv("AZURE_APIM_AUTH_METHOD", "client_secret")
    monkeypatch.setenv("AZURE_APIM_TENANT_ID", "tenant")
    monkeypatch.setenv("AZURE_APIM_CLIENT_ID", "client")
    monkeypatch.setenv("AZURE_APIM_CLIENT_SECRET", "secret")
    monkeypatch.setenv("AZURE_APIM_SCOPE", "api://scope/.default")
    monkeypatch.setenv("AZURE_APIM_ACCESS_TOKEN", "")
    monkeypatch.setenv("AZURE_APIM_SUBSCRIPTION_KEY", "key")

    adapter = build_azure_apim_adapter()

    assert isinstance(adapter._token_provider, AzureClientSecretCredentialTokenProvider)  # noqa: SLF001


def test_build_azure_apim_adapter_uses_static_provider(monkeypatch):
    monkeypatch.setenv("AZURE_APIM_URL", "https://api.example.com/openai/")
    monkeypatch.setenv("AZURE_APIM_API_VERSION", "2024-02-15-preview")
    monkeypatch.setenv("AZURE_APIM_AUTH_METHOD", "static_token")
    monkeypatch.setenv("AZURE_APIM_ACCESS_TOKEN", "test-access-token-123")
    monkeypatch.setenv("AZURE_APIM_SUBSCRIPTION_KEY", "key")

    adapter = build_azure_apim_adapter()

    assert isinstance(adapter._token_provider, AzureStaticTokenProvider)  # noqa: SLF001


def test_build_azure_apim_adapter_success(monkeypatch):
    base_url = "https://api.example.com/openai/"
    api_version = "2024-02-15-preview"
    model_name = "gpt-4-turbo"

    monkeypatch.setenv("AZURE_APIM_URL", base_url)
    monkeypatch.setenv("AZURE_APIM_API_VERSION", api_version)
    monkeypatch.setenv("AZURE_APIM_AUTH_METHOD", "static_token")
    monkeypatch.setenv("AZURE_APIM_ACCESS_TOKEN", "test-access-token-123")
    monkeypatch.setenv("AZURE_APIM_SUBSCRIPTION_KEY", "test-subscription-key-456")
    monkeypatch.setenv("BEST_LLM_MODEL_NAME", model_name)
    monkeypatch.delenv("JUDGE_LLM_MODEL_NAME", raising=False)

    adapter = build_azure_apim_adapter()
    client = asyncio.run(adapter._get_apim_client())  # noqa: SLF001

    assert isinstance(adapter, type(adapter))
    assert adapter._model == model_name  # noqa: SLF001
    assert adapter._api_version == api_version  # noqa: SLF001
    assert adapter._url == base_url  # noqa: SLF001
    assert adapter._subscription_key == "test-subscription-key-456"  # noqa: SLF001
    assert client is not None
    assert str(client.base_url).rstrip("/") == f"{base_url.rstrip('/')}/{model_name}"
    assert "Ocp-Apim-Subscription-Key" in client.default_headers


def test_build_azure_apim_adapter_judge_model_overrides_best_model(monkeypatch):
    """JUDGE_LLM_MODEL_NAME, when set, picks the judge model independently of BEST_LLM_MODEL_NAME.

    Needed for experiments that swap BEST_LLM_MODEL_NAME away from gpt5-1 (e.g. an all-luna
    summariser run): without this override, the judge would silently become the same model as the
    summariser it's judging, breaking comparability with every other run on the chart.
    """
    monkeypatch.setenv("AZURE_APIM_URL", "https://api.example.com/openai/")
    monkeypatch.setenv("AZURE_APIM_API_VERSION", "2024-02-15-preview")
    monkeypatch.setenv("AZURE_APIM_AUTH_METHOD", "static_token")
    monkeypatch.setenv("AZURE_APIM_ACCESS_TOKEN", "test-access-token-123")
    monkeypatch.setenv("AZURE_APIM_SUBSCRIPTION_KEY", "test-subscription-key-456")
    monkeypatch.setenv("BEST_LLM_MODEL_NAME", "gpt-6-luna")
    monkeypatch.setenv("JUDGE_LLM_MODEL_NAME", "gpt5-1")

    adapter = build_azure_apim_adapter()

    assert adapter._model == "gpt5-1"  # noqa: SLF001


@pytest.mark.parametrize(
    ("url", "token", "key", "expected_error"),
    [
        ("", "token", "key", "AZURE_APIM_BEDROCK_URL is required"),
        ("https://example.com", "", "key", "AZURE_APIM_ACCESS_TOKEN is required"),
        ("https://example.com", "token", "", "AZURE_APIM_SUBSCRIPTION_KEY is required"),
    ],
)
def test_build_bedrock_apim_adapter_raises_when_missing_env_var(monkeypatch, url, token, key, expected_error):
    monkeypatch.setenv("AZURE_APIM_BEDROCK_URL", url)
    monkeypatch.setenv("AZURE_APIM_ACCESS_TOKEN", token)
    monkeypatch.setenv("AZURE_APIM_SUBSCRIPTION_KEY", key)

    with pytest.raises(ValueError, match=expected_error):
        build_bedrock_apim_adapter()


def test_build_bedrock_apim_adapter_success(monkeypatch):
    base_url = "https://api.aws.aigateway.test.communities.gov.uk/localtranscribe/"
    model_name = "haiku-4-5"

    monkeypatch.setenv("AZURE_APIM_BEDROCK_URL", base_url)
    monkeypatch.setenv("AZURE_APIM_ACCESS_TOKEN", "test-access-token-123")
    monkeypatch.setenv("AZURE_APIM_SUBSCRIPTION_KEY", "test-subscription-key-456")
    monkeypatch.setenv("BEST_LLM_MODEL_NAME", model_name)

    adapter = build_bedrock_apim_adapter()
    client = asyncio.run(adapter._get_apim_client())  # noqa: SLF001

    assert adapter._model == model_name  # noqa: SLF001
    assert adapter._url == base_url  # noqa: SLF001
    assert adapter._subscription_key == "test-subscription-key-456"  # noqa: SLF001
    assert client is not None
    assert str(client.base_url).rstrip("/") == f"{base_url.rstrip('/')}/{model_name}/bedrock"
    assert "Ocp-Apim-Subscription-Key" in client.default_headers
