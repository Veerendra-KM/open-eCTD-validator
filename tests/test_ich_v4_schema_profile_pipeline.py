from pathlib import Path

from open_ectd_validator.validator import validate_submission


def _schema_package(root: Path) -> tuple[Path, Path]:
    (root / "coreschemas").mkdir(parents=True)
    schema_dir = root / "schema"
    schema_dir.mkdir()
    (root / "coreschemas" / "core.xsd").write_text(
        """<xs:schema xmlns:xs="http://www.w3.org/2001/XMLSchema"/>""",
        encoding="utf-8",
    )
    schema_file = schema_dir / "submissionunit.xsd"
    schema_file.write_text(
        """<xs:schema xmlns:xs="http://www.w3.org/2001/XMLSchema">
  <xs:element name="submissionunit" type="xs:string"/>
</xs:schema>""",
        encoding="utf-8",
    )
    return root, schema_file


def _run(tmp_path: Path, xml: str):
    submission = tmp_path / "submission"
    sequence = submission / "0001"
    sequence.mkdir(parents=True)
    (sequence / "submissionunit.xml").write_text(xml, encoding="utf-8")
    schema_root, schema_file = _schema_package(tmp_path / "ich-schema")
    profile = Path(__file__).resolve().parents[1] / "profiles" / "japan_ectd_4_0.yaml"
    execution_log: list[dict[str, str | int]] = []
    findings = validate_submission(
        submission,
        profile_path=profile,
        ich_v4_schema_file=schema_file,
        ich_v4_schema_package_root=schema_root,
        execution_log=execution_log,
    )
    return findings, execution_log


def test_japan_profile_runs_ich_v4_schema_against_every_message(tmp_path: Path):
    findings, execution_log = _run(tmp_path, "<submissionunit/>")
    schema_execution = next(
        item for item in execution_log if item["rule_id"] == "JP-ECTD4-MSG-001"
    )
    assert schema_execution["status"] == "executed"
    assert not [item for item in findings if item.rule_id == "eCTD4-002"]


def test_japan_profile_reports_ich_v4_schema_violation(tmp_path: Path):
    findings, execution_log = _run(tmp_path, "<notSubmissionUnit/>")
    schema_execution = next(
        item for item in execution_log if item["rule_id"] == "JP-ECTD4-MSG-001"
    )
    assert schema_execution["status"] == "executed"
    schema_findings = [item for item in findings if item.rule_id == "eCTD4-002"]
    assert len(schema_findings) == 1
    assert "not valid against the selected ICH RPS schema" in schema_findings[0].message


def test_japan_profile_does_not_claim_schema_pass_without_package(tmp_path: Path):
    submission = tmp_path / "submission"
    sequence = submission / "0001"
    sequence.mkdir(parents=True)
    (sequence / "submissionunit.xml").write_text("<submissionunit/>", encoding="utf-8")
    profile = Path(__file__).resolve().parents[1] / "profiles" / "japan_ectd_4_0.yaml"
    execution_log: list[dict[str, str | int]] = []
    validate_submission(submission, profile_path=profile, execution_log=execution_log)
    schema_execution = next(
        item for item in execution_log if item["rule_id"] == "JP-ECTD4-MSG-001"
    )
    assert schema_execution["status"] == "not_evaluable"
