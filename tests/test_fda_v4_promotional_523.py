import zipfile
from pathlib import Path
from types import SimpleNamespace

from open_ectd_validator.v4 import fda_promotional


FDA_SUBMISSION_TYPE_OID = fda_promotional.FDA_SUBMISSION_TYPE_OID
KEYWORD_TYPE_OID = "1.2.3.4.10"
PROMOTIONAL_DOC_OID = "1.2.3.4.20"
CONTEXT_OID = "1.2.3.4.30"
ISSUE_VALUE_OID = "1.2.3.4.40"


def _genericode(oid, rows):
    body = []
    for code, label in rows:
        body.append(
            f'<Row><Value ColumnRef="code"><SimpleValue>{code}</SimpleValue></Value>'
            f'<Value ColumnRef="description"><SimpleValue>{label}</SimpleValue></Value>'
            f'<Value ColumnRef="status"><SimpleValue>active</SimpleValue></Value></Row>'
        )
    return (
        '<CodeList><Identification><CanonicalVersionUri>urn:oid:' + oid
        + '</CanonicalVersionUri></Identification><SimpleCodeList>'
        + ''.join(body) + '</SimpleCodeList></CodeList>'
    )


def _cv_zip(path):
    with zipfile.ZipFile(path, "w") as archive:
        archive.writestr(
            "USFDA CL20-keyword-definition-type.gc",
            _genericode(KEYWORD_TYPE_OID, [
                ("kw-promotional-doc-type", "promotional-material-doc-type"),
                ("kw-issue-date", "issue-date"),
            ]),
        )
        archive.writestr(
            "USFDA CL21-context-of-use.gc",
            _genericode(CONTEXT_OID, [("cou-material", "1.15.2.1 Material")]),
        )
        archive.writestr(
            "USFDA CL22-promotional-document-type.gc",
            _genericode(PROMOTIONAL_DOC_OID, [("fdapmdt1", "promotional 2253")]),
        )


def _message(path, *, include_issue_date, issue_display_name="20261229"):
    issue_keyword = (
        f'<keyword><code code="issue-date-value" codeSystem="{ISSUE_VALUE_OID}"/></keyword>'
        if include_issue_date else ""
    )
    xml = f'''<?xml version="1.0" encoding="UTF-8"?>
    <message>
      <controlActProcess><subject><submissionUnit>
        <id root="unit-522"/>
        <componentOf1>
          <sequenceNumber value="1"/>
          <submission><code code="promo-submission" codeSystem="{FDA_SUBMISSION_TYPE_OID}"/></submission>
        </componentOf1>
        <component><contextOfUse>
          <id root="cou-promo"/>
          <code code="cou-parent" codeSystem="{CONTEXT_OID}"/>
          <statusCode code="active"/>
          <referencedBy><keyword><code code="fdapmdt1" codeSystem="{PROMOTIONAL_DOC_OID}"/></keyword></referencedBy>
        </contextOfUse></component>
        <component><contextOfUse>
          <id root="cou-material"/>
          <code code="cou-material" codeSystem="{CONTEXT_OID}"/>
          <statusCode code="active"/>
          <referencedBy>{issue_keyword}</referencedBy>
        </contextOfUse></component>
        <componentOf2><application>
          <id root="app-522"/>
          <keywordDefinition>
            <code code="kw-promotional-doc-type" codeSystem="{KEYWORD_TYPE_OID}"/>
            <statusCode code="active"/>
            <value><item code="fdapmdt1" codeSystem="{PROMOTIONAL_DOC_OID}"/></value>
          </keywordDefinition>
          <keywordDefinition>
            <code code="kw-issue-date" codeSystem="{KEYWORD_TYPE_OID}"/>
            <statusCode code="active"/>
            <value><item code="issue-date-value" codeSystem="{ISSUE_VALUE_OID}"><displayName value="{issue_display_name}"/></item></value>
          </keywordDefinition>
        </application></componentOf2>
      </submissionUnit></subject></controlActProcess>
    </message>'''
    path.write_text(xml, encoding="utf-8")
    return path


def _run(tmp_path, monkeypatch, *, include_issue_date, submission_label="Promotional Labeling Advertising", issue_display_name="20261229"):
    package = tmp_path / "fda-cv-v1.2.zip"
    _cv_zip(package)
    message_dir = tmp_path / "1"
    message_dir.mkdir(exist_ok=True)
    message = _message(message_dir / "submissionunit.xml", include_issue_date=include_issue_date, issue_display_name=issue_display_name)
    monkeypatch.setattr(
        fda_promotional,
        "load_fda_cv_applicability",
        lambda _path: SimpleNamespace(
            submission_type_labels={"promo-submission": submission_label}
        ),
    )
    return fda_promotional.validate_fda_v4_criterion_522(tmp_path, package)


def test_522_reports_missing_issue_date_on_promotional_material_context(tmp_path, monkeypatch):
    result = _run(tmp_path, monkeypatch, include_issue_date=False)
    assert result.status == "evaluated", result.detail
    assert len(result.findings) == 1
    assert result.findings[0].rule_id == "US-eCTD4-522"
    assert result.findings[0].severity == "WARNING"


def test_522_accepts_issue_date_keyword_on_promotional_material_context(tmp_path, monkeypatch):
    result = _run(tmp_path, monkeypatch, include_issue_date=True)
    assert result.status == "evaluated"
    assert result.findings == ()


def test_522_skips_non_promotional_submission_type(tmp_path, monkeypatch):
    result = _run(
        tmp_path,
        monkeypatch,
        include_issue_date=False,
        submission_label="Annual Report",
    )
    assert result.status == "not_applicable", result.detail


def test_522_fails_closed_without_fda_cv_package(tmp_path):
    result = fda_promotional.validate_fda_v4_criterion_522(tmp_path, None)
    assert result.status == "not_evaluable"
    assert "FDA Regional CV package" in result.detail


def test_523_accepts_valid_yyyymmdd_issue_date(tmp_path, monkeypatch):
    package = tmp_path / "fda-cv-v1.2.zip"
    _cv_zip(package)
    message_dir = tmp_path / "1"
    message_dir.mkdir(exist_ok=True)
    _message(
        message_dir / "submissionunit.xml",
        include_issue_date=True,
        issue_display_name="20261229",
    )
    monkeypatch.setattr(
        fda_promotional,
        "load_fda_cv_applicability",
        lambda _path: SimpleNamespace(
            submission_type_labels={"promo-submission": "Promotional Labeling Advertising"}
        ),
    )
    result = fda_promotional.validate_fda_v4_criterion_523(tmp_path, package)
    assert result.status == "evaluated", result.detail
    assert result.findings == ()


def test_523_reports_non_yyyymmdd_issue_date(tmp_path, monkeypatch):
    package = tmp_path / "fda-cv-v1.2.zip"
    _cv_zip(package)
    message_dir = tmp_path / "1"
    message_dir.mkdir(exist_ok=True)
    _message(
        message_dir / "submissionunit.xml",
        include_issue_date=True,
        issue_display_name="12/29/2026",
    )
    monkeypatch.setattr(
        fda_promotional,
        "load_fda_cv_applicability",
        lambda _path: SimpleNamespace(
            submission_type_labels={"promo-submission": "Promotional Labeling Advertising"}
        ),
    )
    result = fda_promotional.validate_fda_v4_criterion_523(tmp_path, package)
    assert result.status == "evaluated", result.detail
    assert len(result.findings) == 1
    assert result.findings[0].rule_id == "US-eCTD4-523"


def test_523_rejects_impossible_calendar_date(tmp_path, monkeypatch):
    package = tmp_path / "fda-cv-v1.2.zip"
    _cv_zip(package)
    message_dir = tmp_path / "1"
    message_dir.mkdir(exist_ok=True)
    _message(
        message_dir / "submissionunit.xml",
        include_issue_date=True,
        issue_display_name="20260230",
    )
    monkeypatch.setattr(
        fda_promotional,
        "load_fda_cv_applicability",
        lambda _path: SimpleNamespace(
            submission_type_labels={"promo-submission": "Promotional Labeling Advertising"}
        ),
    )
    result = fda_promotional.validate_fda_v4_criterion_523(tmp_path, package)
    assert result.status == "evaluated", result.detail
    assert len(result.findings) == 1
    assert result.findings[0].rule_id == "US-eCTD4-523"


def test_523_does_not_duplicate_missing_issue_date_finding(tmp_path, monkeypatch):
    package = tmp_path / "fda-cv-v1.2.zip"
    _cv_zip(package)
    message_dir = tmp_path / "1"
    message_dir.mkdir(exist_ok=True)
    _message(message_dir / "submissionunit.xml", include_issue_date=False)
    monkeypatch.setattr(
        fda_promotional,
        "load_fda_cv_applicability",
        lambda _path: SimpleNamespace(
            submission_type_labels={"promo-submission": "Promotional Labeling Advertising"}
        ),
    )
    result = fda_promotional.validate_fda_v4_criterion_523(tmp_path, package)
    assert result.status == "not_evaluable"
    assert result.findings == ()
