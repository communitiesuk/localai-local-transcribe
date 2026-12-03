from __future__ import annotations

import pytest

from evals.config_files import load_yaml_with_extends
from evals.summarisation.src.bias_s3_entrypoint import SCHEDULED_CONFIG as BIAS_CONFIG
from evals.summarisation.src.common.config import AppConfig
from evals.summarisation.src.s3_entrypoint import SCHEDULED_CONFIG as STANDARD_CONFIG
from evals.summarisation.src.s3_entrypoint import to_evaluation_dialogue


def test_to_evaluation_dialogue_rewrites_annotator_speaker_labels():
    transcript = "Speaker 1: Hello there.\nspeaker 2:   Good morning.\nSpeaker 1: Shall we start?"

    assert to_evaluation_dialogue(transcript) == (
        "#Speaker 1#: Hello there.\n#speaker 2#: Good morning.\n#Speaker 1#: Shall we start?"
    )


def test_to_evaluation_dialogue_keeps_lines_without_a_speaker_label():
    assert to_evaluation_dialogue("Speaker 1: Hello.\nA line with no label.") == (
        "#Speaker 1#: Hello.\nA line with no label."
    )


@pytest.mark.parametrize("scheduled_config", [STANDARD_CONFIG, BIAS_CONFIG])
def test_scheduled_configs_are_valid_once_the_entrypoint_adds_the_folders(scheduled_config):
    """The entrypoints supply the dataset and the folders at run time, so they are supplied here as well."""
    settings = load_yaml_with_extends(scheduled_config)
    settings.setdefault("dataset", {"name": "dialogues", "source": "local_dir"})
    settings["run"].setdefault("input_dir", "input")

    AppConfig.model_validate(settings)
