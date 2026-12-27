from pathlib import Path
from types import SimpleNamespace

import pandas as pd
import pyreadstat

from open_ectd_validator.v4 import fda_study_data

STUDY_ID = "STUDY-516"
VALUE_OID = "1.2.3.4"
KEYWORD_OID = "1.2.3.5"
CONTEXT_OID = "1.2.3.6"
DOC_TYPE_OID = "1.2.3.7"


def _package(tmp_path, monkeypatch, *, heading="ich_4.2.3.1", module="m4", start_parameter="STSTDTC", ts_rows=None, include_ts=True, include_dataset=True, report_type=False):
    root = tmp_path / "package"
    sequence = root / "1"
    sequence.mkdir(parents=True)
    ts_reference = f"{module}/datasets/study-516/ts.xpt"
    dataset_reference = f"{module}/datasets/study-516/dm.xpt"
    report_type_keyword = (
        '<keyword><code code="ich_document_type_1" codeSystem="' + DOC_TYPE_OID + '"/></keyword>'
        if report_type else ""
    )
    contexts = f"""
      <component><contextOfUse><id root="cou-report"/>
        <code code="{heading}" codeSystem="{CONTEXT_OID}"/>
        <statusCode code="active"/>
        <derivedFrom><documentReference><id root="doc-report"/></documentReference></derivedFrom>
        <referencedBy><keyword><code code="{STUDY_ID}" codeSystem="{VALUE_OID}"/></keyword>{report_type_keyword}</referencedBy>
      </contextOfUse></component>
    """
    documents = """
      <component><document><id root="doc-report"/><title value="Study report"/>
        <text><reference value="m4/study/report.pdf"/></text></document></component>
    """
    report = sequence / "m4/study/report.pdf"
    report.parent.mkdir(parents=True, exist_ok=True)
    report.write_bytes(b"%PDF-1.4 test")
    if include_dataset:
        contexts += f"""
          <component><contextOfUse><id root="cou-dataset"/>
            <code code="{heading}" codeSystem="{CONTEXT_OID}"/>
            <statusCode code="active"/>
            <derivedFrom><documentReference><id root="doc-dataset"/></documentReference></derivedFrom>
            <referencedBy><keyword><code code="{STUDY_ID}" codeSystem="{VALUE_OID}"/></keyword></referencedBy>
          </contextOfUse></component>
        """
        documents += f"""
          <component><document><id root="doc-dataset"/><title value="Demographic dataset"/>
            <text><reference value="{dataset_reference}"/></text></document></component>
        """
        dataset_path = sequence / dataset_reference
        dataset_path.parent.mkdir(parents=True, exist_ok=True)
        dataset_path.write_bytes(b"dataset placeholder")
    if include_ts:
        contexts += f"""
          <component><contextOfUse><id root="cou-ts"/>
            <code code="{heading}" codeSystem="{CONTEXT_OID}"/>
            <statusCode code="active"/>
            <derivedFrom><documentReference><id root="doc-ts"/></documentReference></derivedFrom>
            <referencedBy><keyword><code code="{STUDY_ID}" codeSystem="{VALUE_OID}"/></keyword></referencedBy>
          </contextOfUse></component>
        """
        documents += f"""
          <component><document><id root="doc-ts"/><title value="Trial Summary"/>
            <text><reference value="{ts_reference}"/></text></document></component>
        """
        ts_path = sequence / ts_reference
        ts_path.parent.mkdir(parents=True, exist_ok=True)
        frame = pd.DataFrame(ts_rows or {
            "STUDYID": [STUDY_ID],
            "TSPARMCD": [start_parameter],
            "TSVAL": ["2024-01-15"],
            "TSVALNF": [""],
        })
        pyreadstat.write_xport(frame, str(ts_path), table_name="TS")

    xml = f"""<?xml version="1.0" encoding="UTF-8"?>
    <message><controlActProcess><subject><submissionUnit>
      <id root="unit-516"/>
      {contexts}
      <componentOf1><sequenceNumber value="1"/><submission><componentOf><application>
        <id root="app-516"/>
        {documents}
        <referencedBy><keywordDefinition>
          <code code="ich_keyword_type_8" codeSystem="{KEYWORD_OID}"/>
          <statusCode code="active"/><value><item code="{STUDY_ID}" codeSystem="{VALUE_OID}"/></value>
        </keywordDefinition></referencedBy>
      </application></componentOf></submission></componentOf1>
    </submissionUnit></subject></controlActProcess></message>"""
    (sequence / "submissionunit.xml").write_text(xml, encoding="utf-8")

    vocabulary = SimpleNamespace(
        vocabulary_id="ich-context-of-use",
        code_system_oid=CONTEXT_OID,
        codes=frozenset({"ich_4.2.3.1", "ich_4.2.3.10", "ich_5.3.1.1"}),
        labels={
            "ich_4.2.3.1": "4.2.3.1 Single dose toxicity",
            "ich_5.3.1.1": "5.3.1.1 Biopharmaceutic studies",
            "ich_4.2.3.10": "4.2.3.10 Other toxicity studies",
        },
    )
    document_type_vocabulary = SimpleNamespace(
        vocabulary_id="ich-document-type",
        code_system_oid=DOC_TYPE_OID,
        codes=frozenset({"ich_document_type_1"}),
        labels={"ich_document_type_1": "pre-clinical study report"},
    )
    ich_package = SimpleNamespace(
        vocabularies=(vocabulary, document_type_vocabulary),
        keyword_type_by_oid={},
    )
    monkeypatch.setattr(fda_study_data, "load_ich_cv_package", lambda _path: ich_package)
    monkeypatch.setattr(
        fda_study_data, "_sender_defined_keyword_types",
        lambda _root, _package: {(STUDY_ID, VALUE_OID): "ich_keyword_type_8"},
    )
    return root


def test_516_accepts_nonclinical_study_start_date(tmp_path, monkeypatch):
    root = _package(tmp_path, monkeypatch, heading="ich_4.2.3.1", start_parameter="STSTDTC")
    result = fda_study_data.validate_fda_v4_criterion_516(root, "official-ich-cv.zip")
    assert result.status == "not_evaluable"  # current-message scope only
    assert result.findings == ()


def test_516_accepts_clinical_study_start_date(tmp_path, monkeypatch):
    root = _package(tmp_path, monkeypatch, heading="ich_5.3.1.1", start_parameter="SSTDTC")
    result = fda_study_data.validate_fda_v4_criterion_516(root, "official-ich-cv.zip", application_type="NDA")
    assert result.status == "not_evaluable"
    assert result.findings == ()


def test_516_requires_module_specific_start_date_parameter(tmp_path, monkeypatch):
    root = _package(tmp_path, monkeypatch, heading="ich_4.2.3.1", start_parameter="SSTDTC")
    result = fda_study_data.validate_fda_v4_criterion_516(root, "official-ich-cv.zip")
    assert result.status == "not_evaluable"
    assert len(result.findings) == 1
    assert result.findings[0].rule_id == "US-eCTD4-516"
    assert result.findings[0].severity == "ERROR"
    assert "STSTDTC" in result.findings[0].message


def test_516_accepts_explicit_na_study_start_date_reason(tmp_path, monkeypatch):
    root = _package(
        tmp_path,
        monkeypatch,
        heading="ich_4.2.3.1",
        ts_rows={
            "STUDYID": [STUDY_ID],
            "TSPARMCD": ["STSTDTC"],
            "TSVAL": [""],
            "TSVALNF": ["NA"],
        },
    )
    result = fda_study_data.validate_fda_v4_criterion_516(root, "official-ich-cv.zip")
    assert result.status == "not_evaluable"
    assert result.findings == ()


def test_516_reports_missing_ts_xpt_for_study(tmp_path, monkeypatch):
    root = _package(tmp_path, monkeypatch, include_ts=False)
    result = fda_study_data.validate_fda_v4_criterion_516(root, "official-ich-cv.zip")
    assert result.status == "not_evaluable"
    assert len(result.findings) == 1
    assert "no active" in result.findings[0].message


def test_516_requires_ich_cv_package(tmp_path):
    result = fda_study_data.validate_fda_v4_criterion_516(tmp_path, None)
    assert result.status == "not_evaluable"
    assert "ICH CV package" in result.detail



def test_516_accepts_start_date_when_study_id_matches_sprefid(tmp_path, monkeypatch):
    root = _package(
        tmp_path,
        monkeypatch,
        heading="ich_4.2.3.1",
        ts_rows={
            "STUDYID": ["ACTUAL-STUDY", "ACTUAL-STUDY"],
            "TSPARMCD": ["SPREFID", "STSTDTC"],
            "TSVAL": [STUDY_ID, "2024-01-15"],
            "TSVALNF": ["", ""],
        },
    )
    result = fda_study_data.validate_fda_v4_criterion_516(root, "official-ich-cv.zip")
    assert result.status == "not_evaluable"
    assert result.findings == ()


def test_516_does_not_match_a_longer_neighboring_heading_number(tmp_path, monkeypatch):
    root = _package(tmp_path, monkeypatch, heading="ich_4.2.3.10", start_parameter="STSTDTC")
    result = fda_study_data.validate_fda_v4_criterion_516(root, "official-ich-cv.zip")
    assert result.status == "not_applicable"
    assert result.findings == ()
    assert "No active Study Id contexts" in result.detail



def test_516_does_not_apply_without_study_report_type_or_non_ts_xpt(tmp_path, monkeypatch):
    root = _package(
        tmp_path, monkeypatch, include_ts=False, include_dataset=False, report_type=False
    )
    result = fda_study_data.validate_fda_v4_criterion_516(root, "official-ich-cv.zip")
    assert result.status == "not_applicable"
    assert result.findings == ()
    assert "No active Study Id contexts" in result.detail


def test_516_applies_to_recognized_study_report_document_type(tmp_path, monkeypatch):
    root = _package(
        tmp_path, monkeypatch, include_ts=False, include_dataset=False, report_type=True
    )
    result = fda_study_data.validate_fda_v4_criterion_516(root, "official-ich-cv.zip")
    assert result.status == "not_evaluable"
    assert len(result.findings) == 1
    assert result.findings[0].rule_id == "US-eCTD4-516"



def test_516_does_not_assume_clinical_report_alone_requires_ts_for_all_dates(tmp_path, monkeypatch):
    root = _package(
        tmp_path,
        monkeypatch,
        heading="ich_5.3.1.1",
        module="m5",
        include_ts=False,
        include_dataset=False,
        report_type=True,
    )
    result = fda_study_data.validate_fda_v4_criterion_516(root, "official-ich-cv.zip")
    assert result.status == "not_evaluable"
    assert result.findings == ()
    assert "application type" in result.detail



def test_516_skips_clinical_commercial_ind_applicability(tmp_path, monkeypatch):
    root = _package(
        tmp_path,
        monkeypatch,
        heading="ich_5.3.1.1",
        module="m5",
        include_ts=False,
    )
    result = fda_study_data.validate_fda_v4_criterion_516(
        root, "official-ich-cv.zip", application_type="Commercial IND"
    )
    assert result.status == "not_applicable"
    assert result.findings == ()


def test_516_requires_ts_for_clinical_nda_when_dataset_is_submitted(tmp_path, monkeypatch):
    root = _package(
        tmp_path,
        monkeypatch,
        heading="ich_5.3.1.1",
        module="m5",
        include_ts=False,
        include_dataset=True,
    )
    result = fda_study_data.validate_fda_v4_criterion_516(
        root, "official-ich-cv.zip", application_type="NDA"
    )
    assert result.status == "not_evaluable"
    assert len(result.findings) == 1
    assert "no active" in result.findings[0].message



def test_516_accepts_iso8601_date_time_value(tmp_path, monkeypatch):
    root = _package(
        tmp_path,
        monkeypatch,
        heading="ich_4.2.3.1",
        ts_rows={
            "STUDYID": [STUDY_ID],
            "TSPARMCD": ["STSTDTC"],
            "TSVAL": ["2024-01-15T13:45:00"],
            "TSVALNF": [""],
        },
    )
    result = fda_study_data.validate_fda_v4_criterion_516(root, "official-ich-cv.zip")
    assert result.status == "not_evaluable"
    assert result.findings == ()


def test_516_rejects_non_iso8601_start_date_value(tmp_path, monkeypatch):
    root = _package(
        tmp_path,
        monkeypatch,
        heading="ich_4.2.3.1",
        ts_rows={
            "STUDYID": [STUDY_ID],
            "TSPARMCD": ["STSTDTC"],
            "TSVAL": ["2024/01/15"],
            "TSVALNF": [""],
        },
    )
    result = fda_study_data.validate_fda_v4_criterion_516(root, "official-ich-cv.zip")
    assert result.status == "not_evaluable"
    assert len(result.findings) == 1
