from __future__ import annotations

import os
from pathlib import Path

import pytest

from open_ectd_validator.report import (
    build_report,
    write_csv_report,
    write_html_report,
    write_json_report,
)
from open_ectd_validator.validator import validate_submission
from open_ectd_validator.v4.fda_cv_validation import (
    FDA_SUBMISSION_TYPE_OID,
    FDA_APPLICATION_TYPE_OID,
    FDA_SUBMISSION_UNIT_TYPE_OID,
    load_fda_cv_applicability,
    validate_us_ectd4_502,
    validate_us_ectd4_508,
)

PACKAGE_ENV = "FDA_CV_PACKAGE_V1_2"
PACKAGE_PATH = os.environ.get(PACKAGE_ENV)
pytestmark = pytest.mark.skipif(
    not PACKAGE_PATH or not Path(PACKAGE_PATH).is_file(),
    reason=f"Set {PACKAGE_ENV} to the official FDA Regional CV v1.2 ZIP to run this integration test.",
)

UNIT_CODES = {
    "Original": "us_submission_unit_type_1",
    "Presubmission": "us_submission_unit_type_2",
    "Application": "us_submission_unit_type_3",
    "Amendment": "us_submission_unit_type_4",
    "Resubmission": "us_submission_unit_type_5",
    "Report": "us_submission_unit_type_6",
    "Correspondence": "us_submission_unit_type_7",
}


def _message(unit_code: str, submission_code: str) -> str:
    return f'''<PORP_IN000001UV xmlns="urn:hl7-org:v3">
      <controlActProcess><subject><submissionUnit>
        <code code="{unit_code}" codeSystem="{FDA_SUBMISSION_UNIT_TYPE_OID}"/>
        <componentOf1><submission>
          <code code="{submission_code}" codeSystem="{FDA_SUBMISSION_TYPE_OID}"/>
        </submission></componentOf1>
      </submissionUnit></subject></controlActProcess>
    </PORP_IN000001UV>'''


def _run_application(root: Path, package: Path):
    profile = Path(__file__).parents[2] / "profiles" / "fda_ectd_4_0.yaml"
    execution_log = []
    findings = validate_submission(
        root,
        profile_path=profile,
        fda_cv_package_path=package,
        execution_log=execution_log,
    )
    return findings, execution_log


def test_official_fda_cv_v12_full_502_application_integration(tmp_path: Path):
    package = Path(PACKAGE_PATH)
    cv = load_fda_cv_applicability(package)

    # Fail closed if the official package changes or is incomplete.
    assert cv.package_version == "1.2"
    assert cv.workbook_version == "1.7"
    assert len(cv.unit_types) == 7
    assert len(cv.allowed_units_by_submission_type) == 11

    # Exercise every allowed and disallowed pair using the official matrix.
    permitted = 0
    prohibited = 0
    for submission_code, allowed_labels in cv.allowed_units_by_submission_type.items():
        for label, unit_code in UNIT_CODES.items():
            message = tmp_path / "matrix-submissionunit.xml"
            message.write_text(_message(unit_code, submission_code), encoding="utf-8")
            result = validate_us_ectd4_502(message, package)
            if label in allowed_labels:
                assert result == (), (submission_code, label, result)
                permitted += 1
            else:
                assert len(result) == 1, (submission_code, label, result)
                assert result[0].rule_id == "US-eCTD4-502"
                assert result[0].severity == "High Error"
                prohibited += 1
    assert permitted > 0
    assert prohibited > 0

    # Full application pipeline: one allowed case must execute with no 502 finding.
    valid_root = tmp_path / "valid-submission"
    valid_sequence = valid_root / "0000"
    valid_sequence.mkdir(parents=True)
    (valid_sequence / "submissionunit.xml").write_text(
        _message(UNIT_CODES["Report"], "us_submission_type_5"), encoding="utf-8"
    )
    valid_findings, valid_ledger = _run_application(valid_root, package)
    valid_execution = next(x for x in valid_ledger if x["rule_id"] == "US-eCTD4-502")
    assert valid_execution["status"] == "executed"
    assert valid_execution["finding_count"] == 0
    assert not any(x.rule_id == "US-eCTD4-502" for x in valid_findings)

    # Full application pipeline: prohibited case must surface as a High Error finding.
    invalid_root = tmp_path / "invalid-submission"
    invalid_sequence = invalid_root / "0000"
    invalid_sequence.mkdir(parents=True)
    (invalid_sequence / "submissionunit.xml").write_text(
        _message(UNIT_CODES["Application"], "us_submission_type_5"), encoding="utf-8"
    )
    invalid_findings, invalid_ledger = _run_application(invalid_root, package)
    invalid_execution = next(x for x in invalid_ledger if x["rule_id"] == "US-eCTD4-502")
    assert invalid_execution["status"] == "executed"
    assert invalid_execution["finding_count"] == 1
    finding = next(x for x in invalid_findings if x.rule_id == "US-eCTD4-502")
    assert finding.severity == "ERROR"
    assert "Annual Report" in finding.message

    # Verify all three report formats contain the real-package finding.
    report = build_report(invalid_findings, invalid_root)
    report["profile_execution"] = {
        "profile_id": "FDA-ECTD-4.0",
        "executions": invalid_ledger,
    }
    json_path = write_json_report(report, tmp_path / "official-cv-report.json")
    csv_path = write_csv_report(report, tmp_path / "official-cv-report.csv")
    html_path = write_html_report(report, tmp_path / "official-cv-report.html")
    assert "US-eCTD4-502" in json_path.read_text(encoding="utf-8")
    assert "US-eCTD4-502" in csv_path.read_text(encoding="utf-8-sig")
    assert "US-eCTD4-502" in html_path.read_text(encoding="utf-8")
    assert "executed" in json_path.read_text(encoding="utf-8").lower()

def _application_message(application_code: str, submission_code: str, app_oid: str) -> str:
    return f'''<PORP_IN000001UV xmlns="urn:hl7-org:v3">
      <controlActProcess><subject><submissionUnit>
        <componentOf1><submission>
          <code code="{submission_code}" codeSystem="{FDA_SUBMISSION_TYPE_OID}"/>
          <componentOf><application><code code="{application_code}" codeSystem="{app_oid}"/></application></componentOf>
        </submission></componentOf1>
      </submissionUnit></subject></controlActProcess>
    </PORP_IN000001UV>'''


def test_official_fda_cv_v12_us_ectd4_508_application_submission_compatibility(tmp_path: Path):
    package = Path(PACKAGE_PATH)
    cv = load_fda_cv_applicability(package)
    assert cv.application_type_oid
    assert len(cv.application_type_labels) >= 6
    assert len(cv.allowed_applications_by_submission_type) == 11

    code_by_label = {label: code for code, label in cv.application_type_labels.items()}
    permitted = prohibited = 0
    message = tmp_path / "submissionunit.xml"
    for submission_code, allowed in cv.allowed_applications_by_submission_type.items():
        for app_label, app_code in code_by_label.items():
            message.write_text(_application_message(app_code, submission_code, cv.application_type_oid), encoding="utf-8")
            result = validate_us_ectd4_508(message, package)
            if app_label in allowed:
                assert result == (), (submission_code, app_label, result)
                permitted += 1
            else:
                assert len(result) == 1, (submission_code, app_label, result)
                assert result[0].rule_id == "US-eCTD4-508"
                assert result[0].severity == "High Error"
                prohibited += 1
    assert permitted > 0 and prohibited > 0

    valid_root = tmp_path / "valid-508"
    valid_seq = valid_root / "0000"
    valid_seq.mkdir(parents=True)
    first_submission = next(iter(cv.allowed_applications_by_submission_type))
    allowed_label = next(iter(cv.allowed_applications_by_submission_type[first_submission]))
    (valid_seq / "submissionunit.xml").write_text(
        _application_message(code_by_label[allowed_label], first_submission, cv.application_type_oid),
        encoding="utf-8",
    )
    findings, ledger = _run_application(valid_root, package)
    execution = next(item for item in ledger if item["rule_id"] == "US-eCTD4-508")
    assert execution["status"] == "executed"
    assert execution["finding_count"] == 0
    assert not any(item.rule_id == "US-eCTD4-508" for item in findings)

