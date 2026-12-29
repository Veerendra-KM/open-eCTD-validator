import zipfile
from pathlib import Path
from types import SimpleNamespace

from open_ectd_validator.v4 import fda_promotional

FDA_SUBMISSION_TYPE_OID = fda_promotional.FDA_SUBMISSION_TYPE_OID
KEYWORD_TYPE_OID = "1.2.3.4.10"
PROMOTIONAL_DOC_OID = "1.2.3.4.20"
CONTEXT_OID = "1.2.3.4.30"
ISSUE_VALUE_OID = "1.2.3.4.40"
FORM_OID = "1.2.3.4.50"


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
                ("kw-form-type", "form-type"),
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
        archive.writestr(
            "USFDA CL23-form-type.gc",
            _genericode(FORM_OID, [
                ("form-2253", "Form FDA 2253"),
                ("form-356h", "Form FDA 356h"),
            ]),
        )


def _message(path, *, form_code=None, form_oid=FORM_OID, submission_label="Promotional Labeling Advertising"):
    form_keyword = (
        f'<keyword><code code="{form_code}" codeSystem="{form_oid}"/></keyword>'
        if form_code else ""
    )
    xml = f'''<?xml version="1.0" encoding="UTF-8"?>
    <message>
      <controlActProcess><subject><submissionUnit>
        <id root="unit-521"/>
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
          <id root="cou-form"/>
          <code code="cou-form" codeSystem="{CONTEXT_OID}"/>
          <statusCode code="active"/>
          <referencedBy>{form_keyword}</referencedBy>
        </contextOfUse></component>
        <componentOf2><application>
          <id root="app-521"/>
          <keywordDefinition>
            <code code="kw-promotional-doc-type" codeSystem="{KEYWORD_TYPE_OID}"/>
            <statusCode code="active"/>
            <value><item code="fdapmdt1" codeSystem="{PROMOTIONAL_DOC_OID}"/></value>
          </keywordDefinition>
          <keywordDefinition>
            <code code="kw-issue-date" codeSystem="{KEYWORD_TYPE_OID}"/>
            <statusCode code="active"/>
            <value><item code="issue-date-value" codeSystem="{ISSUE_VALUE_OID}"><displayName value="20261229"/></item></value>
          </keywordDefinition>
          <keywordDefinition>
            <code code="kw-form-type" codeSystem="{KEYWORD_TYPE_OID}"/>
            <statusCode code="active"/>
            <value><item code="{form_code or 'form-2253'}" codeSystem="{form_oid}"/></value>
          </keywordDefinition>
        </application></componentOf2>
      </submissionUnit></subject></controlActProcess>
    </message>'''
    path.write_text(xml, encoding="utf-8")
    return path


def _run(tmp_path, monkeypatch, *, form_code, form_oid=FORM_OID, submission_label="Promotional Labeling Advertising"):
    package = tmp_path / "fda-cv-v1.2.zip"
    _cv_zip(package)
    message_dir = tmp_path / "1"
    message_dir.mkdir(exist_ok=True)
    _message(
        message_dir / "submissionunit.xml",
        form_code=form_code,
        form_oid=form_oid,
        submission_label=submission_label,
    )
    monkeypatch.setattr(
        fda_promotional,
        "load_fda_cv_applicability",
        lambda _path: SimpleNamespace(
            submission_type_labels={"promo-submission": submission_label}
        ),
    )
    return fda_promotional.validate_fda_v4_criterion_521(tmp_path, package)


def test_521_accepts_only_form_fda_2253(tmp_path, monkeypatch):
    result = _run(tmp_path, monkeypatch, form_code="form-2253")
    assert result.status == "evaluated", result.detail
    assert result.findings == ()


def test_521_reports_non_2253_fda_form(tmp_path, monkeypatch):
    result = _run(tmp_path, monkeypatch, form_code="form-356h")
    assert result.status == "evaluated", result.detail
    assert len(result.findings) == 1
    assert result.findings[0].rule_id == "US-eCTD4-521"
    assert result.findings[0].severity == "ERROR"


def test_521_reports_wrong_form_type_code_system(tmp_path, monkeypatch):
    result = _run(tmp_path, monkeypatch, form_code="form-2253", form_oid="9.9.9")
    assert result.status == "evaluated", result.detail
    assert len(result.findings) == 1
    assert result.findings[0].rule_id == "US-eCTD4-521"


def test_521_is_not_applicable_when_no_form_type_is_present(tmp_path, monkeypatch):
    result = _run(tmp_path, monkeypatch, form_code=None)
    assert result.status == "not_applicable", result.detail
    assert result.findings == ()


def test_521_is_not_applicable_to_non_promotional_submission(tmp_path, monkeypatch):
    result = _run(
        tmp_path,
        monkeypatch,
        form_code="form-356h",
        submission_label="Annual Report",
    )
    assert result.status == "not_applicable", result.detail
    assert result.findings == ()


def test_521_fails_closed_without_fda_cv_package(tmp_path):
    result = fda_promotional.validate_fda_v4_criterion_521(tmp_path, None)
    assert result.status == "not_evaluable"
    assert "FDA Regional CV package" in result.detail
