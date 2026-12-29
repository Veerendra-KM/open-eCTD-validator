from pathlib import Path

from open_ectd_validator.rule_engine import RuleHandlerOutcome
from open_ectd_validator.v4.fda_package_format import validate_fda_v4_criterion_525


def test_525_flags_ordinary_folder_as_not_ectd(tmp_path):
    (tmp_path / "documents").mkdir()
    (tmp_path / "readme.txt").write_text("not a dossier", encoding="utf-8")
    result = validate_fda_v4_criterion_525(tmp_path)
    assert len(result) == 1
    assert result[0].rule_id == "US-eCTD4-525"
    assert result[0].severity == "ERROR"


def test_525_recognizes_v4_submission_unit_message(tmp_path):
    sequence = tmp_path / "0001"
    sequence.mkdir()
    (sequence / "submissionunit.xml").write_text(
        '<controlActProcess xmlns="urn:hl7-org:v3"><subject><submissionUnit/></subject></controlActProcess>',
        encoding="utf-8",
    )
    result = validate_fda_v4_criterion_525(tmp_path)
    assert isinstance(result, RuleHandlerOutcome)
    assert result.status == "not_applicable"
    assert "v4.0" in result.detail


def test_525_recognizes_v3_index(tmp_path):
    sequence = tmp_path / "0001"
    sequence.mkdir()
    (sequence / "index.xml").write_text(
        '<ectd xmlns="urn:ich:ectd"><m1/></ectd>', encoding="utf-8"
    )
    result = validate_fda_v4_criterion_525(tmp_path)
    assert isinstance(result, RuleHandlerOutcome)
    assert result.status == "not_applicable"
    assert "v3.2.2" in result.detail


def test_525_does_not_call_malformed_backbone_non_ectd(tmp_path):
    sequence = tmp_path / "0001"
    sequence.mkdir()
    (sequence / "submissionunit.xml").write_text("<controlActProcess>", encoding="utf-8")
    result = validate_fda_v4_criterion_525(tmp_path)
    assert isinstance(result, RuleHandlerOutcome)
    assert result.status == "not_evaluable"
    assert "malformed" in result.detail


def test_525_does_not_accept_unrelated_xml_named_index(tmp_path):
    sequence = tmp_path / "0001"
    sequence.mkdir()
    (sequence / "index.xml").write_text("<catalogue/>", encoding="utf-8")
    result = validate_fda_v4_criterion_525(tmp_path)
    assert isinstance(result, RuleHandlerOutcome)
    assert result.status == "not_evaluable"
    assert "not recognizable" in result.detail


def test_525_accepts_mixed_supported_forward_compatible_history(tmp_path):
    first = tmp_path / "0001"
    second = tmp_path / "0002"
    first.mkdir()
    second.mkdir()
    (first / "index.xml").write_text("<ectd/>", encoding="utf-8")
    (second / "submissionunit.xml").write_text(
        "<controlActProcess><subject><submissionUnit/></subject></controlActProcess>",
        encoding="utf-8",
    )
    result = validate_fda_v4_criterion_525(tmp_path)
    assert isinstance(result, RuleHandlerOutcome)
    assert result.status == "not_applicable"
    assert "v3.2.2" in result.detail and "v4.0" in result.detail
