from pathlib import Path
from types import SimpleNamespace

from open_ectd_validator.v4 import fda_study_data


KEYWORD_OID = "1.2.3.5"
VALUE_OID = "1.2.3.4"


def _context(context_id, study_id, heading="2.3.S", status="active"):
    return f"""
    <component><contextOfUse>
      <id root="{context_id}"/>
      <code code="{heading}" codeSystem="1.2.3.6"/>
      <statusCode code="{status}"/>
      <referencedBy><keyword><code code="{study_id}" codeSystem="{VALUE_OID}"/></keyword></referencedBy>
    </contextOfUse></component>"""


def _message(*contexts):
    return f"""<?xml version="1.0" encoding="UTF-8"?>
    <message><controlActProcess><subject><submissionUnit>
      <id root="unit-1"/>
      {''.join(contexts)}
      <componentOf1><sequenceNumber value="1"/><submission><componentOf><application>
        <id root="app-1"/>
        <referencedBy><keywordDefinition><code code="ich_keyword_type_8" codeSystem="{KEYWORD_OID}"/>
          <statusCode code="active"/><value><item code="STUDY-001" codeSystem="{VALUE_OID}"/></value>
        </keywordDefinition></referencedBy>
      </application></componentOf></submission></componentOf1>
    </submissionUnit></subject></controlActProcess></message>"""


def _run(tmp_path, monkeypatch, xml, *, cv=True):
    root = tmp_path / "package"
    sequence = root / "1"
    sequence.mkdir(parents=True)
    message = sequence / "submissionunit.xml"
    message.write_text(xml, encoding="utf-8")
    monkeypatch.setattr(
        fda_study_data, "load_ich_cv_package",
        lambda _path: SimpleNamespace(keyword_type_by_oid={}),
    )
    monkeypatch.setattr(
        fda_study_data, "_sender_defined_keyword_types",
        lambda _root, _package: {("STUDY-001", VALUE_OID): "ich_keyword_type_8"},
    )
    return fda_study_data.validate_fda_v4_criterion_555(
        root, "official-ich-cv.zip" if cv else None
    )


def test_555_warns_for_duplicate_study_id_under_same_heading(tmp_path, monkeypatch):
    result = _run(
        tmp_path, monkeypatch,
        _message(_context("cou-1", "STUDY-001"), _context("cou-2", "STUDY-001")),
    )
    assert len(result) == 1
    assert result[0].rule_id == "US-eCTD4-555"
    assert "same eCTD heading" in result[0].message


def test_555_allows_same_study_id_under_different_headings(tmp_path, monkeypatch):
    result = _run(
        tmp_path, monkeypatch,
        _message(
            _context("cou-1", "STUDY-001", "2.3.S"),
            _context("cou-2", "STUDY-001", "5.3.5.1"),
        ),
    )
    assert result == []


def test_555_allows_unique_study_ids_under_same_heading(tmp_path, monkeypatch):
    result = _run(
        tmp_path, monkeypatch,
        _message(_context("cou-1", "STUDY-001")),
    )
    assert result == []


def test_555_ignores_non_active_contexts(tmp_path, monkeypatch):
    result = _run(
        tmp_path, monkeypatch,
        _message(
            _context("cou-1", "STUDY-001", status="active"),
            _context("cou-2", "STUDY-001", status="suspended"),
        ),
    )
    assert result == []


def test_555_requires_ich_cv_package(tmp_path):
    result = fda_study_data.validate_fda_v4_criterion_555(tmp_path, None)
    assert result.status == "not_evaluable"
