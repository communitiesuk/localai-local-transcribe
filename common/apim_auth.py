from __future__ import annotations

import asyncio
import json
import logging
import os
import time
from abc import ABC, abstractmethod
from functools import cache
from typing import NotRequired, Protocol, TypedDict, cast

import boto3
from azure.identity.aio import ClientSecretCredential

from common.settings import get_settings

TOKEN_REFRESH_BUFFER_SECONDS = 300

logger = logging.getLogger(__name__)


class LambdaPayload(Protocol):
    def read(self) -> bytes: ...


class LambdaInvokeResponse(TypedDict):
    Payload: LambdaPayload
    FunctionError: NotRequired[str]


class LambdaClient(Protocol):
    def invoke(self, **kwargs: object) -> LambdaInvokeResponse: ...


class AzureTokenProvider(Protocol):
    async def get_token(self) -> str: ...
    async def invalidate_token(self) -> None: ...


class AzureStaticTokenProvider:
    """Basic token provider which always returns the token it was initialised with."""

    def __init__(self, token: str) -> None:
        self._token = token

    async def get_token(self) -> str:
        return self._token

    async def invalidate_token(self) -> None:
        pass


class AzureRefreshingTokenProvider(ABC):
    """Serialises token refreshes and caches the result."""

    def __init__(self) -> None:
        self._refresh_lock = asyncio.Lock()
        self._token: str | None = None
        self._token_valid = False

    def _token_is_valid(self) -> bool:
        return bool(self._token_valid and self._token)

    @abstractmethod
    async def _request_token(self) -> str:
        """Fetch and return a new token."""

    async def _refresh_token(self) -> str:
        async with self._refresh_lock:
            if self._token_is_valid() and self._token is not None:
                return self._token
            self._token = await self._request_token()
            self._token_valid = True
            return self._token

    async def get_token(self) -> str:
        if self._token_is_valid() and self._token is not None:
            return self._token
        return await self._refresh_token()

    async def invalidate_token(self) -> None:
        self._token_valid = False


class AzureClientSecretCredentialTokenProvider(AzureRefreshingTokenProvider):
    """Handles getting Azure Tokens via ClientSecretCredential."""

    def __init__(self, tenant_id: str, client_id: str, client_secret: str, scope: str) -> None:
        super().__init__()
        self._azure_credential = ClientSecretCredential(tenant_id, client_id, client_secret)
        self.scope = scope

    async def _request_token(self) -> str:
        result = await self._azure_credential.get_token(self.scope)
        return result.token


class AWSLambdaTokenProvider(AzureRefreshingTokenProvider):
    """Gets short-lived APIM access tokens from an AWS Lambda broker."""

    def __init__(self, function_name: str, lambda_client: LambdaClient | None = None) -> None:
        super().__init__()
        self._function_name = function_name
        self._lambda_client = lambda_client or cast("LambdaClient", boto3.client("lambda"))
        self._expires_at = 0
        self._force_refresh = False

    def _token_is_valid(self) -> bool:
        return bool(
            self._token_valid and self._token and self._expires_at - TOKEN_REFRESH_BUFFER_SECONDS > int(time.time())
        )

    def _invoke(self, force_refresh: bool) -> tuple[str, int]:
        response = self._lambda_client.invoke(
            FunctionName=self._function_name,
            InvocationType="RequestResponse",
            Payload=json.dumps({"force_refresh": force_refresh}).encode(),
        )
        payload = response["Payload"].read()
        if response.get("FunctionError"):
            msg = f"APIM token broker Lambda failed: {payload.decode('utf-8', errors='replace')}"
            raise RuntimeError(msg)

        decoded: object = json.loads(payload)
        if not isinstance(decoded, dict):
            msg = "APIM token broker Lambda returned a non-object response"
            raise RuntimeError(msg)
        result = cast("dict[str, object]", decoded)
        token = result.get("access_token")
        expires_at = result.get("expires_at")
        if not isinstance(token, str) or not token:
            msg = "APIM token broker Lambda returned no access_token"
            raise RuntimeError(msg)
        if not isinstance(expires_at, int):
            msg = "APIM token broker Lambda returned no integer expires_at"
            raise RuntimeError(msg)
        return token, expires_at

    async def _request_token(self) -> str:
        token, self._expires_at = await asyncio.to_thread(self._invoke, self._force_refresh)
        self._force_refresh = False
        return token

    async def invalidate_token(self) -> None:
        await super().invalidate_token()
        self._expires_at = 0
        self._force_refresh = True


@cache
def get_azure_client_secret_token_provider(
    tenant_id: str, client_id: str, client_secret: str, scope: str
) -> AzureTokenProvider:
    """Returns a cached AzureClientSecretTokenProvider for the given credentials."""
    return AzureClientSecretCredentialTokenProvider(tenant_id, client_id, client_secret, scope)


@cache
def get_aws_lambda_token_provider(function_name: str) -> AzureTokenProvider:
    """Return a cached Lambda token provider for the configured broker."""
    return AWSLambdaTokenProvider(function_name)


def build_apim_token_provider() -> AzureTokenProvider:
    """Factory that builds the appropriate APIM token provider based on settings."""
    settings = get_settings()
    if settings.AZURE_APIM_AUTH_METHOD == "client_secret":
        if not settings.AZURE_APIM_TENANT_ID:
            msg = "AZURE_APIM_TENANT_ID is required for azure_apim client_secret auth"
            raise ValueError(msg)
        if not settings.AZURE_APIM_CLIENT_ID:
            msg = "AZURE_APIM_CLIENT_ID is required for azure_apim client_secret auth"
            raise ValueError(msg)
        if not settings.AZURE_APIM_CLIENT_SECRET:
            msg = "AZURE_APIM_CLIENT_SECRET is required for azure_apim client_secret auth"
            raise ValueError(msg)
        if not settings.AZURE_APIM_SCOPE:
            msg = "AZURE_APIM_SCOPE is required for azure_apim client_secret auth"
            raise ValueError(msg)
        return get_azure_client_secret_token_provider(
            settings.AZURE_APIM_TENANT_ID,
            settings.AZURE_APIM_CLIENT_ID,
            settings.AZURE_APIM_CLIENT_SECRET,
            settings.AZURE_APIM_SCOPE,
        )
    if settings.AZURE_APIM_AUTH_METHOD == "client_secret_lambda":
        function_name = f"{settings.ENVIRONMENT}-evals-apim-token-broker"
        return get_aws_lambda_token_provider(function_name)
    if settings.AZURE_APIM_AUTH_METHOD == "static_token":
        if not settings.AZURE_APIM_ACCESS_TOKEN:
            msg = "AZURE_APIM_ACCESS_TOKEN is required for azure_apim static_token auth"
            raise ValueError(msg)
        return AzureStaticTokenProvider(settings.AZURE_APIM_ACCESS_TOKEN)
    msg = "AZURE_APIM_AUTH_METHOD is required, use 'static_token', 'client_secret' or 'client_secret_lambda'"
    raise ValueError(msg)


async def verify_apim_bearer_token(function_name: str) -> None:
    """Fetch an APIM bearer token and log successful authentication."""
    provider = get_aws_lambda_token_provider(function_name)
    await provider.get_token()
    logger.info("APIM AUTH SUCCESS: bearer token established")


if __name__ == "__main__":
    # TODO(AIILG-1393): Remove this probe once the silver pipeline makes end-to-end APIM requests.
    # https://mhclgdigital.atlassian.net/browse/AIILG-1393
    asyncio.run(verify_apim_bearer_token(os.environ["APIM_TOKEN_BROKER_FUNCTION_NAME"]))
