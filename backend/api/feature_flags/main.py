"""CLI entrypoint for manually reading AppConfig feature flag data.

Useful for local testing of the feature flags client without needing to hit the HTTP route.

Usage:
    poetry run python -m backend.api.feature_flags.main                             # full config JSON
    poetry run python -m backend.api.feature_flags.main offline_recordings_enabled  # single flag's enabled value
"""

from __future__ import annotations

import argparse
import asyncio
import json
import logging

import httpx

from common.services.feature_flag_services import ProviderNotConfiguredError, get_feature_flags_client
from common.settings import get_settings

logger = logging.getLogger(__name__)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Read AppConfig feature flag data.")
    parser.add_argument(
        "flag_name",
        nargs="?",
        default=None,
        help="Name of a single feature flag to read, e.g. offline_recordings_enabled. "
        "If omitted, prints the full configuration JSON.",
    )
    return parser.parse_args()


def main() -> None:
    logging.basicConfig(level=logging.INFO)
    args = parse_args()
    settings = get_settings()
    client = get_feature_flags_client(settings.FEATURE_FLAG_PROVIDER_NAME)
    try:
        if args.flag_name is None:
            config = asyncio.run(client.get_all_flags())
            print(json.dumps(config, indent=2))  # noqa: T201
        else:
            enabled = asyncio.run(client.get_boolean(args.flag_name))
            logger.info("%s: %s", args.flag_name, enabled)
    except ProviderNotConfiguredError as e:
        logger.error("Could not read feature flags: %s", e)
        raise SystemExit(1) from e
    except httpx.HTTPError as e:
        logger.error("Failed to retrieve feature flags from the appconfig-agent: %s", e)
        raise SystemExit(1) from e


if __name__ == "__main__":
    main()
