from pathlib import Path

import pytest

from open_ectd_validator.rule_engine import RuleHandlerOutcome
from open_ectd_validator.validator import (
    validate_fda_v4_criterion_503,
    validate_submission,
)


def _message(sequence_numbers, *, document_sequences=()):
    components = []
    for index, sequence in enumerate(sequence_numbers):
        document = (
            "<component><document><id root='document-1'/></document></component>"
            if index in document_sequences else ""
        )
        components.append(
            f"<componentOf1><sequenceNumber value='{sequence}'/>"
            f"<submission><componentOf><application>{document}</application>"
            "</componentOf></submission></componentOf1>"
        )
    return (
        "<message><submissionUnit>"
        + "".join(components)
        + "</submissionUnit></message>"
    )


def _write_message(root: Path, folder: str, xml: str) -> Path:
    sequence_folder = root / folder
    sequence_folder.mkdir(parents=True)
    message = sequence_folder / "submissionunit.xml"
    message.write_text(xml, encoding="utf-8")
    return message


def test_fda_503_passes_when_primary_sequence_matches_actual_folder_name(tmp_path):
    _write_message(tmp_path, "1", _message(["1"]))

    result = validate_fda_v4_criterion_503(tmp_path)

    assert result == []


def test_fda_503_reports_sequence_folder_mismatch(tmp_path):
    message = _write_message(tmp_path, "1", _message(["2"]))

    result = validate_fda_v4_criterion_503(tmp_path)

    assert len(result) == 1
    assert result[0].rule_id == "US-eCTD4-503"
    assert result[0].severity == "ERROR"
    assert "sequence number '2'" in result[0].message
    assert "folder name '1'" in result[0].message
    assert result[0].path == "1/submissionunit.xml"
    assert "FDA Regional eCTD v4.0 Module 1 IG v1.9" in result[0].source


def test_fda_503_requires_actual_value_without_zero_padding(tmp_path):
    _write_message(tmp_path, "0001", _message(["1"]))

    result = validate_fda_v4_criterion_503(tmp_path)

    assert len(result) == 1
    assert result[0].rule_id == "US-eCTD4-503"
    assert "folder name '0001'" in result[0].message


def test_fda_503_grouped_submission_uses_primary_application_with_documents(tmp_path):
    # The first application is not primary because it contains no documents.
    # The second application contains the submitted document and owns sequence 1.
    _write_message(
        tmp_path,
        "1",
        _message(["2", "1"], document_sequences=(1,)),
    )

    result = validate_fda_v4_criterion_503(tmp_path)

    assert result == []


def test_fda_503_withholds_ambiguous_grouped_submission(tmp_path):
    _write_message(tmp_path, "1", _message(["1", "2"]))

    result = validate_fda_v4_criterion_503(tmp_path)

    assert isinstance(result, RuleHandlerOutcome)
    assert result.status == "not_evaluable"
    assert "exactly one" in result.detail


def test_fda_503_is_not_evaluable_when_message_is_absent(tmp_path):
    result = validate_fda_v4_criterion_503(tmp_path)

    assert isinstance(result, RuleHandlerOutcome)
    assert result.status == "not_evaluable"


def test_fda_503_malformed_xml_is_a_failed_execution_not_a_pass(tmp_path):
    _write_message(tmp_path, "1", "<submissionUnit>")

    with pytest.raises(ValueError, match="Could not inspect US-eCTD4-503"):
        validate_fda_v4_criterion_503(tmp_path)


def test_fda_503_is_wired_through_the_selected_fda_profile(tmp_path):
    _write_message(tmp_path, "1", _message(["2"]))
    profile = Path(__file__).resolve().parents[1] / "profiles" / "fda_ectd_4_0.yaml"
    execution_log = []

    findings = validate_submission(
        tmp_path,
        profile_path=profile,
        execution_log=execution_log,
    )

    execution = next(
        item for item in execution_log if item["rule_id"] == "US-eCTD4-503"
    )
    assert execution["status"] == "executed"
    assert execution["finding_count"] == 1
    assert any(item.rule_id == "US-eCTD4-503" for item in findings)
