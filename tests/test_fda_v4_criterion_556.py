from pathlib import Path

from open_ectd_validator.v4.fda_grouped_submission import validate_fda_v4_criterion_556


def _submission(identifier):
    return f"<submission><id><item root='{identifier}'/></id></submission>"


def _app(documents):
    return f"""
    <componentOf2><application>
      <id root="app-primary"/>
      {documents}
    </application></componentOf2>"""


def _document(doc_id, title, path):
    return f"""
    <document><id root="{doc_id}"/><title value="{title}"/>
      <text><reference value="{path}"/></text>
    </document>"""


def _context(doc_id):
    return f"""
    <component><contextOfUse><id root="cou-{doc_id}"/>
      <derivedFrom><documentReference><id root="{doc_id}"/></documentReference></derivedFrom>
    </contextOfUse></component>"""


def _package(tmp_path, *, documents="", contexts="", submissions=None):
    sequence = tmp_path / "1"
    sequence.mkdir()
    (sequence / "m1").mkdir()
    submissions = submissions or [_submission("sub-1"), _submission("sub-2")]
    xml = f"""<?xml version="1.0"?>
    <message><controlActProcess><subject><submissionUnit>
      <componentOf1>{''.join(submissions)}</componentOf1>
      {_app(documents)}
      {contexts}
    </submissionUnit></subject></controlActProcess></message>"""
    (sequence / "submissionunit.xml").write_text(xml, encoding="utf-8")
    return tmp_path, sequence


def test_556_reports_grouped_submission_without_referenced_documents(tmp_path):
    root, _ = _package(tmp_path)
    result = validate_fda_v4_criterion_556(root)
    assert len(result) == 1
    assert result[0].rule_id == "US-eCTD4-556"
    assert result[0].severity == "ERROR"


def test_556_accepts_referenced_primary_cover_letter(tmp_path):
    root, sequence = _package(
        tmp_path,
        documents=_document("doc-1", "Cover Letter", "m1/cover-letter.pdf"),
        contexts=_context("doc-1"),
    )
    (sequence / "m1" / "cover-letter.pdf").write_bytes(b"%PDF-1.4")
    assert validate_fda_v4_criterion_556(root) == []


def test_556_accepts_referenced_fda_form_356h(tmp_path):
    root, sequence = _package(
        tmp_path,
        documents=_document("doc-2", "FDA Form 356h", "m1/form-356h.pdf"),
        contexts=_context("doc-2"),
    )
    (sequence / "m1" / "form-356h.pdf").write_bytes(b"%PDF-1.4")
    assert validate_fda_v4_criterion_556(root) == []


def test_556_does_not_apply_to_single_submission(tmp_path):
    root, _ = _package(tmp_path, submissions=[_submission("sub-1")])
    result = validate_fda_v4_criterion_556(root)
    assert result.status == "not_applicable"


def test_556_marks_opaque_document_metadata_not_evaluable(tmp_path):
    root, sequence = _package(
        tmp_path,
        documents=_document("doc-3", "Document 1", "m1/doc1.pdf"),
        contexts=_context("doc-3"),
    )
    (sequence / "m1" / "doc1.pdf").write_bytes(b"%PDF-1.4")
    result = validate_fda_v4_criterion_556(root)
    assert result.status == "not_evaluable"
