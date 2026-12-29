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
    assert result == []


def test_525_recognizes_v3_index(tmp_path):
    sequence = tmp_path / "0001"
    sequence.mkdir()
    (sequence / "index.xml").write_text(
        '<ectd xmlns="urn:ich:ectd"><m1/></ectd>', encoding="utf-8"
    )
    result = validate_fda_v4_criterion_525(tmp_path)
    assert result == []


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
    assert result == []


def test_525_is_executed_through_fda_profile(tmp_path):
    from open_ectd_validator.validator import validate_submission

    (tmp_path / "notes.txt").write_text("ordinary files", encoding="utf-8")
    profile = Path(__file__).resolve().parents[1] / "profiles" / "fda_ectd_4_0.yaml"
    execution_log = []
    findings = validate_submission(
        tmp_path,
        profile_path=profile,
        execution_log=execution_log,
    )
    execution = next(item for item in execution_log if item["rule_id"] == "US-eCTD4-525")
    assert execution["status"] == "executed"
    assert any(item.rule_id == "US-eCTD4-525" for item in findings)
