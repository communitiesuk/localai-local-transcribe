from __future__ import annotations

from pathlib import Path

import pytest
import yaml

from evals.config_files import load_yaml_with_extends, merge_settings
from evals.summarisation.src.common.config import default_criteria, load_config

REPOSITORY_ROOT = Path(__file__).resolve().parents[2]
SUMMARISATION_CONFIGS = REPOSITORY_ROOT / "evals" / "summarisation" / "configs"
TRANSCRIPTION_CONFIGS = REPOSITORY_ROOT / "evals" / "transcription" / "configs"


def test_merge_settings_merges_sections_and_replaces_lists():
    base = {"run": {"limit": 2, "split": "test"}, "metrics": ["accuracy", "coverage"], "name": "base"}
    overrides = {"run": {"limit": 5}, "metrics": ["readability"]}

    assert merge_settings(base, overrides) == {
        "run": {"limit": 5, "split": "test"},
        "metrics": ["readability"],
        "name": "base",
    }


def test_load_yaml_with_extends_reads_base_relative_to_the_extending_file(tmp_path):
    (tmp_path / "base").mkdir()
    (tmp_path / "base" / "pipeline.yaml").write_text(yaml.safe_dump({"judge": {"pass_threshold": 4}, "a": 1}))
    (tmp_path / "hand.yaml").write_text(yaml.safe_dump({"extends": "base/pipeline.yaml", "a": 2}))

    assert load_yaml_with_extends(tmp_path / "hand.yaml") == {"judge": {"pass_threshold": 4}, "a": 2}


def test_load_yaml_with_extends_follows_a_chain(tmp_path):
    (tmp_path / "one.yaml").write_text(yaml.safe_dump({"a": 1, "b": 1, "c": 1}))
    (tmp_path / "two.yaml").write_text(yaml.safe_dump({"extends": "one.yaml", "b": 2, "c": 2}))
    (tmp_path / "three.yaml").write_text(yaml.safe_dump({"extends": "two.yaml", "c": 3}))

    assert load_yaml_with_extends(tmp_path / "three.yaml") == {"a": 1, "b": 2, "c": 3}


@pytest.mark.parametrize(
    ("hand_run_config", "pipeline_config"),
    [
        ("counterfactual.yaml", "scheduled_bias.yaml"),
        ("hallucination.yaml", "scheduled_standard.yaml"),
    ],
)
def test_summarisation_hand_run_configs_share_the_pipeline_settings(hand_run_config, pipeline_config):
    """A change to a pipeline setting must reach the hand run config built on it."""
    hand_run = load_config(SUMMARISATION_CONFIGS / hand_run_config)
    pipeline = load_yaml_with_extends(SUMMARISATION_CONFIGS / pipeline_config)

    assert hand_run.judge.model_dump() == pipeline["judge"]
    # Neither file lists metrics, so the hand run and the scheduled run both score every dimension.
    assert "metrics" not in pipeline
    assert hand_run.metrics == default_criteria()
    assert len(hand_run.metrics) == 8
    assert hand_run.prompts.model_dump(exclude_none=True) == pipeline["prompts"]
    assert hand_run.run.eval_type == pipeline["run"]["eval_type"]
    assert hand_run.run.prompt_version == pipeline["run"]["prompt_version"]
    assert hand_run.hallucination.enabled == pipeline.get("hallucination", {}).get("enabled", False)


def test_transcription_hand_run_config_shares_the_pipeline_settings():
    hand_run = load_yaml_with_extends(TRANSCRIPTION_CONFIGS / "audio_files.yaml")
    pipeline = load_yaml_with_extends(TRANSCRIPTION_CONFIGS / "scheduled_audio_files.yaml")

    for setting in ("dataset", "adapters", "check_drift_thresholds"):
        assert hand_run[setting] == pipeline[setting]
    assert "extends" not in hand_run
