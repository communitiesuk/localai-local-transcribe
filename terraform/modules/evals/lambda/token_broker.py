"""Exchange protected Entra client credentials for a short-lived AI Gateway token."""

from __future__ import annotations

import json
import os
import time
import urllib.error
import urllib.request
from urllib.parse import urlencode

import boto3

TOKEN_REFRESH_BUFFER_SECONDS = 300

_token: str | None = None
_expires_at = 0


def _required_environment(name: str) -> str:
    value = os.environ.get(name)
    if not value:
        msg = f"{name} is required"
        raise RuntimeError(msg)
    return value


def _load_credentials() -> dict[str, str]:
    credentials = {
        "tenant_id": _required_environment("AZURE_APIM_TENANT_ID"),
        "client_id": _required_environment("AZURE_APIM_CLIENT_ID"),
        "scope": _required_environment("AZURE_APIM_SCOPE"),
    }
    secret_parameter = _required_environment("AZURE_APIM_CLIENT_SECRET_PARAMETER")
    response = boto3.client("ssm").get_parameter(
        Name=secret_parameter,
        WithDecryption=True,
    )
    parameter = response.get("Parameter")
    if not isinstance(parameter, dict) or not isinstance(parameter.get("Value"), str):
        msg = "The APIM client secret parameter did not contain a value"
        raise RuntimeError(msg)
    credentials["client_secret"] = parameter["Value"]
    return credentials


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
    global _expires_at, _token
    now = int(time.time())
    force_refresh = event.get("force_refresh") is True
    if force_refresh or not _token or now >= _expires_at - TOKEN_REFRESH_BUFFER_SECONDS:
        _token, _expires_at = _request_token(_load_credentials())
    return {"access_token": _token, "expires_at": _expires_at}
