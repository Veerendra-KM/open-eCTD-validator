import hashlib
import json
import zipfile
from pathlib import Path
from types import SimpleNamespace

from open_ectd_validator.v4 import fda_promotional

FDA_SUBMISSION_TYPE_OID = fda_promotional.FDA_SUBMISSION_TYPE_OID
KEYWORD_TYPE_OID = "1.2.3.4.10"
PROMOTIONAL_DOC_OID = "1.2.3.4.20"
CONTEXT_OID = "1.2.3.4.30"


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
            _genericode(CONTEXT_OID, [
                ("cou-material", "1.15.2.1 Material"),
                ("cou-product-labeling", "1.14.6 Product Labeling"),
            ]),
        )
        archive.writestr(
            "USFDA CL22-promotional-document-type.gc",
            _genericode(PROMOTIONAL_DOC_OID, [("fdapmdt1", "promotional 2253")]),
        )


def _message(sequence, *, with_label, label_path="label.pdf", submission_label="Promotional Labeling Advertising"):
    promo_context = SimpleNamespace(
        status_code="active",
        code_system=CONTEXT_OID,
        code="cou-parent",
        context_of_use_id=f"cou-promo-{sequence}",
        document_reference_id=None,
        keyword_pairs=(("fdapmdt1", PROMOTIONAL_DOC_OID),),
    )
    contexts = [promo_context]
    documents = []
    if with_label:
        contexts.append(SimpleNamespace(
            status_code="active",
            code_system=CONTEXT_OID,
            code="cou-product-labeling",
            context_of_use_id=f"cou-label-{sequence}",
            document_reference_id=f"doc-label-{sequence}",
            keyword_pairs=(),
        ))
        documents.append(SimpleNamespace(
            document_id=f"doc-label-{sequence}",
            file_path=Path(label_path),
        ))
    return SimpleNamespace(
        application_id="app-520",
        submission_unit=SimpleNamespace(
            sequence_number=sequence,
            submissions=[SimpleNamespace(
                code="promo-submission",
                code_system=FDA_SUBMISSION_TYPE_OID,
            )] if "promotional" in submission_label.casefold() else [
                SimpleNamespace(code="annual-report", code_system=FDA_SUBMISSION_TYPE_OID)
            ],
            context_of_use=contexts,
            document_references=documents,
        ),
        keyword_definitions=[
            SimpleNamespace(
                code="kw-promotional-doc-type",
                code_system=KEYWORD_TYPE_OID,
                values=[SimpleNamespace(
                    code="fdapmdt1",
                    code_system=PROMOTIONAL_DOC_OID,
                    display_name="",
                )],
            )
        ],
    )


def _run(tmp_path, monkeypatch, message_specs, *, cv=True, manifest=True):
    root = tmp_path / "application"
    root.mkdir()
    package = tmp_path / "fda-cv-v1.2.zip"
    if cv:
        _cv_zip(package)
    manifest_path = root / "history-manifest.json"
    if manifest:
        manifest_path.write_text("{}", encoding="utf-8")

    parsed = {}
    message_files = []
    sequences = set()
    for sequence, with_label, label_path, submission_label in message_specs:
        folder = root / f"{sequence:04d}"
        folder.mkdir()
        message_path = folder / "submissionunit.xml"
        message_path.write_text("<message/>", encoding="utf-8")
        message_files.append(message_path)
        sequences.add(sequence)
        parsed[message_path.resolve()] = _message(
            sequence,
            with_label=with_label,
            label_path=label_path,
            submission_label=submission_label,
        )
        if with_label and label_path and not label_path.startswith("missing-"):
            (folder / label_path).parent.mkdir(parents=True, exist_ok=True)
            (folder / label_path).write_bytes(b"%PDF-1.7 product labeling test")

    monkeypatch.setattr(
        fda_promotional,
        "load_fda_cv_applicability",
        lambda _path: SimpleNamespace(
            submission_type_labels={"promo-submission": "Promotional Labeling Advertising"}
        ),
    )
    monkeypatch.setattr(
        fda_promotional,
        "admit_fda_v4_history",
        lambda *_args: SimpleNamespace(
            admitted=True,
            message_files=tuple(message_files),
            application_id="app-520",
            sequence_numbers=sequences,
            issues=(),
        ),
    )
    monkeypatch.setattr(
        fda_promotional,
        "parse_v4_message",
        lambda path, **_kwargs: parsed[Path(path).resolve()],
    )
    return fda_promotional.validate_fda_v4_criterion_520(
        root,
        package if cv else None,
        manifest_path if manifest else None,
    )


def test_520_accepts_product_labeling_in_section_1146(tmp_path, monkeypatch):
    result = _run(tmp_path, monkeypatch, [(2, True, "label.pdf", "Promotional Labeling Advertising")])
    assert result.status == "evaluated", result.detail
    assert result.findings == ()
    assert "content currency was not assessed" in result.detail


def test_520_reports_missing_product_labeling_context(tmp_path, monkeypatch):
    result = _run(tmp_path, monkeypatch, [(2, False, "", "Promotional Labeling Advertising")])
    assert result.status == "evaluated", result.detail
    assert len(result.findings) == 1
    assert result.findings[0].rule_id == "US-eCTD4-520"
    assert result.findings[0].severity == "ERROR"


def test_520_uses_latest_promotional_sequence_not_older_label(tmp_path, monkeypatch):
    result = _run(
        tmp_path,
        monkeypatch,
        [
            (1, True, "label.pdf", "Promotional Labeling Advertising"),
            (2, False, "", "Promotional Labeling Advertising"),
        ],
    )
    assert result.status == "evaluated", result.detail
    assert len(result.findings) == 1
    assert "latest promotional 2253" in result.findings[0].message


def test_520_reports_unresolvable_product_labeling_file(tmp_path, monkeypatch):
    result = _run(
        tmp_path,
        monkeypatch,
        [(2, True, "missing-label.pdf", "Promotional Labeling Advertising")],
    )
    assert result.status == "evaluated", result.detail
    assert len(result.findings) == 1
    assert result.findings[0].rule_id == "US-eCTD4-520"


def test_520_requires_admitted_history_manifest(tmp_path, monkeypatch):
    result = _run(
        tmp_path,
        monkeypatch,
        [(2, True, "label.pdf", "Promotional Labeling Advertising")],
        manifest=False,
    )
    assert result.status == "not_evaluable"
    assert "history manifest" in result.detail


def test_520_requires_fda_regional_cv_package(tmp_path, monkeypatch):
    result = _run(
        tmp_path,
        monkeypatch,
        [(2, True, "label.pdf", "Promotional Labeling Advertising")],
        cv=False,
    )
    assert result.status == "not_evaluable"
    assert "FDA Regional CV package" in result.detail


def _baseline_file(root, *, digest, application_id="app-520"):
    baseline = root / "approved-label-baseline.json"
    baseline.write_text(json.dumps({
        "schema_version": 1,
        "application_id": application_id,
        "approved_label_version": "2026.11",
        "approval_date": "2026-11-15",
        "source_reference": "controlled-label-record/APP-520/2026.11",
        "attested_by": "Regulatory Operations",
        "attested_at": "2026-12-29T09:00:00Z",
        "documents": [{"file_name": "label.pdf", "sha256": digest}],
    }), encoding="utf-8")
    return baseline


def test_520_approved_label_baseline_matching_hash_passes(tmp_path, monkeypatch):
    result = _run(tmp_path, monkeypatch, [(2, True, "label.pdf", "Promotional Labeling Advertising")])
    label = tmp_path / "application" / "0002" / "label.pdf"
    baseline = _baseline_file(
        tmp_path / "application",
        digest=hashlib.sha256(label.read_bytes()).hexdigest(),
    )
    result = fda_promotional.validate_fda_v4_criterion_520(
        tmp_path / "application",
        tmp_path / "fda-cv-v1.2.zip",
        tmp_path / "application" / "history-manifest.json",
        baseline,
    )
    assert result.status == "evaluated", result.detail
    assert result.findings == ()
    assert "all SHA-256 values match" in result.detail


def test_520_approved_label_baseline_mismatch_reports_error(tmp_path, monkeypatch):
    _run(tmp_path, monkeypatch, [(2, True, "label.pdf", "Promotional Labeling Advertising")])
    baseline = _baseline_file(tmp_path / "application", digest="0" * 64)
    result = fda_promotional.validate_fda_v4_criterion_520(
        tmp_path / "application",
        tmp_path / "fda-cv-v1.2.zip",
        tmp_path / "application" / "history-manifest.json",
        baseline,
    )
    assert result.status == "evaluated", result.detail
    assert len(result.findings) == 1
    assert result.findings[0].rule_id == "US-eCTD4-520"
    assert "does not match" in result.findings[0].message


def test_520_approved_label_baseline_application_mismatch_is_not_evaluable(tmp_path, monkeypatch):
    _run(tmp_path, monkeypatch, [(2, True, "label.pdf", "Promotional Labeling Advertising")])
    baseline = _baseline_file(tmp_path / "application", digest="0" * 64, application_id="wrong-app")
    result = fda_promotional.validate_fda_v4_criterion_520(
        tmp_path / "application",
        tmp_path / "fda-cv-v1.2.zip",
        tmp_path / "application" / "history-manifest.json",
        baseline,
    )
    assert result.status == "not_evaluable"
    assert "does not match" in result.detail
