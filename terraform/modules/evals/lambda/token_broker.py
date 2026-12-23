"""Exchange protected Entra client credentials for a short-lived AI Gateway token."""

from __future__ import annotations

import json
import os
import time
import urllib.error
import urllib.request
from typing import Final
from urllib.parse import urlencode

import boto3

TOKEN_REFRESH_BUFFER_SECONDS: Final = 300


class TokenCache:
    __slots__ = ("expires_at", "token")

    def __init__(self) -> None:
        self.token: str | None = None
        self.expires_at = 0

    def is_valid(self, now: int) -> bool:
        return bool(self.token and now < self.expires_at - TOKEN_REFRESH_BUFFER_SECONDS)

    def update(self, token: str, expires_at: int) -> None:
        self.token = token
        self.expires_at = expires_at


_token_cache = TokenCache()


def _required_environment(name: str) -> str:
    value = os.environ.get(name)
    if not value:
        msg = f"{name} is required"
        raise RuntimeError(msg)
    return value


def _parameter_name(reference: str) -> str:
    if reference.startswith("arn:") and ":parameter" in reference:
        return reference.split(":parameter", maxsplit=1)[1]
    return reference


def _load_credentials() -> dict[str, str]:
    parameter_references = {
        "tenant_id": _required_environment("AZURE_APIM_TENANT_ID_PARAMETER"),
        "client_id": _required_environment("AZURE_APIM_CLIENT_ID_PARAMETER"),
        "client_secret": _required_environment("AZURE_APIM_CLIENT_SECRET_PARAMETER"),
        "scope": _required_environment("AZURE_APIM_SCOPE_PARAMETER"),
    }
    response = boto3.client("ssm").get_parameters(
        Names=list(parameter_references.values()),
        WithDecryption=True,
    )
    parameter_names = {
        credential_name: _parameter_name(reference) for credential_name, reference in parameter_references.items()
    }
    parameters = response.get("Parameters")
    values_by_name: dict[str, str] = {}
    if isinstance(parameters, list):
        for parameter in parameters:
            if not isinstance(parameter, dict):
                continue
            name = parameter.get("Name")
            value = parameter.get("Value")
            if isinstance(name, str) and isinstance(value, str):
                values_by_name[name] = value

    if any(parameter_name not in values_by_name for parameter_name in parameter_names.values()):
        msg = "One or more APIM credential parameters did not contain values"
        raise RuntimeError(msg)
    return {
        credential_name: values_by_name[parameter_name] for credential_name, parameter_name in parameter_names.items()
    }


def _request_token(credentials: dict[str, str]) -> tuple[str, int]:
    token_url = f"https://login.microsoftonline.com/{credentials['tenant_id']}/oauth2/v2.0/token"
    request = urllib.request.Request(
        token_url,
        data=urlencode(
            {
                "client_id": credentials["client_id"],
                "client_secret": credentials["client_secret"],
                "grant_type": "client_credentials",
                "scope": credentials["scope"],
            }
        ).encode(),
        headers={"Content-Type": "application/x-www-form-urlencoded"},
        method="POST",
    )
    try:
        with urllib.request.urlopen(request, timeout=10) as response:  # noqa: S310
            result = json.loads(response.read())
    except urllib.error.HTTPError as error:
        response_body = error.read().decode("utf-8", errors="replace")
        msg = f"Microsoft Entra token request failed with HTTP {error.code}: {response_body}"
        raise RuntimeError(msg) from error
    except urllib.error.URLError as error:
        msg = f"Microsoft Entra token request failed: {error.reason}"
        raise RuntimeError(msg) from error

    access_token = result.get("access_token")
    expires_in = result.get("expires_in")
    if not isinstance(access_token, str) or not access_token:
        msg = "Microsoft Entra response did not contain an access_token"
        raise RuntimeError(msg)
    if not isinstance(expires_in, int) or expires_in <= 0:
        msg = "Microsoft Entra response did not contain a valid expires_in"
        raise RuntimeError(msg)
    return access_token, int(time.time()) + expires_in


def handler(event: dict[str, object], _context: object) -> dict[str, str | int]:
    """Return a cached token, renewing it before it expires."""
    now = int(time.time())
    force_refresh = event.get("force_refresh") is True
    if force_refresh or not _token_cache.is_valid(now):
        _token_cache.update(*_request_token(_load_credentials()))
    if _token_cache.token is None:
        msg = "Token cache was not populated"
        raise RuntimeError(msg)
    return {"access_token": _token_cache.token, "expires_at": _token_cache.expires_at}
