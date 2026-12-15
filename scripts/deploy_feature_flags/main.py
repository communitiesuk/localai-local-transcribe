#!/usr/bin/env python3
"""Deploy a feature_flags_<env>.json file to AWS AppConfig if its contents differ from what's
currently deployed.

All arguments can also be supplied via the equivalent env vars:
APPCONFIG_APPLICATION_ID, APPCONFIG_ENVIRONMENT_ID, APPCONFIG_CONFIGURATION_PROFILE_ID,
APPCONFIG_DEPLOYMENT_STRATEGY_ID, APPCONFIG_KMS_KEY_IDENTIFIER, APPCONFIG_FEATURE_FLAGS_FILE.
"""

from __future__ import annotations

import argparse
import json
import logging
import os
import sys
from pathlib import Path
from typing import Any

import boto3
from botocore.exceptions import ClientError

from .app_config.client import (
    create_new_version,
    get_deployed_content,
    get_deployed_version,
    start_deployment,
    validate_new_version,
)
from .helpers import strip_ignored_keys, validate_local_content, validate_required_args, write_github_output

logger = logging.getLogger(__name__)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument(
        "--application-id",
        default=os.environ.get("APPCONFIG_APPLICATION_ID"),
        required="APPCONFIG_APPLICATION_ID" not in os.environ,
    )
    parser.add_argument(
        "--environment-id",
        default=os.environ.get("APPCONFIG_ENVIRONMENT_ID"),
        required="APPCONFIG_ENVIRONMENT_ID" not in os.environ,
    )
    parser.add_argument(
        "--configuration-profile-id",
        default=os.environ.get("APPCONFIG_CONFIGURATION_PROFILE_ID"),
        required="APPCONFIG_CONFIGURATION_PROFILE_ID" not in os.environ,
    )
    parser.add_argument(
        "--deployment-strategy-id",
        default=os.environ.get("APPCONFIG_DEPLOYMENT_STRATEGY_ID"),
        required="APPCONFIG_DEPLOYMENT_STRATEGY_ID" not in os.environ,
    )
    parser.add_argument(
        "--kms-key-identifier",
        default=os.environ.get("APPCONFIG_KMS_KEY_IDENTIFIER"),
        required="APPCONFIG_KMS_KEY_IDENTIFIER" not in os.environ,
        help="KMS key ID/ARN used to encrypt the hosted configuration version. Required by AWS "
        "AppConfig's StartDeployment API when the configuration profile uses a customer managed key.",
    )
    parser.add_argument(
        "--feature-flags-file",
        default=os.environ.get("APPCONFIG_FEATURE_FLAGS_FILE"),
        required="APPCONFIG_FEATURE_FLAGS_FILE" not in os.environ,
        help="Path to the environment-specific feature flags JSON file, e.g. "
        "terraform/modules/app_config/feature_flags/feature_flags_<dev|staging|prod>.json",
    )
    return parser.parse_args()


def _create_and_deploy_new_version(
    client: Any,
    args: argparse.Namespace,
    local_content_bytes: bytes,
    deployed_version: int | None,
    feature_flags_path: Path,
) -> int:
    """Create, validate and deploy a new hosted configuration version from local content."""
    logger.info("Changes detected. Creating a new hosted configuration version from %s.", feature_flags_path)
    new_version = create_new_version(client, args.application_id, args.configuration_profile_id, local_content_bytes)
    logger.info("Created new hosted configuration version: %s", new_version)

    current_version = get_deployed_version(client, args.application_id, args.environment_id)
    if current_version != deployed_version:
        logger.error(
            "Aborting deployment: deployed configuration version changed from %s to %s "
            "since it was last read. A concurrent change may have occurred - re-run this script "
            "to reconcile against the latest state.",
            deployed_version,
            current_version,
        )
        write_github_output("status", "error")
        return 1

    try:
        validate_new_version(client, args.application_id, args.configuration_profile_id, new_version)
    except ClientError:
        logger.exception("Configuration version %s failed validation.", new_version)
        write_github_output("status", "error")
        return 1

    logger.info("Starting deployment of version %s.", new_version)
    try:
        deployment_number = start_deployment(
            client,
            args.application_id,
            args.environment_id,
            args.configuration_profile_id,
            args.deployment_strategy_id,
            new_version,
            args.kms_key_identifier,
        )
    except ClientError:
        logger.exception("Failed to start feature flag deployment.")
        write_github_output("status", "error")
        return 1

    logger.info(
        "Started feature flag deployment number %s for configuration version %s.", deployment_number, new_version
    )
    write_github_output("status", "updated")
    return 0


def main() -> int:
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    args = parse_args()
    validate_required_args(args)

    feature_flags_path = Path(args.feature_flags_file)
    try:
        local_content_bytes = feature_flags_path.read_bytes()
    except OSError:
        logger.exception("Failed to read feature flags file %s.", feature_flags_path)
        write_github_output("status", "error")
        return 1

    try:
        local_content = json.loads(local_content_bytes)
    except json.JSONDecodeError:
        logger.exception("%s is not valid JSON.", feature_flags_path)
        write_github_output("status", "error")
        return 1

    if not validate_local_content(feature_flags_path, local_content):
        return 1

    client = boto3.client("appconfig")

    try:
        deployed_version = get_deployed_version(client, args.application_id, args.environment_id)

        if deployed_version is None:
            logger.info("No existing deployment found for this environment; treating as a change.")
            deployed_content: dict[str, Any] | None = None
        else:
            logger.info("Currently deployed configuration version: %s", deployed_version)
            deployed_content = get_deployed_content(
                client, args.application_id, args.configuration_profile_id, deployed_version
            )
    except ClientError:
        logger.exception("Failed to read the currently deployed feature flag configuration.")
        write_github_output("status", "error")
        return 1

    if deployed_content is not None and strip_ignored_keys(deployed_content) == strip_ignored_keys(local_content):
        logger.info("No changes detected between deployed configuration and %s. Exiting.", feature_flags_path)
        write_github_output("status", "no_change")
        return 0

    return _create_and_deploy_new_version(client, args, local_content_bytes, deployed_version, feature_flags_path)


if __name__ == "__main__":
    sys.exit(main())
