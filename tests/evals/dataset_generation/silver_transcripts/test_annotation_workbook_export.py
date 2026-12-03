"""Tests for the annotation workbook the silver transcript pipeline writes after a run."""

from __future__ import annotations

import json
from pathlib import Path

from openpyxl import load_workbook

from evals.dataset_generation.silver_transcripts.src.main import _annotation_rows, _export_run_workbooks
from evals.dataset_generation.silver_transcripts.src.models import MeetingMetadata

GENERATED = {
    "sample_id": "M001",
    "source_audio": "input/m001.mp3",
    "engine": "azure",
    "generated_at": "2026-01-01T00:00:00Z",
    "status": "completed",
    "cutoff_seconds": 60.0,
}


def _draft(work_dir: Path, segment_count: int = 2) -> Path:
    draft = work_dir / "drafts" / "M001"
    (draft / "segments").mkdir(parents=True)
    (draft / "metadata.json").write_text(json.dumps(GENERATED), encoding="utf-8")
    (draft / "draft.txt").write_text("Speaker 1: One two three.\nSpeaker 2: Four five.\n", encoding="utf-8")
    for index in range(segment_count):
        folder = draft / "segments" / f"segment_{index:04d}"
        folder.mkdir()
        (folder / "audio.txt").write_text("Speaker 1: Hello.\n", encoding="utf-8")
        (folder / "metadata.json").write_text(
            json.dumps(
                {
                    **GENERATED,
                    "meeting_id": "M001",
                    "source_start_seconds": index * 60,
                    "source_end_seconds": (index + 1) * 60,
                }
            ),
            encoding="utf-8",
        )
    return draft


def test_rows_prefill_keys_and_timings_but_no_judgements(tmp_path: Path) -> None:
    _draft(tmp_path)

    rows = _annotation_rows(tmp_path / "drafts" / "M001", "M001")

    # No transcript measurements: reconciliation takes those from the corrected segments.
    assert rows["meeting"] == {"meeting_id": "M001"}
    assert rows["speakers"] == []
    assert [row["segment_id"] for row in rows["segments"]] == ["segment_0000", "segment_0001"]
    assert rows["segments"][1]["source_start_seconds"] == 60


def test_unreadable_segment_metadata_is_skipped_not_fatal(tmp_path: Path) -> None:
    draft = _draft(tmp_path)
    (draft / "segments" / "segment_0001" / "metadata.json").write_text("{ not json", encoding="utf-8")

    rows = _annotation_rows(draft, "M001")

    assert [row["segment_id"] for row in rows["segments"]] == ["segment_0000"]


def test_a_run_writes_one_workbook_per_completed_draft(tmp_path: Path) -> None:
    _draft(tmp_path)
    records = [
        MeetingMetadata.model_validate({**GENERATED, "status": "completed"}),
        MeetingMetadata.model_validate({**GENERATED, "sample_id": "M002", "status": "failed"}),
    ]

    outputs = _export_run_workbooks(tmp_path, records)

    assert outputs == [tmp_path / "drafts" / "M001" / "metadata_annotations.xlsx"]
    worksheet = load_workbook(outputs[0])["Segments"]
    headers = [cell.value for cell in worksheet[1]]
    assert headers[:2] == ["meeting_id", "segment_id"]
    assert worksheet["B2"].value == "segment_0000"


def test_a_re_run_never_overwrites_an_annotated_workbook(tmp_path: Path) -> None:
    """generate_transcripts resumes completed drafts, so a re-run must not clobber the form."""
    _draft(tmp_path)
    records = [MeetingMetadata.model_validate({**GENERATED, "status": "completed"})]
    (path,) = _export_run_workbooks(tmp_path, records)
    workbook = load_workbook(path)
    workbook["Segments"]["E2"] = "high"
    workbook.save(path)

    assert _export_run_workbooks(tmp_path, records) == []

    assert load_workbook(path)["Segments"]["E2"].value == "high"


def test_a_resumed_draft_without_a_workbook_still_gets_one(tmp_path: Path) -> None:
    """Drafts generated before the workbook existed should pick one up on the next run."""
    _draft(tmp_path)
    records = [MeetingMetadata.model_validate({**GENERATED, "status": "completed"})]

    assert len(_export_run_workbooks(tmp_path, records)) == 1
