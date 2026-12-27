from pathlib import Path
from types import SimpleNamespace

from open_ectd_validator.v4 import fda_study_data

VALUE_OID = "1.2.3.4"
STUDY_ID = "STUDY-519"


def _message_xml(*, contexts, documents):
    context_xml = "".join(
        f"""
        <component><contextOfUse>
          <id root="{context_id}"/><statusCode code="{status}"/>
          <derivedFrom><documentReference><id root="{document_id}"/></documentReference></derivedFrom>
          <referencedBy><keyword><code code="{STUDY_ID}" codeSystem="{VALUE_OID}"/></keyword></referencedBy>
        </contextOfUse></component>
        """
        for context_id, status, document_id in contexts
    )
    document_xml = "".join(
        f"""
        <component><document><id root="{document_id}"/>
          <title value="{title}"/><text><reference value="{path}"/></text>
        </document></component>
        """
        for document_id, title, path in documents
    )
    return f"""<?xml version="1.0" encoding="UTF-8"?>
    <message><controlActProcess><subject><submissionUnit>
      <id root="unit-519"/>
      {context_xml}
      <componentOf1><sequenceNumber value="1"/><submission><componentOf><application>
        <id root="app-519"/>
        {document_xml}
        <referencedBy><keywordDefinition>
          <code code="ich_keyword_type_8" codeSystem="1.2.3.5"/>
          <statusCode code="active"/><value><item code="{STUDY_ID}" codeSystem="{VALUE_OID}"/></value>
        </keywordDefinition></referencedBy>
      </application></componentOf></submission></componentOf1>
    </submissionUnit></subject></controlActProcess></message>"""


def _package(tmp_path, monkeypatch, *, contexts, documents):
    root = tmp_path / "package"
    sequence = root / "1"
    sequence.mkdir(parents=True)
    (sequence / "submissionunit.xml").write_text(
        _message_xml(contexts=contexts, documents=documents), encoding="utf-8"
    )
    for _document_id, _title, relative_path in documents:
        target = sequence / relative_path
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(b"not parsed by the duplicate-reference check")
    monkeypatch.setattr(
        fda_study_data, "load_ich_cv_package",
        lambda _path: SimpleNamespace(keyword_type_by_oid={}),
    )
    monkeypatch.setattr(
        fda_study_data, "_sender_defined_keyword_types",
        lambda _root, _package: {(STUDY_ID, VALUE_OID): "ich_keyword_type_8"},
    )
    return root


def test_519_reports_duplicate_active_dataset_filename_and_title(tmp_path, monkeypatch):
    root = _package(
        tmp_path,
        monkeypatch,
        contexts=[
            ("cou-a", "active", "doc-a"),
            ("cou-b", "active", "doc-b"),
        ],
        documents=[
            ("doc-a", "Demographic dataset", "m5/study-a/dm.xpt"),
            ("doc-b", "Demographic dataset", "m5/study-b/dm.xpt"),
        ],
    )
    result = fda_study_data.validate_fda_v4_criterion_519(root, "official-ich-cv.zip")
    assert result.status == "not_evaluable"  # current-message scope only; history is not admitted
    assert len(result.findings) == 1
    assert result.findings[0].rule_id == "US-eCTD4-519"
    assert result.findings[0].severity == "WARNING"
    assert "same filename" in result.findings[0].message


def test_519_does_not_duplicate_one_document_referenced_by_two_contexts(tmp_path, monkeypatch):
    root = _package(
        tmp_path,
        monkeypatch,
        contexts=[
            ("cou-a", "active", "doc-a"),
            ("cou-b", "active", "doc-a"),
        ],
        documents=[("doc-a", "Demographic dataset", "m5/study-a/dm.xpt")],
    )
    result = fda_study_data.validate_fda_v4_criterion_519(root, "official-ich-cv.zip")
    assert result.status == "not_evaluable"
    assert result.findings == ()


def test_519_ignores_suspended_contexts(tmp_path, monkeypatch):
    root = _package(
        tmp_path,
        monkeypatch,
        contexts=[
            ("cou-a", "active", "doc-a"),
            ("cou-b", "suspended", "doc-b"),
        ],
        documents=[
            ("doc-a", "Demographic dataset", "m5/study-a/dm.xpt"),
            ("doc-b", "Demographic dataset", "m5/study-b/dm.xpt"),
        ],
    )
    result = fda_study_data.validate_fda_v4_criterion_519(root, "official-ich-cv.zip")
    assert result.status == "not_evaluable"
    assert result.findings == ()


def test_519_requires_official_ich_cv_package(tmp_path):
    result = fda_study_data.validate_fda_v4_criterion_519(tmp_path, None)
    assert result.status == "not_evaluable"
    assert "ICH CV package" in result.detail



def test_519_does_not_duplicate_one_file_with_distinct_document_identifiers(tmp_path, monkeypatch):
    root = _package(
        tmp_path,
        monkeypatch,
        contexts=[
            ("cou-a", "active", "doc-a"),
            ("cou-b", "active", "doc-b"),
        ],
        documents=[
            ("doc-a", "Demographic dataset", "m5/study-a/dm.xpt"),
            ("doc-b", "Demographic dataset", "m5/study-a/dm.xpt"),
        ],
    )
    result = fda_study_data.validate_fda_v4_criterion_519(root, "official-ich-cv.zip")
    assert result.status == "not_evaluable"
    assert result.findings == ()
