from unittest.mock import MagicMock

from scripts.deploy_feature_flags.app_config.client import start_deployment, validate_new_version


def test_validate_new_version_calls_validate_configuration_with_expected_arguments() -> None:
    client = MagicMock()

    validate_new_version(client, "app-1", "profile-1", 3)

    client.validate_configuration.assert_called_once_with(
        ApplicationId="app-1",
        ConfigurationProfileId="profile-1",
        ConfigurationVersion="3",
    )


def test_start_deployment_calls_start_deployment_with_kms_key_identifier() -> None:
    client = MagicMock()
    client.start_deployment.return_value = {"DeploymentNumber": 7}

    result = start_deployment(client, "app-1", "env-1", "profile-1", "strategy-1", 3, "kms-1")

    client.start_deployment.assert_called_once_with(
        ApplicationId="app-1",
        EnvironmentId="env-1",
        ConfigurationProfileId="profile-1",
        DeploymentStrategyId="strategy-1",
        ConfigurationVersion="3",
        KmsKeyIdentifier="kms-1",
    )
    assert result == "7"
