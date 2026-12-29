import hashlib
import json
from pathlib import Path
from types import SimpleNamespace

from open_ectd_validator.v4 import fda_study_data

VALUE_OID = "1.2.3.4"
STUDY_ID = "STUDY-519"


def _message_xml(*, sequence, contexts, documents):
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
      <id root="unit-519-{sequence}"/>
      {context_xml}
      <componentOf1><sequenceNumber value="{sequence}"/><submission><componentOf><application>
        <id root="app-519"/>
        {document_xml}
        <referencedBy><keywordDefinition>
          <code code="ich_keyword_type_8" codeSystem="1.2.3.5"/>
          <statusCode code="active"/><value><item code="{STUDY_ID}" codeSystem="{VALUE_OID}"/></value>
        </keywordDefinition></referencedBy>
      </application></componentOf></submission></componentOf1>
    </submissionUnit></subject></controlActProcess></message>"""


def _package(tmp_path, monkeypatch, sequences):
    root = tmp_path / "package"
    manifest_entries = []
    for sequence, *,contexts, documents in sequences:
        folder = root / str(sequence)
        folder.mkdir(parents=True)
        xml_path = folder / "submissionunit.xml"
        xml_path.write_text(
            _message_xml(sequence=sequence, contexts=contexts, documents=documents),
            encoding="utf-8",
        )
        for _document_id, _title, relative_path in documents:
            target = folder / relative_path
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(b"not parsed by the duplicate-reference check")
        manifest_entries.append({
            "path": f"{sequence}/submissionunit.xml",
            "sequence_number": sequence,
            "sha256": hashlib.sha256(xml_path.read_bytes()).hexdigest(),
        })
    root.mkdir(exist_ok=True)
    manifest = root / "fda-history-manifest.json"
    manifest.write_text(json.dumps({
        "schema_version": 1,
        "application_id": "app-519",
        "history_complete": True,
        "attested_by": "QA reviewer",
        "attested_at": "2026-12-29T10:00:00+05:30",
        "evidence_reference": "controlled-history-export-519",
        "messages": manifest_entries,
    }), encoding="utf-8")
    monkeypatch.setattr(
        fda_study_data, "load_ich_cv_package",
        lambda _path: SimpleNamespace(keyword_type_by_oid={}),
    )
    monkeypatch.setattr(
        fda_study_data, "_sender_defined_keyword_types",
        lambda _root, _package: {(STUDY_ID, VALUE_OID): "ich_keyword_type_8"},
    )
    return root, manifest


def test_519_reports_duplicate_active_dataset_across_admitted_history(tmp_path, monkeypatch):
    root, manifest = _package(
        tmp_path,
        monkeypatch,
        [
            (1, [
                ("cou-a", "active", "doc-a"),
            ], [
                ("doc-a", "Demographic dataset", "m5/study-a/dm.xpt"),
            ]),
            (2, [
                ("cou-b", "active", "doc-b"),
            ], [
                ("doc-b", "Demographic dataset", "m5/study-b/dm.xpt"),
            ]),
        ],
    )
    result = fda_study_data.validate_fda_v4_criterion_519(
        root, "official-ich-cv.zip", manifest
    )
    assert result.status == "evaluated"
    assert len(result.findings) == 1
    assert result.findings[0].rule_id == "US-eCTD4-519"
    assert result.findings[0].severity == "WARNING"
    assert "same filename" in result.findings[0].message


def test_519_does_not_duplicate_one_document_referenced_by_two_contexts(tmp_path, monkeypatch):
    root, manifest = _package(
        tmp_path,
        monkeypatch,
        [
            (1, [
                ("cou-a", "active", "doc-a"),
                ("cou-b", "active", "doc-a"),
            ], [
                ("doc-a", "Demographic dataset", "m5/study-a/dm.xpt"),
            ]),
        ],
    )
    result = fda_study_data.validate_fda_v4_criterion_519(
        root, "official-ich-cv.zip", manifest
    )
    assert result.status == "evaluated"
    assert result.findings == ()


def test_519_ignores_context_suspended_in_later_sequence(tmp_path, monkeypatch):
    root, manifest = _package(
        tmp_path,
        monkeypatch,
        [
            (1, [
                ("cou-a", "active", "doc-a"),
                ("cou-b", "active", "doc-b"),
            ], [
                ("doc-a", "Demographic dataset", "m5/study-a/dm.xpt"),
                ("doc-b", "Demographic dataset", "m5/study-b/dm.xpt"),
            ]),
            (2, [
                ("cou-b", "suspended", "doc-b"),
            ], [
                ("doc-b", "Demographic dataset", "m5/study-b/dm.xpt"),
            ]),
        ],
    )
    result = fda_study_data.validate_fda_v4_criterion_519(
        root, "official-ich-cv.zip", manifest
    )
    assert result.status == "evaluated"
    assert result.findings == ()


def test_519_requires_admitted_history_manifest(tmp_path, monkeypatch):
    root, _manifest = _package(
        tmp_path,
        monkeypatch,
        [
            (1, [
                ("cou-a", "active", "doc-a"),
            ], [
                ("doc-a", "Demographic dataset", "m5/study-a/dm.xpt"),
            ]),
        ],
    )
    result = fda_study_data.validate_fda_v4_criterion_519(
        root, "official-ich-cv.zip", None
    )
    assert result.status == "not_evaluable"
    assert "history manifest" in result.detail


def test_519_requires_official_ich_cv_package(tmp_path):
    result = fda_study_data.validate_fda_v4_criterion_519(tmp_path, None, None)
    assert result.status == "not_evaluable"
    assert "ICH CV package" in result.detail


def test_519_fails_closed_when_history_manifest_is_incomplete(tmp_path, monkeypatch):
    root, manifest = _package(
        tmp_path,
        monkeypatch,
        [
            (1, [
                ("cou-a", "active", "doc-a"),
            ], [
                ("doc-a", "Demographic dataset", "m5/study-a/dm.xpt"),
            ]),
        ],
    )
    payload = json.loads(manifest.read_text(encoding="utf-8"))
    payload["history_complete"] = False
    manifest.write_text(json.dumps(payload), encoding="utf-8")
    result = fda_study_data.validate_fda_v4_criterion_519(
        root, "official-ich-cv.zip", manifest
    )
    assert result.status == "not_evaluable"
    assert "COMPLETENESS_NOT_ATTESTED" in result.detail
