"""Promote a clean quarantine object and start its silver transcript task.

GuardDuty invokes this function once for each scanned object, through an EventBridge
rule. The function does not download the audio. S3 copies it from quarantine to assets.

Each recording gets a folder of its own in assets, so that everything stored for one
recording can be found, or deleted, by its folder name. The recording is uploaded to
quarantine as council-yyyy-MM-dd/audio.<extension> and is copied to assets as
council-yyyy-MM-dd-<short id>/audio.<extension>. Files written for the recording later,
such as its transcripts, are stored in the same folder.
"""

import hashlib
import json
import os
import re

import boto3

s3 = boto3.client("s3")
sns = boto3.client("sns")
ecs = boto3.client("ecs")

QUARANTINE_BUCKET = os.environ["QUARANTINE_BUCKET"]
ASSETS_BUCKET = os.environ["ASSETS_BUCKET"]
KMS_KEY_ARN = os.environ["KMS_KEY_ARN"]
ALERT_TOPIC_ARN = os.environ["ALERT_TOPIC_ARN"]
ECS_CLUSTER = os.environ["ECS_CLUSTER"]
SILVER_TASK_DEFINITION = os.environ["SILVER_TASK_DEFINITION"]
SILVER_SUBNET_ID = os.environ["SILVER_SUBNET_ID"]
SILVER_SECURITY_GROUP_ID = os.environ["SILVER_SECURITY_GROUP_ID"]
SILVER_CONTAINER_NAME = os.environ["SILVER_CONTAINER_NAME"]

# The only upload name accepted until the upload form exists and names objects itself.
QUARANTINE_KEY_PATTERN = re.compile(r"council-\d{4}-\d{2}-\d{2}/audio\.[A-Za-z0-9]+")


def handler(event, _context):
    """Copy a clean object to assets, or alert when the scan did not come back clean.

    The object key and version come from the GuardDuty event. The object is copied to a
    folder of its own in assets. The silver transcript task is started with the key of
    that copy, so it transcribes this recording and no other. A clean object whose key does
    not match the expected upload name is left in quarantine and reported, because nothing
    downstream could find it in assets. The quarantine version is deleted last. If the copy or the task start fails, the
    version is still in quarantine, so the automatic retry can repeat the whole
    sequence. Once the retries run out, the failure destination publishes an alert.
    """
    detail = event["detail"]
    scanned_object = detail["s3ObjectDetails"]
    object_key = scanned_object["objectKey"]
    version_id = scanned_object["versionId"]
    scan_result = detail["scanResultDetails"]["scanResultStatus"]

    if scan_result != "NO_THREATS_FOUND":
        alert(scan_result, object_key)
        return

    if not QUARANTINE_KEY_PATTERN.fullmatch(object_key):
        # The key alone does not say how to fix the upload, so the alert states the expected name.
        alert(
            "UNEXPECTED_OBJECT_KEY",
            object_key,
            f"Unexpected quarantine object key: {object_key}. "
            "Expected council-YYYY-MM-DD/audio.<supported extension>. "
            "The clean object remains in quarantine. Rename or re-upload it with the expected key.",
        )
        return

    assets_key = build_assets_key(object_key, version_id)
    copy_to_assets(object_key, assets_key, version_id)
    start_silver_task(assets_key)
    delete_quarantine_version(object_key, version_id)


def build_assets_key(object_key, version_id):
    """Return the key the recording is copied to, inside a folder made for this recording.

    The short id is the first eight characters of a hash of the version id, so two
    uploads from the same council on the same day get different folders. The same
    version always gives the same folder. The automatic retry repeats the whole
    sequence, so a random id would leave a second copy of the recording on each retry.
    """
    folder, file_name = object_key.split("/")
    extension = file_name.rsplit(".", 1)[1]
    short_id = hashlib.sha256(version_id.encode()).hexdigest()[:8]
    return f"{folder}-{short_id}/audio.{extension}"


def copy_to_assets(object_key, assets_key, version_id):
    """Copy one quarantine version into assets under assets_key, encrypted with the evals key.

    The copy takes whatever tags the quarantine version has at that moment. GuardDuty
    may not have written its scan result tag yet, so nothing relies on that tag.
    A single copy request handles an object up to 5 GB, which is far above the length
    of a council meeting recording.
    """
    s3.copy_object(
        Bucket=ASSETS_BUCKET,
        Key=assets_key,
        CopySource={"Bucket": QUARANTINE_BUCKET, "Key": object_key, "VersionId": version_id},
        ServerSideEncryption="aws:kms",
        SSEKMSKeyId=KMS_KEY_ARN,
    )


def delete_quarantine_version(object_key, version_id):
    """Permanently remove the scanned version from quarantine.

    Deleting by version id removes the bytes at once. It does not leave a delete
    marker or a noncurrent version. Other versions of the same key are not touched.
    """
    s3.delete_object(Bucket=QUARANTINE_BUCKET, Key=object_key, VersionId=version_id)


def start_silver_task(assets_key):
    """Start the silver transcript task for the recording at this key in assets.

    The task definition is created by AIILG-1305 under the family named in the
    environment. A response that lists failures means the task did not start.
    """
    response = ecs.run_task(
        cluster=ECS_CLUSTER,
        taskDefinition=SILVER_TASK_DEFINITION,
        launchType="FARGATE",
        networkConfiguration={
            "awsvpcConfiguration": {
                "subnets": [SILVER_SUBNET_ID],
                "securityGroups": [SILVER_SECURITY_GROUP_ID],
                "assignPublicIp": "DISABLED",
            }
        },
        overrides={
            "containerOverrides": [
                {
                    "name": SILVER_CONTAINER_NAME,
                    "environment": [{"name": "RECORDING_OBJECT_KEY", "value": assets_key}],
                }
            ]
        },
    )
    if response["failures"]:
        raise RuntimeError(response["failures"])


def alert(scan_result, object_key, message=None):
    """Publish the scan result and the object key. The object stays in quarantine.

    message is included when the caller has something to explain, such as the name a
    clean upload was expected to have.
    """
    payload = {"scan_result": scan_result, "object_key": object_key}
    if message is not None:
        payload["message"] = message
    sns.publish(
        TopicArn=ALERT_TOPIC_ARN,
        Subject=f"Evals quarantine scan: {scan_result}",
        Message=json.dumps(payload),
    )
