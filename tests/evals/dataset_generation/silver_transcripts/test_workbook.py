"""Tests for the meeting metadata annotation workbook export, read and reconcile paths."""

import json
import logging
from collections import Counter
from pathlib import Path
from typing import Any

import pytest
from openpyxl import load_workbook

from evals.dataset_generation.silver_transcripts.src.workbook.export import export_workbook
from evals.dataset_generation.silver_transcripts.src.workbook.read import WorkbookReadError, read_workbook
from evals.dataset_generation.silver_transcripts.src.workbook.reconcile import main, reconcile_silver_transcript
from evals.dataset_generation.silver_transcripts.src.workbook.schema import (
    DEFAULT_SCHEMA_PATH,
    ENTITY_SHEETS,
    SOURCE_KEYWORD,
    WorkbookSchema,
    load_schema,
)

# Exactly the columns the workbook collects, so the document round-trips unchanged.
SAMPLE: dict[str, Any] = {
    "meeting": {
        "meeting_id": "M001",
        "unique_speaker_count": 3,
        "meeting_domain": "housing",
        "meeting_domain_other": None,
        "primary_language": "en-GB",
        "summary_template_id": "tmpl-housing-v2",
    },
    "speakers": [
        {
            "meeting_id": "M001",
            "speaker_id": "Speaker 1",
            "accent_category": "first_language_english",
            "accent_detail": "Northern English",
        },
        {
            "meeting_id": "M001",
            "speaker_id": "Speaker 2",
            "accent_category": None,
            "accent_detail": None,
        },
    ],
    "segments": [
        {
            "meeting_id": "M001",
            "segment_id": "segment_0000",
            "source_start_seconds": 0,
            "source_end_seconds": 60,
            "intelligibility_difficulty": "low",
            "background_noise": "none",
            "recording_issues": "none",
            "recording_issues_other": None,
            "other_languages": [],
            "protected_characteristics_assessed": True,
            "protected_characteristics_present": [],
        },
        {
            "meeting_id": "M001",
            "segment_id": "segment_0001",
            "source_start_seconds": 60,
            "source_end_seconds": 118.5,
            "intelligibility_difficulty": None,
            "background_noise": "significant",
            "recording_issues": "other",
            "recording_issues_other": "microphone clipping",
            "other_languages": ["pl", "ur"],
            "protected_characteristics_assessed": True,
            "protected_characteristics_present": ["age", "disability"],
        },
    ],
}

# Column letters on the Segments sheet, which follows schema property order.
INTELLIGIBILITY_COLUMN = "E"
SOURCE_START_COLUMN = "C"
ASSESSED_COLUMN = "J"


@pytest.fixture(scope="module")
def schema() -> WorkbookSchema:
    return load_schema(DEFAULT_SCHEMA_PATH)


@pytest.fixture
def populated_workbook(schema: WorkbookSchema, tmp_path: Path) -> Path:
    return export_workbook(schema, tmp_path / "filled.xlsx", SAMPLE)


def test_schema_parses_into_three_entity_sheets(schema: WorkbookSchema) -> None:
    assert list(schema.sheets) == ["Meeting", "Speakers", "Segments"]


def test_schema_has_no_duplicate_property_names() -> None:
    """A pasted-twice property is legal JSON but silently discards the earlier copy."""
    duplicates: list[str] = []

    def collect(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
        counts = Counter(key for key, _ in pairs)
        duplicates.extend(key for key, count in counts.items() if count > 1)
        return dict(pairs)

    json.loads(DEFAULT_SCHEMA_PATH.read_text(encoding="utf-8"), object_pairs_hook=collect)
    assert duplicates == []


def test_sample_document_matches_the_form_columns(schema: WorkbookSchema) -> None:
    """Guards the fixture against drift if the schema gains or loses a form field."""
    for entity, sheet in ENTITY_SHEETS.items():
        expected = {spec.source_field for spec in schema.columns(sheet)}
        record = SAMPLE[entity] if entity == "meeting" else SAMPLE[entity][-1]
        assert set(record) == expected, f"{sheet} fixture is out of step with the schema"


def test_closed_set_array_is_flattened_to_one_column_per_member(schema: WorkbookSchema) -> None:
    names = [spec.name for spec in schema.columns("Segments")]
    assert "protected_characteristics_present" not in names
    assert names.count("reference_age") == 1
    assert len([name for name in names if name.startswith("reference_")]) == 8


def test_open_ended_array_stays_a_single_delimited_column(schema: WorkbookSchema) -> None:
    (spec,) = [spec for spec in schema.columns("Segments") if spec.name == "other_languages"]
    assert spec.is_delimited_list is True


def test_null_is_dropped_from_dropdown_choices(schema: WorkbookSchema) -> None:
    (spec,) = [spec for spec in schema.columns("Segments") if spec.name == "intelligibility_difficulty"]
    assert spec.enum == ("low", "moderate", "high")
    assert spec.nullable is True


def test_untagged_property_is_rejected(tmp_path: Path) -> None:
    document = json.loads(DEFAULT_SCHEMA_PATH.read_text(encoding="utf-8"))
    del document["properties"]["segments"]["items"]["properties"]["background_noise"][SOURCE_KEYWORD]
    path = tmp_path / "untagged.json"
    path.write_text(json.dumps(document), encoding="utf-8")

    with pytest.raises(KeyError, match=r"segments\.background_noise"):
        load_schema(path)


def test_blank_template_has_one_sheet_per_entity_and_headers_only(schema: WorkbookSchema, tmp_path: Path) -> None:
    path = export_workbook(schema, tmp_path / "blank.xlsx")
    workbook = load_workbook(path)
    assert workbook.sheetnames == ["Meeting", "Speakers", "Segments"]
    assert workbook["Segments"].cell(row=2, column=1).value is None


def test_export_adds_dropdowns_for_every_enum_column(populated_workbook: Path) -> None:
    worksheet = load_workbook(populated_workbook)["Segments"]
    list_validations = [dv for dv in worksheet.data_validations.dataValidation if dv.type == "list"]
    # intelligibility, background noise, recording issues, the assessed flag, and eight reference_* columns.
    assert len(list_validations) == 12


def test_export_adds_range_checks_from_schema_bounds(populated_workbook: Path) -> None:
    worksheet = load_workbook(populated_workbook)["Segments"]
    # openpyxl returns formulae as strings once the file has been through a save/load cycle.
    bounded = [
        dv
        for dv in worksheet.data_validations.dataValidation
        if dv.operator == "greaterThanOrEqual" and float(dv.formula1) == 0
    ]
    assert bounded, "source_start_seconds should be bounded at 0 or greater"


def test_round_trip_preserves_the_document(schema: WorkbookSchema, populated_workbook: Path) -> None:
    assert read_workbook(schema, populated_workbook) == SAMPLE


def test_round_trip_is_stable_across_a_second_pass(
    schema: WorkbookSchema, populated_workbook: Path, tmp_path: Path
) -> None:
    once = read_workbook(schema, populated_workbook)
    again = read_workbook(schema, export_workbook(schema, tmp_path / "second.xlsx", once))
    assert again == once


def test_blank_cells_round_trip_as_explicit_nulls(schema: WorkbookSchema, populated_workbook: Path) -> None:
    segment = read_workbook(schema, populated_workbook)["segments"][1]
    assert segment["intelligibility_difficulty"] is None
    assert segment["recording_issues_other"] == "microphone clipping"
    assert segment["protected_characteristics_present"] == ["age", "disability"]


def test_a_row_with_no_assessed_flag_reads_as_unassessed_not_absent(
    schema: WorkbookSchema, populated_workbook: Path
) -> None:
    """An annotator who skips a row must not have it recorded as a finding of absence."""
    workbook = load_workbook(populated_workbook)
    # SAMPLE's first segment is assessed with nothing found; clearing the flag means nobody looked.
    workbook["Segments"][f"{ASSESSED_COLUMN}2"] = None
    workbook.save(populated_workbook)

    segment = read_workbook(schema, populated_workbook)["segments"][0]
    assert segment["protected_characteristics_assessed"] is None
    assert segment["protected_characteristics_present"] is None


def test_invalid_enum_is_rejected_with_a_cell_reference(schema: WorkbookSchema, populated_workbook: Path) -> None:
    workbook = load_workbook(populated_workbook)
    workbook["Segments"][f"{INTELLIGIBILITY_COLUMN}2"] = "very_high"
    workbook.save(populated_workbook)

    with pytest.raises(WorkbookReadError) as error:
        read_workbook(schema, populated_workbook)
    assert f"Segments!{INTELLIGIBILITY_COLUMN}2" in str(error.value)
    assert "intelligibility_difficulty" in str(error.value)


def test_out_of_range_number_is_rejected(schema: WorkbookSchema, populated_workbook: Path) -> None:
    workbook = load_workbook(populated_workbook)
    workbook["Segments"][f"{SOURCE_START_COLUMN}2"] = -5
    workbook.save(populated_workbook)

    with pytest.raises(WorkbookReadError, match="below the minimum of 0"):
        read_workbook(schema, populated_workbook)


def test_missing_required_key_is_rejected(schema: WorkbookSchema, populated_workbook: Path) -> None:
    workbook = load_workbook(populated_workbook)
    workbook["Segments"]["B2"] = None
    workbook.save(populated_workbook)

    with pytest.raises(WorkbookReadError, match="required value is missing"):
        read_workbook(schema, populated_workbook)


def test_non_integer_in_an_integer_field_is_rejected(schema: WorkbookSchema, populated_workbook: Path) -> None:
    workbook = load_workbook(populated_workbook)
    workbook["Meeting"]["B2"] = 3.7  # unique_speaker_count
    workbook.save(populated_workbook)

    with pytest.raises(WorkbookReadError, match="expected a whole number"):
        read_workbook(schema, populated_workbook)


def test_all_problems_are_reported_together(schema: WorkbookSchema, populated_workbook: Path) -> None:
    workbook = load_workbook(populated_workbook)
    workbook["Segments"][f"{INTELLIGIBILITY_COLUMN}2"] = "very_high"
    workbook["Segments"][f"{SOURCE_START_COLUMN}2"] = -5
    workbook.save(populated_workbook)

    with pytest.raises(WorkbookReadError, match="2 cell\\(s\\) could not be read"):
        read_workbook(schema, populated_workbook)


def test_renamed_header_is_rejected_rather_than_silently_misread(
    schema: WorkbookSchema, populated_workbook: Path
) -> None:
    workbook = load_workbook(populated_workbook)
    workbook["Segments"][f"{INTELLIGIBILITY_COLUMN}1"] = "difficulty"
    workbook.save(populated_workbook)

    with pytest.raises(WorkbookReadError, match="headers do not match the schema"):
        read_workbook(schema, populated_workbook)


def test_trailing_blank_rows_are_ignored(schema: WorkbookSchema, populated_workbook: Path) -> None:
    workbook = load_workbook(populated_workbook)
    workbook["Segments"]["A400"] = None
    workbook.save(populated_workbook)
    assert len(read_workbook(schema, populated_workbook)["segments"]) == 2


GENERATED_MEETING = {
    "sample_id": "M001",
    "source_audio": "input/m001.mp3",
    "engine": "azure",
    "generated_at": "2026-01-01T00:00:00Z",
    "status": "completed",
    "cutoff_seconds": 60.0,
    "segment_count": 2,
    "utterance_count": 12,
    "scored_utterance_count": 10,
    "mean_utterance_confidence": 0.9,
    "std_utterance_confidence": 0.05,
    # MeetingMetadata carries this; the schema does not, so reconciliation must drop it.
    "error": None,
}
TRANSCRIPTS = {
    "segment_0000": "Speaker 1: Morning all.\nSpeaker 2: Morning.\n",
    "segment_0001": "Speaker 1: Shall we start?\n\nSpeaker 2: Yes.\n",
}


def _write_draft(root: Path, document: dict[str, Any] = SAMPLE) -> Path:
    """Lay out a silver transcript draft the way the pipeline does, plus a filled workbook."""
    draft = root / "drafts" / "M001"
    (draft / "segments").mkdir(parents=True)
    (draft / "metadata.json").write_text(json.dumps(GENERATED_MEETING), encoding="utf-8")
    (draft / "draft.txt").write_text("".join(TRANSCRIPTS.values()), encoding="utf-8")
    for index, (segment_id, text) in enumerate(TRANSCRIPTS.items()):
        folder = draft / "segments" / segment_id
        folder.mkdir()
        (folder / "audio.txt").write_text(text, encoding="utf-8")
        (folder / "metadata.json").write_text(
            json.dumps(
                {
                    **GENERATED_MEETING,
                    "meeting_id": "M001",
                    "source_start_seconds": index * 60,
                    "source_end_seconds": (index + 1) * 60,
                }
            ),
            encoding="utf-8",
        )
    schema = load_schema(DEFAULT_SCHEMA_PATH)
    export_workbook(schema, draft / "metadata_annotations.xlsx", document)
    return draft


def _reconcile(schema: WorkbookSchema, draft: Path) -> dict[str, Any]:
    path = reconcile_silver_transcript(
        schema, draft / "metadata_annotations.xlsx", draft, draft / "metadata_final.json"
    )
    document: dict[str, Any] = json.loads(path.read_text(encoding="utf-8"))
    return document


def test_reconcile_output_only_uses_properties_the_schema_declares(schema: WorkbookSchema, tmp_path: Path) -> None:
    """The schema closes every object to additional properties, so a stray key fails validation."""
    document = _reconcile(schema, _write_draft(tmp_path))

    assert set(document) == {"meeting", "speakers", "segments"}
    for entity in ENTITY_SHEETS:
        declared = set(schema.properties(entity))
        rows = [document[entity]] if entity == "meeting" else document[entity]
        for row in rows:
            assert set(row) <= declared, f"{entity} carries undeclared keys: {set(row) - declared}"


def test_reconcile_carries_generated_provenance_alongside_annotations(schema: WorkbookSchema, tmp_path: Path) -> None:
    document = _reconcile(schema, _write_draft(tmp_path))

    assert document["meeting"]["engine"] == "azure"
    assert document["meeting"]["meeting_domain"] == "housing"
    assert "error" not in document["meeting"]
    first = document["segments"][0]
    assert first["engine"] == "azure"
    assert first["background_noise"] == "none"
    # segment_count exists on the meeting but not on a segment.
    assert "segment_count" not in first


def test_reconcile_records_corrected_transcripts_and_their_speakers(schema: WorkbookSchema, tmp_path: Path) -> None:
    document = _reconcile(schema, _write_draft(tmp_path))

    assert document["segments"][0]["corrected_transcript"] == TRANSCRIPTS["segment_0000"]
    assert document["segments"][1]["speakers_present"] == ["Speaker 1", "Speaker 2"]


def test_reconcile_counts_words_in_the_corrected_transcripts(schema: WorkbookSchema, tmp_path: Path) -> None:
    """Seven spoken words across the two segments; 'Speaker N:' labels are not transcript."""
    document = _reconcile(schema, _write_draft(tmp_path))

    assert document["meeting"]["transcript_word_count"] == 7


def test_reconcile_recounts_words_after_a_correction(schema: WorkbookSchema, tmp_path: Path) -> None:
    """The count must describe the corrected transcript, not the draft it was corrected from."""
    draft = _write_draft(tmp_path)
    corrected = draft / "segments" / "segment_0001" / "audio.txt"
    corrected.write_text("Speaker 1: Shall we make a start on the agenda?\n", encoding="utf-8")

    document = _reconcile(schema, draft)

    # Three words still in segment_0000, eight in the rewritten segment_0001.
    assert document["meeting"]["transcript_word_count"] == 3 + 8


def test_reconcile_derives_speaker_count_when_the_annotator_leaves_it_blank(
    schema: WorkbookSchema, tmp_path: Path
) -> None:
    blank = {**SAMPLE, "meeting": {**SAMPLE["meeting"], "unique_speaker_count": None}}
    document = _reconcile(schema, _write_draft(tmp_path, blank))

    assert document["meeting"]["unique_speaker_count"] == 2


def test_reconcile_keeps_the_annotated_speaker_count_and_warns(
    schema: WorkbookSchema, tmp_path: Path, caplog: pytest.LogCaptureFixture
) -> None:
    """SAMPLE claims three speakers but lists two, which is the annotator's call to make."""
    document = _reconcile(schema, _write_draft(tmp_path))

    assert document["meeting"]["unique_speaker_count"] == 3
    assert "unique_speaker_count=3" in caplog.text


def test_reconcile_warns_when_transcript_speakers_differ_from_the_sheet(
    schema: WorkbookSchema, tmp_path: Path, caplog: pytest.LogCaptureFixture
) -> None:
    draft = _write_draft(tmp_path)
    transcript = draft / "segments" / "segment_0001" / "audio.txt"
    transcript.write_text("Speaker 3: Who am I?\n", encoding="utf-8")

    _reconcile(schema, draft)

    assert "Speaker 3" in caplog.text


def test_a_run_that_warned_ends_by_saying_how_many(tmp_path: Path, caplog: pytest.LogCaptureFixture) -> None:
    """Otherwise the end of a warned-over run looks just like a clean one."""
    # SAMPLE claims three speakers but lists two, which warns without failing.
    draft = _write_draft(tmp_path)

    with caplog.at_level(logging.INFO):
        assert main(["--draft", str(draft)]) == 0

    assert "with 1 warning(s) above" in caplog.text


def test_a_clean_run_says_nothing_about_warnings(tmp_path: Path, caplog: pytest.LogCaptureFixture) -> None:
    agreed = {**SAMPLE, "meeting": {**SAMPLE["meeting"], "unique_speaker_count": None}}
    draft = _write_draft(tmp_path, agreed)

    with caplog.at_level(logging.INFO):
        assert main(["--draft", str(draft)]) == 0

    assert "Wrote gold-standard metadata" in caplog.text
    assert "warning(s)" not in caplog.text


def test_reconcile_rejects_a_workbook_segment_missing_from_the_draft(schema: WorkbookSchema, tmp_path: Path) -> None:
    draft = _write_draft(tmp_path)
    workbook = load_workbook(draft / "metadata_annotations.xlsx")
    # A row beyond the draft's two segments, leaving both of those rows intact.
    workbook["Segments"]["A4"], workbook["Segments"]["B4"] = "M001", "segment_9999"
    workbook.save(draft / "metadata_annotations.xlsx")

    with pytest.raises(WorkbookReadError, match="segment IDs not found in draft: segment_9999"):
        _reconcile(schema, draft)


def test_reconcile_rejects_a_draft_segment_missing_from_the_workbook(schema: WorkbookSchema, tmp_path: Path) -> None:
    """Without this the row is built from pipeline metadata alone and has no segment_id."""
    draft = _write_draft(tmp_path)
    workbook = load_workbook(draft / "metadata_annotations.xlsx")
    # Blank every column, or the row is read as a partly filled one and fails on its missing keys.
    # Assigned through .value because cell(value=None) leaves the existing contents alone.
    for index in range(1, len(schema.columns("Segments")) + 1):
        workbook["Segments"].cell(row=3, column=index).value = None
    workbook.save(draft / "metadata_annotations.xlsx")

    with pytest.raises(WorkbookReadError, match="no Segments row for segment_0001"):
        _reconcile(schema, draft)


def test_reconcile_leaves_speaker_count_unknown_when_the_sheet_is_empty(schema: WorkbookSchema, tmp_path: Path) -> None:
    """The pipeline ships an empty Speakers sheet, so deriving 0 would assert "no speakers"."""
    blank = {**SAMPLE, "speakers": [], "meeting": {**SAMPLE["meeting"], "unique_speaker_count": None}}
    document = _reconcile(schema, _write_draft(tmp_path, blank))

    assert document["meeting"]["unique_speaker_count"] is None


def test_reconcile_rejects_a_duplicate_speaker_id(schema: WorkbookSchema, tmp_path: Path) -> None:
    repeated = {**SAMPLE, "speakers": [SAMPLE["speakers"][0], SAMPLE["speakers"][0]]}
    draft = _write_draft(tmp_path, repeated)

    with pytest.raises(WorkbookReadError, match="repeated: Speaker 1"):
        _reconcile(schema, draft)


def test_reconcile_rejects_an_unlabelled_transcript_line(schema: WorkbookSchema, tmp_path: Path) -> None:
    draft = _write_draft(tmp_path)
    transcript = draft / "segments" / "segment_0000" / "audio.txt"
    transcript.write_text("Speaker 1: Morning.\nno speaker label here\n", encoding="utf-8")

    with pytest.raises(WorkbookReadError, match=r"audio\.txt:2: expected 'Speaker ID: utterance'"):
        _reconcile(schema, draft)


def test_reconcile_reports_a_missing_segments_directory(schema: WorkbookSchema, tmp_path: Path) -> None:
    draft = _write_draft(tmp_path)
    for segment_id in TRANSCRIPTS:
        for child in (draft / "segments" / segment_id).iterdir():
            child.unlink()
        (draft / "segments" / segment_id).rmdir()
    (draft / "segments").rmdir()

    with pytest.raises(WorkbookReadError, match="segments not found"):
        _reconcile(schema, draft)
