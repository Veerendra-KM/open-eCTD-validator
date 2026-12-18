from hashlib import sha256
import re

from open_ectd_validator.v3_legacy_history_bridge import (
    LEGACY_LEAF_REFERENCE_ROOT,
    V3IndexValidationEvidence,
    build_v3_legacy_leaf_history_index,
    resolve_v4_legacy_leaf_reference,
)


def _sequence(root, number, leaves):
    folder = root / number
    folder.mkdir()
    path = folder / "index.xml"
    path.write_text(f"<root>{leaves}</root>", encoding="utf-8")
    for href in re.findall(r'href="([^"]+)"', leaves):
        document = folder / href
        document.parent.mkdir(parents=True, exist_ok=True)
        document.write_bytes(b"fixture document")
    return path


def _evidence(sequence, index_path):
    return V3IndexValidationEvidence(
        sequence_number=sequence,
        index_sha256=sha256(index_path.read_bytes()).hexdigest(),
        schema_or_dtd_id="ICH-ECTD-3.2.2-DTD",
        schema_or_dtd_sha256="a" * 64,
        validator_id="external-validation-tool/1.0",
        evidence_ref=f"validation-reports/{sequence}.json",
    )


def test_resolves_only_a_uniquely_active_leaf_in_same_application(tmp_path):
    index_path = _sequence(
        tmp_path, "0001",
        '<leaf ID="legacy-a" operation="New" href="m3/a.pdf"/>',
    )
    index = build_v3_legacy_leaf_history_index(
        tmp_path,
        application_id="app-123",
        application_association_evidence="reviewed application mapping record A-1",
        index_validation_evidence={"0001": _evidence("0001", index_path)},
    )

    result = resolve_v4_legacy_leaf_reference(
        index, f"{LEGACY_LEAF_REFERENCE_ROOT}#legacy-a",
        application_id="app-123",
    )

    assert index.complete
    assert result.prior_active
    assert result.active_reference.sequence_number == "0001"


def test_refuses_wrong_application_and_incomplete_validation_evidence(tmp_path):
    index_path = _sequence(
        tmp_path, "0001",
        '<leaf ID="legacy-a" operation="New" href="m3/a.pdf"/>',
    )
    index = build_v3_legacy_leaf_history_index(
        tmp_path,
        application_id="app-123",
        application_association_evidence="reviewed application mapping record A-1",
        index_validation_evidence={},
    )

    wrong_app = resolve_v4_legacy_leaf_reference(
        index, f"{LEGACY_LEAF_REFERENCE_ROOT}#legacy-a",
        application_id="app-other",
    )
    unresolved = resolve_v4_legacy_leaf_reference(
        index, f"{LEGACY_LEAF_REFERENCE_ROOT}#legacy-a",
        application_id="app-123",
    )

    assert wrong_app.status == "wrong_application"
    assert unresolved.status == "incomplete_history"
    assert not index.complete


def test_refuses_leaf_that_was_replaced_and_is_no_longer_active(tmp_path):
    first = _sequence(
        tmp_path, "0001",
        '<leaf ID="legacy-a" operation="New" href="m3/a.pdf"/>',
    )
    second = _sequence(
        tmp_path, "0002",
        '<leaf ID="legacy-b" operation="Replace" modified-file="m3/a.pdf" href="m3/b.pdf"/>',
    )
    index = build_v3_legacy_leaf_history_index(
        tmp_path,
        application_id="app-123",
        application_association_evidence="reviewed application mapping record A-1",
        index_validation_evidence={
            "0001": _evidence("0001", first),
            "0002": _evidence("0002", second),
        },
    )

    result = resolve_v4_legacy_leaf_reference(
        index, f"{LEGACY_LEAF_REFERENCE_ROOT}#legacy-a",
        application_id="app-123",
    )

    assert index.complete
    assert result.status == "not_prior_active"


def test_rejects_changed_index_bytes_even_when_validation_record_exists(tmp_path):
    index_path = _sequence(
        tmp_path, "0001",
        '<leaf ID="legacy-a" operation="New" href="m3/a.pdf"/>',
    )
    evidence = _evidence("0001", index_path)
    index_path.write_text("<root/>", encoding="utf-8")
    index = build_v3_legacy_leaf_history_index(
        tmp_path,
        application_id="app-123",
        application_association_evidence="reviewed application mapping record A-1",
        index_validation_evidence={"0001": evidence},
    )

    assert not index.complete
    assert any("source hash mismatch" in issue for issue in index.issues)


def test_rejects_unrecognized_legacy_identifier_namespace(tmp_path):
    index = build_v3_legacy_leaf_history_index(
        tmp_path,
        application_id="app-123",
        application_association_evidence="reviewed application mapping record A-1",
        index_validation_evidence={},
    )

    result = resolve_v4_legacy_leaf_reference(
        index, "urn:other#legacy-a", application_id="app-123"
    )

    assert result.status == "invalid_identifier"
