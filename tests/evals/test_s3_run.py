from __future__ import annotations

import re
from unittest.mock import MagicMock, patch

from evals.s3_run import VERIFIED_TAG, download_object, list_verified_recordings, new_run_prefix, upload_folder


def make_client(keys_to_tags: dict[str, list[dict[str, str]]]) -> MagicMock:
    """Build a stand-in S3 client that lists the given keys on one page and returns each key's tags."""
    client = MagicMock()
    client.get_paginator.return_value.paginate.return_value = [{"Contents": [{"Key": key} for key in keys_to_tags]}]

    def get_object_tagging(**request: str) -> dict:
        return {"TagSet": keys_to_tags[request["Key"]]}

    client.get_object_tagging.side_effect = get_object_tagging
    return client


def test_list_verified_recordings_keeps_only_verified_recordings_with_a_listed_suffix():
    client = make_client(
        {
            "meeting_one.mp3": [VERIFIED_TAG],
            "meeting_two.mp3": [{"Key": "verified", "Value": "false"}],
            "meeting_three.MP3": [VERIFIED_TAG],
            "meeting_one.txt": [VERIFIED_TAG],
            "drafts/meeting_four.mp3": [VERIFIED_TAG],
            "counterfactuals/meeting_five.mp3": [VERIFIED_TAG],
        }
    )

    with patch("evals.s3_run.boto3.client", return_value=client):
        keys = list_verified_recordings("assets", {".mp3"})

    assert keys == ["meeting_one.mp3", "meeting_three.MP3"]


def test_download_object_keeps_the_key_as_the_relative_path(tmp_path):
    client = MagicMock()

    with patch("evals.s3_run.boto3.client", return_value=client):
        destination = download_object("assets", "folder/meeting.mp3", tmp_path)

    assert destination == tmp_path / "folder" / "meeting.mp3"
    assert destination.parent.is_dir()
    client.download_file.assert_called_once_with("assets", "folder/meeting.mp3", str(destination))


def test_new_run_prefix_names_the_evaluation_and_the_utc_time():
    assert re.fullmatch(r"bias/\d{8}T\d{6}Z/", new_run_prefix("bias"))


def test_upload_folder_uploads_every_file_when_no_names_are_given(tmp_path):
    (tmp_path / "nested").mkdir()
    (tmp_path / "summary.json").write_text("{}")
    (tmp_path / "nested" / "detail.txt").write_text("text")
    client = MagicMock()

    with patch("evals.s3_run.boto3.client", return_value=client):
        upload_folder(tmp_path, "outputs", "bias/run/")

    uploaded_keys = {call.args[2] for call in client.upload_file.call_args_list}
    assert uploaded_keys == {"bias/run/summary.json", "bias/run/nested/detail.txt"}


def test_upload_folder_uploads_only_the_named_files(tmp_path):
    (tmp_path / "nested").mkdir()
    (tmp_path / "summary.json").write_text("{}")
    (tmp_path / "nested" / "detail.txt").write_text("text")
    client = MagicMock()

    with patch("evals.s3_run.boto3.client", return_value=client):
        upload_folder(tmp_path, "results", "bias/run/", {"summary.json"})

    uploaded_keys = {call.args[2] for call in client.upload_file.call_args_list}
    assert uploaded_keys == {"bias/run/summary.json"}
