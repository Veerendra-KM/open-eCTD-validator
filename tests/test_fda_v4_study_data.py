from __future__ import annotations
from pathlib import Path
import pandas as pd
import pyreadstat
from open_ectd_validator.v4.fda_study_data import validate_fda_v4_criterion_554
from open_ectd_validator.rule_engine import RuleHandlerOutcome

TYPE_OID = "2.16.840.1.113883.3.989.2.2.1.5.2"
STUDY_OID = "2.16.840.1.113883.3.989.2.2.1.5.4"

def _xpt(path: Path, *, studyid=None, sprefid=None):
    frame = pd.DataFrame({
        "STUDYID": studyid if studyid is not None else [None],
        "SPREFID": sprefid if sprefid is not None else [None],
    })
    pyreadstat.write_xport(frame, str(path), table_name="TS")

def _message(study_id="STUDY-001", *, include_context=True, ts_path="m5/study/ts.xpt"):
    context = f"""
      <component><contextOfUse>
        <id root="cou-1"/><statusCode code="active"/>
        <referencedBy><keyword><code code="{study_id}" codeSystem="{STUDY_OID}"/></keyword></referencedBy>
        <derivedFrom><documentReference><id root="doc-ts"/></documentReference></derivedFrom>
      </contextOfUse></component>""" if include_context else ""
    return f"""<message><submissionUnit>{context}
      <componentOf1><submission><componentOf><application>
        <id><item root="app-root" extension="123456"/></id>
        <component><document><id root="doc-ts"/><title value="Trial Summary"/>
          <text><reference value="{ts_path}"/></text>
        </document></component>
        <referencedBy><keywordDefinition>
          <code code="ich_keyword_type_8" codeSystem="{TYPE_OID}"/>
          <value><item code="{study_id}" codeSystem="{STUDY_OID}"/></value>
        </keywordDefinition></referencedBy>
      </application></componentOf></submission></componentOf1>
    </submissionUnit></message>"""

def _package(tmp_path, *, include_context=True):
    sequence = tmp_path / "0001"
    data = sequence / "m5/study"
    data.mkdir(parents=True)
    (sequence / "submissionunit.xml").write_text(_message(include_context=include_context), encoding="utf-8")
    return data / "ts.xpt"

def test_fda_554_accepts_exact_studyid_match(tmp_path):
    xpt = _package(tmp_path)
    _xpt(xpt, studyid=["STUDY-001"])
    assert validate_fda_v4_criterion_554(tmp_path) == []

def test_fda_554_accepts_sprefid_only_match(tmp_path):
    xpt = _package(tmp_path)
    _xpt(xpt, sprefid=["STUDY-001"])
    assert validate_fda_v4_criterion_554(tmp_path) == []

def test_fda_554_reports_exact_mismatch(tmp_path):
    xpt = _package(tmp_path)
    _xpt(xpt, studyid=["study-001"])
    result = validate_fda_v4_criterion_554(tmp_path)
    assert len(result) == 1
    assert result[0].rule_id == "US-eCTD4-554"
    assert result[0].severity == "WARNING"

def test_fda_554_missing_context_link_is_not_evaluable(tmp_path):
    xpt = _package(tmp_path, include_context=False)
    _xpt(xpt, studyid=["STUDY-001"])
    result = validate_fda_v4_criterion_554(tmp_path)
    assert isinstance(result, RuleHandlerOutcome)
    assert result.status == "not_evaluable"

def test_fda_554_unreadable_xpt_is_not_evaluable(tmp_path):
    xpt = _package(tmp_path)
    xpt.write_bytes(b"not an XPORT dataset")
    result = validate_fda_v4_criterion_554(tmp_path)
    assert isinstance(result, RuleHandlerOutcome)
    assert result.status == "not_evaluable"

def test_fda_554_package_without_study_keyword_is_not_applicable(tmp_path):
    sequence = tmp_path / "0001"
    sequence.mkdir()
    (sequence / "submissionunit.xml").write_text("<message><submissionUnit/></message>", encoding="utf-8")
    result = validate_fda_v4_criterion_554(tmp_path)
    assert isinstance(result, RuleHandlerOutcome)
    assert result.status == "not_applicable"
