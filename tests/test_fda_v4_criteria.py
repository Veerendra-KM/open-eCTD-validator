from pathlib import Path

import pytest

from open_ectd_validator.rule_engine import RuleHandlerOutcome
from open_ectd_validator.validator import (
    validate_fda_v4_criterion_503,
    validate_fda_v4_criterion_504,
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



def _grouped_message(entries):
    """Build grouped FDA Submission entries: (app_root, app_number, sequence)."""
    components = []
    for app_root, app_number, sequence in entries:
        components.append(
            f"<componentOf1><sequenceNumber value='{sequence}'/>"
            "<submission><componentOf><application><id>"
            f"<item root='{app_root}' extension='{app_number}'/>"
            "</id></application></componentOf></submission></componentOf1>"
        )
    return "<message><submissionUnit>" + "".join(components) + "</submissionUnit></message>"


def test_fda_504_flags_different_sequence_numbers_for_same_application(tmp_path):
    _write_message(
        tmp_path,
        "20",
        _grouped_message([
            ("2.16.840.1.113883.3.989.5.1.2.2.1.16.1", "123456", "20"),
            ("2.16.840.1.113883.3.989.5.1.2.2.1.16.1", "123456", "21"),
        ]),
    )

    result = validate_fda_v4_criterion_504(tmp_path)

    assert len(result) == 1
    assert result[0].rule_id == "US-eCTD4-504"
    assert result[0].severity == "ERROR"
    assert "123456" in result[0].message
    assert "20, 21" in result[0].message


def test_fda_504_allows_multiple_regulatory_activities_same_application_same_sequence(tmp_path):
    _write_message(
        tmp_path,
        "20",
        _grouped_message([
            ("2.16.840.1.113883.3.989.5.1.2.2.1.16.1", "123456", "20"),
            ("2.16.840.1.113883.3.989.5.1.2.2.1.16.1", "123456", "20"),
        ]),
    )

    assert validate_fda_v4_criterion_504(tmp_path) == []


def test_fda_504_allows_different_sequence_numbers_for_different_applications(tmp_path):
    _write_message(
        tmp_path,
        "20",
        _grouped_message([
            ("2.16.840.1.113883.3.989.5.1.2.2.1.16.1", "123456", "20"),
            ("2.16.840.1.113883.3.989.5.1.2.2.1.16.1", "654321", "35"),
        ]),
    )

    assert validate_fda_v4_criterion_504(tmp_path) == []


def test_fda_504_distinguishes_same_extension_in_different_fda_centers(tmp_path):
    _write_message(
        tmp_path,
        "20",
        _grouped_message([
            ("2.16.840.1.113883.3.989.5.1.2.2.1.16.1", "123456", "20"),
            ("2.16.840.1.113883.3.989.5.1.2.2.1.16.2", "123456", "35"),
        ]),
    )

    assert validate_fda_v4_criterion_504(tmp_path) == []


def test_fda_504_is_not_evaluable_when_application_number_is_missing(tmp_path):
    xml = (
        "<message><submissionUnit><componentOf1>"
        "<sequenceNumber value='20'/><submission><componentOf><application>"
        "<id><item root='2.16.840.1.113883.3.989.5.1.2.2.1.16.1'/></id>"
        "</application></componentOf></submission></componentOf1>"
        "</submissionUnit></message>"
    )
    _write_message(tmp_path, "20", xml)

    result = validate_fda_v4_criterion_504(tmp_path)

    assert isinstance(result, RuleHandlerOutcome)
    assert result.status == "not_evaluable"
    assert "root and extension" in result.detail


def test_fda_504_is_wired_through_the_selected_fda_profile(tmp_path):
    _write_message(
        tmp_path,
        "20",
        _grouped_message([
            ("2.16.840.1.113883.3.989.5.1.2.2.1.16.1", "123456", "20"),
            ("2.16.840.1.113883.3.989.5.1.2.2.1.16.1", "123456", "21"),
        ]),
    )
    profile = Path(__file__).resolve().parents[1] / "profiles" / "fda_ectd_4_0.yaml"
    execution_log = []

    findings = validate_submission(
        tmp_path,
        profile_path=profile,
        execution_log=execution_log,
    )

    execution = next(
        item for item in execution_log if item["rule_id"] == "US-eCTD4-504"
    )
    assert execution["status"] == "executed"
    assert execution["finding_count"] == 1
    assert any(item.rule_id == "US-eCTD4-504" for item in findings)


def test_fda_504_compares_sequence_number_values_not_xml_lexical_format(tmp_path):
    _write_message(
        tmp_path,
        "20",
        _grouped_message([
            ("2.16.840.1.113883.3.989.5.1.2.2.1.16.1", "123456", "020"),
            ("2.16.840.1.113883.3.989.5.1.2.2.1.16.1", "123456", "20"),
        ]),
    )

    assert validate_fda_v4_criterion_504(tmp_path) == []
