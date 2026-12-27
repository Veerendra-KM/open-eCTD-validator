from pathlib import Path
from types import SimpleNamespace
import pandas as pd
import pyreadstat
from open_ectd_validator.v4 import fda_study_data

KEYWORD_OID = "1.2.3.5"
VALUE_OID = "1.2.3.4"
STUDY_ID = "STUDY-001"

def _write_ts(path: Path, *, study_id="STUDY-001", sponsor_reference="SPONSOR-001"):
    path.parent.mkdir(parents=True, exist_ok=True)
    frame = pd.DataFrame({"STUDYID": [study_id, study_id], "TSPARMCD": ["STARTDT", "SPREFID"], "TSVAL": ["2024-01-01", sponsor_reference]})
    pyreadstat.write_xport(frame, str(path), table_name="TS")

def _message_xml(*, study_id=STUDY_ID, reference="m5/datasets/study-001/ts.xpt"):
    return f"""<?xml version="1.0" encoding="UTF-8"?>
    <message><controlActProcess><subject><submissionUnit>
      <id root="unit-1"/>
      <component><contextOfUse><id root="cou-ts"/><statusCode code="active"/>
        <derivedFrom><documentReference><id root="doc-ts"/></documentReference></derivedFrom>
        <referencedBy><keyword><code code="{study_id}" codeSystem="{VALUE_OID}"/></keyword></referencedBy>
      </contextOfUse></component>
      <componentOf1><sequenceNumber value="1"/><submission><componentOf><application>
        <id root="app-1"/>
        <component><document><id root="doc-ts"/><text><reference value="{reference}"/></text></document></component>
        <referencedBy><keywordDefinition><code code="ich_keyword_type_8" codeSystem="{KEYWORD_OID}"/>
          <statusCode code="active"/><value><item code="{study_id}" codeSystem="{VALUE_OID}"/></value>
        </keywordDefinition></referencedBy>
      </application></componentOf></submission></componentOf1>
    </submissionUnit></subject></controlActProcess></message>"""

def _setup_package(tmp_path, monkeypatch, *, study_id="STUDY-001", reference="m5/datasets/study-001/ts.xpt", xpt_study_id="STUDY-001", sponsor_reference="SPONSOR-001"):
    root = tmp_path / "package"
    sequence = root / "1"
    sequence.mkdir(parents=True)
    (sequence / "submissionunit.xml").write_text(_message_xml(study_id=study_id, reference=reference), encoding="utf-8")
    target = sequence / reference
    _write_ts(target, study_id=xpt_study_id, sponsor_reference=sponsor_reference)
    monkeypatch.setattr(fda_study_data, "load_ich_cv_package", lambda _path: SimpleNamespace(keyword_type_by_oid={}))
    monkeypatch.setattr(fda_study_data, "_sender_defined_keyword_types", lambda _root, _package: {(study_id, VALUE_OID): "ich_keyword_type_8"})
    return root, target

def test_554_accepts_exact_studyid_match_in_real_xpt(tmp_path, monkeypatch):
    root, _ = _setup_package(tmp_path, monkeypatch)
    assert fda_study_data.validate_fda_v4_criterion_554(root, "official-ich-cv.zip") == []

def test_554_accepts_exact_sprefid_match_in_tsval(tmp_path, monkeypatch):
    root, _ = _setup_package(tmp_path, monkeypatch, study_id="SPONSOR-001", xpt_study_id="DIFFERENT-STUDY", sponsor_reference="SPONSOR-001")
    assert fda_study_data.validate_fda_v4_criterion_554(root, "official-ich-cv.zip") == []

def test_554_warns_when_study_id_matches_neither_studyid_nor_sprefid(tmp_path, monkeypatch):
    root, target = _setup_package(tmp_path, monkeypatch, study_id="KEYWORD-ID", xpt_study_id="DATASET-ID", sponsor_reference="SPONSOR-ID")
    result = fda_study_data.validate_fda_v4_criterion_554(root, "official-ich-cv.zip")
    assert len(result) == 1
    assert result[0].rule_id == "US-eCTD4-554"
    assert result[0].path == target.relative_to(root).as_posix()

def test_554_does_not_evaluate_when_ich_cv_package_is_missing(tmp_path):
    assert fda_study_data.validate_fda_v4_criterion_554(tmp_path, None).status == "not_evaluable"

def test_554_does_not_treat_missing_ts_xpt_as_a_pass(tmp_path, monkeypatch):
    root = tmp_path / "package"
    sequence = root / "1"
    sequence.mkdir(parents=True)
    (sequence / "submissionunit.xml").write_text(_message_xml(), encoding="utf-8")
    monkeypatch.setattr(fda_study_data, "load_ich_cv_package", lambda _path: SimpleNamespace(keyword_type_by_oid={}))
    monkeypatch.setattr(fda_study_data, "_sender_defined_keyword_types", lambda _root, _package: {(STUDY_ID, VALUE_OID): "ich_keyword_type_8"})
    result = fda_study_data.validate_fda_v4_criterion_554(root, "official-ich-cv.zip")
    assert result.status == "not_evaluable"
    assert "missing" in result.detail

def test_554_rejects_reference_outside_submission_package(tmp_path, monkeypatch):
    root = tmp_path / "package"
    sequence = root / "1"
    sequence.mkdir(parents=True)
    (sequence / "submissionunit.xml").write_text(_message_xml(reference="../../outside/ts.xpt"), encoding="utf-8")
    monkeypatch.setattr(fda_study_data, "load_ich_cv_package", lambda _path: SimpleNamespace(keyword_type_by_oid={}))
    monkeypatch.setattr(fda_study_data, "_sender_defined_keyword_types", lambda _root, _package: {(STUDY_ID, VALUE_OID): "ich_keyword_type_8"})
    result = fda_study_data.validate_fda_v4_criterion_554(root, "official-ich-cv.zip")
    assert result.status == "not_evaluable"
    assert "outside the package" in result.detail
