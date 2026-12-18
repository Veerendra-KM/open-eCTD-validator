from __future__ import annotations

import zipfile
from pathlib import Path

from openpyxl import Workbook

from open_ectd_validator.validator import validate_submission
from open_ectd_validator.rule_engine import RuleHandlerOutcome

from open_ectd_validator.v4.fda_cv_validation import (
    FDA_SUBMISSION_TYPE_OID,
    FDA_APPLICATION_TYPE_OID,
    FDA_SUBMISSION_UNIT_TYPE_OID,
    load_fda_cv_applicability,
    validate_us_ectd4_502,
    validate_us_ectd4_508,
)


def _package(path: Path) -> Path:
    workbook = Workbook()
    ws = workbook.active
    ws.title = "US Submission Type"
    ws.append(["codeSystem Name", "US Submission Type", "Allowable SubmissionUnit values", "Remarks", "Status"])
    ws.append(["Description", "FDA submission type"])
    ws.append(["XPATH", "/submission/code"])
    ws.append(["codeSystem OID", FDA_SUBMISSION_TYPE_OID])
    ws.append(["Code", "Description", "Allowable SubmissionUnit values", "Remarks", "Status"])
    submission_types = [
        ("us_submission_type_1", "Original Application", "Presubmission, Application, Amendment, Resubmission", ""),
        ("us_submission_type_2", "Efficacy Supplement", "Presubmission, Application, Amendment, Resubmission", ""),
        ("us_submission_type_3", "Chemistry Manufacturing Controls Supplement", "Presubmission, Application, Amendment, Resubmission", ""),
        ("us_submission_type_4", "Labeling Supplement", "Presubmission, Application, Amendment, Resubmission", ""),
        ("us_submission_type_5", "Annual Report", "Report, Amendment", "Includes DSUR"),
        ("us_submission_type_6", "Product Correspondence", "Correspondence, Amendment", ""),
        ("us_submission_type_7", "Postmarketing Requirements or Postmarketing Commitments", "Original, Amendment", ""),
        ("us_submission_type_8", "Promotional Labeling Advertising", "Original, Resubmission, Amendment", ""),
        ("us_submission_type_9", "IND Safety Reports", "Report, Amendment", ""),
        ("us_submission_type_10", "Periodic Safety Reports", "Report, Amendment", "Includes PADER, PSUR, PBRER"),
        ("us_submission_type_11", "REMS Supplement", "Application, Amendment, Resubmission", ""),
    ]
    for code, label, allowed, remarks in submission_types:
        ws.append([code, label, allowed, remarks, "Active"])
    from io import BytesIO
    stream = BytesIO()
    workbook.save(stream)
    workbook.close()

    codes = [
        ("us_submission_unit_type_1", "Original"),
        ("us_submission_unit_type_2", "Presubmission"),
        ("us_submission_unit_type_3", "Application"),
        ("us_submission_unit_type_4", "Amendment"),
        ("us_submission_unit_type_5", "Resubmission"),
        ("us_submission_unit_type_6", "Report"),
        ("us_submission_unit_type_7", "Correspondence"),
    ]
    rows = "".join(
        f'<Row><Value ColumnRef="code"><SimpleValue>{code}</SimpleValue></Value>'
        f'<Value ColumnRef="description"><SimpleValue>{label}</SimpleValue></Value>'
        f'<Value ColumnRef="status"><SimpleValue>Active</SimpleValue></Value></Row>'
        for code, label in codes
    )
    genericode = f"""<CodeList xmlns="http://docs.oasis-open.org/codelist/ns/genericode/1.0/">
      <Identification><Version>2</Version><CanonicalVersionUri>{FDA_SUBMISSION_UNIT_TYPE_OID}</CanonicalVersionUri></Identification>
      <SimpleCodeList>{rows}</SimpleCodeList></CodeList>"""
    with zipfile.ZipFile(path, "w") as archive:
        archive.writestr("USFDA_Regional_CV_eCTD_4_v1_7_202608.xlsx", stream.getvalue())
        archive.writestr("USFDA CL13-submission-unit-type.gc2.xml", genericode)
        archive.writestr("USFDA CL10-application-type.gc2.xml", "<CodeList xmlns=\"http://docs.oasis-open.org/codelist/ns/genericode/1.0/\"><Identification><Version>1</Version><CanonicalVersionUri>2.16.840.1.113883.3.989.5.1.2.2.1.1.2</CanonicalVersionUri></Identification><SimpleCodeList><Row><Value ColumnRef=\"code\"><SimpleValue>us_application_type_1</SimpleValue></Value><Value ColumnRef=\"description\"><SimpleValue>NDA</SimpleValue></Value><Value ColumnRef=\"status\"><SimpleValue>active</SimpleValue></Value></Row><Row><Value ColumnRef=\"code\"><SimpleValue>us_application_type_2</SimpleValue></Value><Value ColumnRef=\"description\"><SimpleValue>ANDA</SimpleValue></Value><Value ColumnRef=\"status\"><SimpleValue>active</SimpleValue></Value></Row><Row><Value ColumnRef=\"code\"><SimpleValue>us_application_type_3</SimpleValue></Value><Value ColumnRef=\"description\"><SimpleValue>BLA</SimpleValue></Value><Value ColumnRef=\"status\"><SimpleValue>active</SimpleValue></Value></Row><Row><Value ColumnRef=\"code\"><SimpleValue>us_application_type_4</SimpleValue></Value><Value ColumnRef=\"description\"><SimpleValue>IND</SimpleValue></Value><Value ColumnRef=\"status\"><SimpleValue>active</SimpleValue></Value></Row><Row><Value ColumnRef=\"code\"><SimpleValue>us_application_type_5</SimpleValue></Value><Value ColumnRef=\"description\"><SimpleValue>MF</SimpleValue></Value><Value ColumnRef=\"status\"><SimpleValue>active</SimpleValue></Value></Row><Row><Value ColumnRef=\"code\"><SimpleValue>us_application_type_6</SimpleValue></Value><Value ColumnRef=\"description\"><SimpleValue>EUA</SimpleValue></Value><Value ColumnRef=\"status\"><SimpleValue>active</SimpleValue></Value></Row></SimpleCodeList></CodeList>")
    return path


def _message(unit_type: str, submission_type: str, unit_oid: str = FDA_SUBMISSION_UNIT_TYPE_OID) -> str:
    return f"""<PORP_IN000001UV xmlns="urn:hl7-org:v3">
      <controlActProcess><subject><submissionUnit>
        <code code="{unit_type}" codeSystem="{unit_oid}"/>
        <componentOf1><submission>
          <code code="{submission_type}" codeSystem="{FDA_SUBMISSION_TYPE_OID}"/>
        </submission></componentOf1>
      </submissionUnit></subject></controlActProcess>
    </PORP_IN000001UV>"""


def test_fda_cv_v12_matrix_loads_expected_values(tmp_path: Path):
    package = _package(tmp_path / "cv.zip")
    cv = load_fda_cv_applicability(package)
    assert cv.package_version == "1.2"
    assert cv.workbook_version == "1.7"
    assert len(cv.unit_types) == 7
    assert len(cv.allowed_units_by_submission_type) == 11
    assert cv.allowed_units_by_submission_type["us_submission_type_5"] == {"Report", "Amendment"}
    assert cv.allowed_units_by_submission_type["us_submission_type_7"] == {"Original", "Amendment"}
    assert cv.allowed_units_by_submission_type["us_submission_type_11"] == {"Application", "Amendment", "Resubmission"}


def test_us_ectd4_502_accepts_annual_report_report_unit(tmp_path: Path):
    package = _package(tmp_path / "cv.zip")
    message = tmp_path / "submissionunit.xml"
    message.write_text(_message("us_submission_unit_type_6", "us_submission_type_5"), encoding="utf-8")
    assert validate_us_ectd4_502(message, package) == ()


def test_us_ectd4_502_rejects_annual_report_application_unit(tmp_path: Path):
    package = _package(tmp_path / "cv.zip")
    message = tmp_path / "submissionunit.xml"
    message.write_text(_message("us_submission_unit_type_3", "us_submission_type_5"), encoding="utf-8")
    findings = validate_us_ectd4_502(message, package)
    assert len(findings) == 1
    assert findings[0].rule_id == "US-eCTD4-502"
    assert findings[0].severity == "High Error"
    assert "Annual Report" in findings[0].message
    assert "Application" in findings[0].message


def test_us_ectd4_502_does_not_apply_to_non_fda_unit_oid(tmp_path: Path):
    package = _package(tmp_path / "cv.zip")
    message = tmp_path / "submissionunit.xml"
    message.write_text(
        _message("ich_submission_type_1", "ich_submission_type_1", "2.16.840.1.113883.3.989.2.1.1"),
        encoding="utf-8",
    )
    assert validate_us_ectd4_502(message, package) is None


def test_us_ectd4_502_covers_all_eleven_submission_type_mappings(tmp_path: Path):
    package = _package(tmp_path / "cv.zip")
    cv = load_fda_cv_applicability(package)
    unit_codes = {
        "Original": "us_submission_unit_type_1",
        "Presubmission": "us_submission_unit_type_2",
        "Application": "us_submission_unit_type_3",
        "Amendment": "us_submission_unit_type_4",
        "Resubmission": "us_submission_unit_type_5",
        "Report": "us_submission_unit_type_6",
        "Correspondence": "us_submission_unit_type_7",
    }
    message = tmp_path / "submissionunit.xml"
    for submission_code, allowed_labels in cv.allowed_units_by_submission_type.items():
        for label in allowed_labels:
            message.write_text(
                _message(unit_codes[label], submission_code), encoding="utf-8"
            )
            assert validate_us_ectd4_502(message, package) == (), (
                submission_code, label
            )


def test_us_ectd4_502_rejects_disallowed_unit_for_each_submission_type(tmp_path: Path):
    package = _package(tmp_path / "cv.zip")
    cv = load_fda_cv_applicability(package)
    unit_codes = {
        "Original": "us_submission_unit_type_1",
        "Presubmission": "us_submission_unit_type_2",
        "Application": "us_submission_unit_type_3",
        "Amendment": "us_submission_unit_type_4",
        "Resubmission": "us_submission_unit_type_5",
        "Report": "us_submission_unit_type_6",
        "Correspondence": "us_submission_unit_type_7",
    }
    message = tmp_path / "submissionunit.xml"
    for submission_code, allowed_labels in cv.allowed_units_by_submission_type.items():
        invalid_label = next(label for label in unit_codes if label not in allowed_labels)
        message.write_text(
            _message(unit_codes[invalid_label], submission_code), encoding="utf-8"
        )
        findings = validate_us_ectd4_502(message, package)
        assert len(findings) == 1, (submission_code, invalid_label)
        assert findings[0].rule_id == "US-eCTD4-502"
        assert findings[0].severity == "High Error"


def test_us_ectd4_502_reports_unknown_fda_submission_type_code(tmp_path: Path):
    package = _package(tmp_path / "cv.zip")
    message = tmp_path / "submissionunit.xml"
    message.write_text(
        _message("us_submission_unit_type_6", "us_submission_type_unknown"),
        encoding="utf-8",
    )
    findings = validate_us_ectd4_502(message, package)
    assert len(findings) == 1
    assert "not present in the active CV v1.2 applicability table" in findings[0].message



def test_us_ectd4_502_runs_through_fda_profile_pipeline_when_cv_selected(tmp_path: Path):
    package = _package(tmp_path / "cv.zip")
    submission = tmp_path / "submission"
    sequence = submission / "0000"
    sequence.mkdir(parents=True)
    (sequence / "submissionunit.xml").write_text(
        _message("us_submission_unit_type_3", "us_submission_type_5"),
        encoding="utf-8",
    )
    profile = Path(__file__).parents[1] / "profiles" / "fda_ectd_4_0.yaml"
    executions = []
    findings = validate_submission(
        submission,
        profile_path=profile,
        fda_cv_package_path=package,
        execution_log=executions,
    )
    rule_execution = next(item for item in executions if item["rule_id"] == "US-eCTD4-502")
    assert rule_execution["status"] == "executed"
    assert any(item.rule_id == "US-eCTD4-502" for item in findings)


def _application_message(application_code: str, submission_code: str, app_oid: str = FDA_APPLICATION_TYPE_OID) -> str:
    return f"""<PORP_IN000001UV xmlns="urn:hl7-org:v3"><controlActProcess><subject><submissionUnit>
      <componentOf1><submission><code code="{submission_code}" codeSystem="{FDA_SUBMISSION_TYPE_OID}"/>
        <componentOf><application><code code="{application_code}" codeSystem="{app_oid}"/></application></componentOf>
      </submission></componentOf1>
    </submissionUnit></subject></controlActProcess></PORP_IN000001UV>"""


def test_us_ectd4_508_loads_application_vocabulary_and_tcg_matrix(tmp_path: Path):
    cv = load_fda_cv_applicability(_package(tmp_path / "cv.zip"))
    assert cv.application_type_oid == FDA_APPLICATION_TYPE_OID
    assert len(cv.application_type_labels) == 6
    assert len(cv.allowed_applications_by_submission_type) == 11


def test_us_ectd4_508_accepts_permitted_application_submission_pairs(tmp_path: Path):
    package = _package(tmp_path / "cv.zip")
    cv = load_fda_cv_applicability(package)
    codes_by_label = {label: code for code, label in cv.application_type_labels.items()}
    message = tmp_path / "submissionunit.xml"
    for submission_code, allowed in cv.allowed_applications_by_submission_type.items():
        for label in allowed:
            message.write_text(_application_message(codes_by_label[label], submission_code), encoding="utf-8")
            assert validate_us_ectd4_508(message, package) == (), (submission_code, label)


def test_us_ectd4_508_rejects_disallowed_application_submission_pair(tmp_path: Path):
    package = _package(tmp_path / "cv.zip")
    message = tmp_path / "submissionunit.xml"
    message.write_text(_application_message("us_application_type_4", "us_submission_type_2"), encoding="utf-8")
    result = validate_us_ectd4_508(message, package)
    assert len(result) == 1
    assert result[0].rule_id == "US-eCTD4-508"
    assert result[0].severity == "High Error"
    assert "Efficacy Supplement" in result[0].message
    assert "IND" in result[0].message


def test_us_ectd4_508_fails_closed_for_unknown_application_type(tmp_path: Path):
    package = _package(tmp_path / "cv.zip")
    message = tmp_path / "submissionunit.xml"
    message.write_text(_application_message("us_application_type_unknown", "us_submission_type_2"), encoding="utf-8")
    result = validate_us_ectd4_508(message, package)
    assert isinstance(result, RuleHandlerOutcome)
    assert result.status == "not_evaluable"


def test_us_ectd4_508_profile_executes_with_selected_fda_cv(tmp_path: Path):
    package = _package(tmp_path / "cv.zip")
    root = tmp_path / "submission"
    sequence = root / "0000"
    sequence.mkdir(parents=True)
    (sequence / "submissionunit.xml").write_text(_application_message("us_application_type_4", "us_submission_type_2"), encoding="utf-8")
    profile = Path(__file__).parents[1] / "profiles" / "fda_ectd_4_0.yaml"
    ledger = []
    findings = validate_submission(root, profile_path=profile, fda_cv_package_path=package, execution_log=ledger)
    execution = next(item for item in ledger if item["rule_id"] == "US-eCTD4-508")
    assert execution["status"] == "executed"
    assert any(item.rule_id == "US-eCTD4-508" for item in findings)


def test_us_ectd4_502_profile_reports_missing_cv_as_skipped(tmp_path: Path):
    submission = tmp_path / "submission"
    sequence = submission / "0000"
    sequence.mkdir(parents=True)
    (sequence / "submissionunit.xml").write_text(
        _message("us_submission_unit_type_3", "us_submission_type_5"),
        encoding="utf-8",
    )
    profile = Path(__file__).parents[1] / "profiles" / "fda_ectd_4_0.yaml"
    executions = []
    validate_submission(submission, profile_path=profile, execution_log=executions)
    rule_execution = next(item for item in executions if item["rule_id"] == "US-eCTD4-502")
    assert rule_execution["status"] == "skipped_missing_configuration"



def test_us_ectd4_502_end_to_end_report_contains_high_error_finding(tmp_path: Path):
    from open_ectd_validator.report import (
        build_report, write_csv_report, write_html_report, write_json_report,
    )

    package = _package(tmp_path / "official-shape-cv.zip")
    submission = tmp_path / "submission"
    sequence = submission / "0000"
    sequence.mkdir(parents=True)
    (sequence / "submissionunit.xml").write_text(
        _message("us_submission_unit_type_3", "us_submission_type_5"),
        encoding="utf-8",
    )
    profile = Path(__file__).parents[1] / "profiles" / "fda_ectd_4_0.yaml"
    executions = []
    findings = validate_submission(
        submission, profile_path=profile,
        fda_cv_package_path=package, execution_log=executions,
    )

    rule_execution = next(item for item in executions if item["rule_id"] == "US-eCTD4-502")
    assert rule_execution["status"] == "executed"
    assert rule_execution["finding_count"] == 1
    finding = next(item for item in findings if item.rule_id == "US-eCTD4-502")
    assert finding.severity == "ERROR"
    assert "Annual Report" in finding.message

    report = build_report(findings, submission)
    assert any(item["rule_id"] == "US-eCTD4-502" for item in report["rule_summary"])
    json_path = write_json_report(report, tmp_path / "report.json")
    csv_path = write_csv_report(report, tmp_path / "report.csv")
    html_path = write_html_report(report, tmp_path / "report.html")
    assert "US-eCTD4-502" in json_path.read_text(encoding="utf-8")
    assert "US-eCTD4-502" in csv_path.read_text(encoding="utf-8-sig")
    assert "US-eCTD4-502" in html_path.read_text(encoding="utf-8")


def test_us_ectd4_502_malformed_message_fails_profile_execution_not_passes(tmp_path: Path):
    package = _package(tmp_path / "cv.zip")
    submission = tmp_path / "submission"
    sequence = submission / "0000"
    sequence.mkdir(parents=True)
    (sequence / "submissionunit.xml").write_text(
        "<submissionUnit><broken></submissionUnit>", encoding="utf-8"
    )
    profile = Path(__file__).parents[1] / "profiles" / "fda_ectd_4_0.yaml"
    executions = []
    findings = validate_submission(
        submission, profile_path=profile,
        fda_cv_package_path=package, execution_log=executions,
    )
    rule_execution = next(item for item in executions if item["rule_id"] == "US-eCTD4-502")
    assert rule_execution["status"] == "failed"
    assert any(item.rule_id == "XML-WF-001" for item in findings)
    assert any(item.rule_id == "ENGINE-001" for item in findings)


def test_us_ectd4_502_missing_fda_submission_type_is_high_error(tmp_path: Path):
    package = _package(tmp_path / "cv.zip")
    message = tmp_path / "submissionunit.xml"
    message.write_text(
        f"""<PORP_IN000001UV xmlns="urn:hl7-org:v3">
          <controlActProcess><subject><submissionUnit>
            <code code="us_submission_unit_type_6" codeSystem="{FDA_SUBMISSION_UNIT_TYPE_OID}"/>
          </submissionUnit></subject></controlActProcess>
        </PORP_IN000001UV>""",
        encoding="utf-8",
    )
    findings = validate_us_ectd4_502(message, package)
    assert len(findings) == 1
    assert findings[0].severity == "High Error"
    assert "exactly one fda submission type code" in findings[0].message.lower()


def test_us_ectd4_502_profile_marks_missing_submissionunit_not_evaluable(tmp_path: Path):
    package = _package(tmp_path / "cv.zip")
    submission = tmp_path / "submission"
    submission.mkdir()
    profile = Path(__file__).parents[1] / "profiles" / "fda_ectd_4_0.yaml"
    executions = []
    validate_submission(
        submission, profile_path=profile,
        fda_cv_package_path=package, execution_log=executions,
    )
    item = next(x for x in executions if x["rule_id"] == "US-eCTD4-502")
    assert item["status"] == "not_evaluable"
    assert "No submissionunit.xml" in item["detail"]


def test_us_ectd4_502_profile_marks_non_fda_message_not_applicable(tmp_path: Path):
    package = _package(tmp_path / "cv.zip")
    submission = tmp_path / "submission"
    sequence = submission / "0000"
    sequence.mkdir(parents=True)
    (sequence / "submissionunit.xml").write_text(
        _message("ich_submission_type_1", "ich_submission_type_1", "2.16.840.1.113883.3.989.2.1.1"),
        encoding="utf-8",
    )
    profile = Path(__file__).parents[1] / "profiles" / "fda_ectd_4_0.yaml"
    executions = []
    validate_submission(
        submission, profile_path=profile,
        fda_cv_package_path=package, execution_log=executions,
    )
    item = next(x for x in executions if x["rule_id"] == "US-eCTD4-502")
    assert item["status"] == "not_applicable"
    assert "criterion 502 was not evaluated" in item["detail"]
