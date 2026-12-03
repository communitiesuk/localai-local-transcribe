from __future__ import annotations

import json

from evals.transcription.src.s3_entrypoint import write_summary


def test_write_summary_copies_only_the_summary_numbers(tmp_path):
    results_path = tmp_path / "evaluation_results_1.json"
    results_path.write_text(
        json.dumps(
            {
                "summaries": {"azure": {"wer": 0.1}},
                "wer_by_group": {"all": 0.1},
                "engines": {"azure": [{"transcript": "private text"}]},
            }
        )
    )
    summary_path = tmp_path / "summary.json"

    write_summary(results_path, summary_path)

    assert json.loads(summary_path.read_text()) == {"summaries": {"azure": {"wer": 0.1}}, "wer_by_group": {"all": 0.1}}


def test_write_summary_skips_a_section_the_results_do_not_have(tmp_path):
    results_path = tmp_path / "evaluation_results_1.json"
    results_path.write_text(json.dumps({"summaries": {"azure": {"wer": 0.1}}}))
    summary_path = tmp_path / "summary.json"

    write_summary(results_path, summary_path)

    assert json.loads(summary_path.read_text()) == {"summaries": {"azure": {"wer": 0.1}}}
