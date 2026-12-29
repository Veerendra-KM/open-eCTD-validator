from pathlib import Path

import pytest

from open_ectd_validator.v4.application_history import (
    V4JsonlSnapshotStore,
    build_application_history,
    compare_application_snapshots,
    snapshot_message,
)
from open_ectd_validator.v4.models import (
    V4ContextOfUse, V4DocumentReference, V4Message, V4SubmissionUnit,
)


def _message(sequence, *, message_id=None, application_id="app-1", source=None):
    return V4Message(
        message_id=message_id or f"message-{sequence}",
        application_id=application_id,
        source_xml=source,
        implementation_guide_version="1.7",
        submission_unit=V4SubmissionUnit(
            submission_unit_id=f"unit-{sequence}",
            sequence_number=sequence,
            context_of_use=(V4ContextOfUse(
                context_of_use_id=f"cou-{sequence}",
                document_reference_id=f"doc-{sequence}",
                code="ich_2.5",
                code_system="example",
            ),),
            document_references=(V4DocumentReference(document_id=f"doc-{sequence}"),),
        ),
    )


def test_history_sorts_messages_numerically_and_is_complete():
    history = build_application_history([_message(2), _message(1)])
    assert history.sequence_numbers == (1, 2)
    assert history.complete
    assert history.issues == ()


def test_history_marks_sequence_gap_incomplete():
    history = build_application_history([_message(1), _message(3)])
    assert not history.complete
    assert any(issue.code == "SEQUENCE_GAP" and issue.sequence_number == 2 for issue in history.issues)


def test_history_marks_missing_and_duplicate_sequence_incomplete():
    history = build_application_history([_message(None, message_id="missing"), _message(1), _message(1, message_id="duplicate")])
    codes = {issue.code for issue in history.issues}
    assert {"MISSING_SEQUENCE_NUMBER", "DUPLICATE_SEQUENCE_NUMBER"} <= codes
    assert not history.complete


def test_history_rejects_mixed_application_ids():
    with pytest.raises(ValueError, match="one non-empty application"):
        build_application_history([_message(1), _message(2, application_id="app-2")])


def test_snapshot_source_and_normalized_fingerprints_are_recorded(tmp_path: Path):
    source = tmp_path / "message.xml"
    source.write_text("<message/>", encoding="utf-8")
    snapshot = snapshot_message(_message(1, source=source))
    assert snapshot.provenance.source_sha256
    assert len(snapshot.provenance.source_sha256) == 64
    assert len(snapshot.provenance.normalized_sha256) == 64
    assert snapshot.provenance.contract_version == "1.0"


def test_jsonl_store_is_append_only_and_round_trips(tmp_path: Path):
    store = V4JsonlSnapshotStore(tmp_path / "history" / "app.jsonl")
    snapshot = snapshot_message(_message(1))
    store.append(snapshot)
    assert store.read_all() == (snapshot,)
    with pytest.raises(ValueError, match="already exists"):
        store.append(snapshot)


def test_jsonl_store_rejects_conflicting_snapshot_for_same_identity(tmp_path: Path):
    store = V4JsonlSnapshotStore(tmp_path / "history.jsonl")
    store.append(snapshot_message(_message(1)))
    changed = _message(1)
    changed = V4Message(
        message_id=changed.message_id,
        application_id=changed.application_id,
        submission_unit=V4SubmissionUnit(
            submission_unit_id="unit-1", sequence_number=1,
            context_of_use=(V4ContextOfUse(
                context_of_use_id="cou-1", document_reference_id="doc-other",
                code="ich_2.5", code_system="example",
            ),),
        ),
    )
    with pytest.raises(ValueError, match="Conflicting snapshot"):
        store.append(snapshot_message(changed))



def test_jsonl_store_batch_append_skips_identical_records_and_appends_new_ones(tmp_path: Path):
    store = V4JsonlSnapshotStore(tmp_path / "history.jsonl")
    first = snapshot_message(_message(1))
    second = snapshot_message(_message(2))
    third = snapshot_message(_message(3))

    assert store.append_many((first, second)) == (first, second)
    assert store.append_many((first, third)) == (third,)
    assert store.read_all() == (first, second, third)


def test_jsonl_store_batch_conflict_is_rejected_before_any_batch_write(tmp_path: Path):
    store = V4JsonlSnapshotStore(tmp_path / "history.jsonl")
    first = snapshot_message(_message(1))
    store.append(first)

    changed = V4Message(
        message_id="message-2",
        application_id="app-1",
        implementation_guide_version="1.7",
        submission_unit=V4SubmissionUnit(
            submission_unit_id="unit-2",
            sequence_number=2,
            context_of_use=(V4ContextOfUse(
                context_of_use_id="cou-changed",
                document_reference_id="doc-changed",
                code="ich_2.5",
                code_system="example",
            ),),
        ),
    )
    conflicting = V4Message(
        message_id="message-1",
        application_id="app-1",
        implementation_guide_version="1.7",
        submission_unit=V4SubmissionUnit(
            submission_unit_id="unit-1",
            sequence_number=1,
            context_of_use=(V4ContextOfUse(
                context_of_use_id="cou-conflict",
                document_reference_id="doc-conflict",
                code="ich_2.5",
                code_system="example",
            ),),
        ),
    )

    with pytest.raises(ValueError, match="Conflicting snapshot"):
        store.append_many((snapshot_message(changed), snapshot_message(conflicting)))
    assert store.read_all() == (first,)


def test_jsonl_store_batch_rejects_conflicting_duplicate_inside_batch(tmp_path: Path):
    store = V4JsonlSnapshotStore(tmp_path / "history.jsonl")
    original = snapshot_message(_message(1))
    changed_message = V4Message(
        message_id=original.message_id,
        application_id=original.application_id,
        implementation_guide_version="1.7",
        submission_unit=V4SubmissionUnit(
            submission_unit_id=original.submission_unit_id,
            sequence_number=1,
            context_of_use=(V4ContextOfUse(
                context_of_use_id="different-context",
                document_reference_id="different-document",
                code="ich_2.5",
                code_system="example",
            ),),
        ),
    )

    with pytest.raises(ValueError, match="Conflicting snapshot"):
        store.append_many((original, snapshot_message(changed_message)))
    assert store.read_all() == ()


def test_store_read_rejects_normalized_payload_fingerprint_tampering(tmp_path: Path):
    store = V4JsonlSnapshotStore(tmp_path / "history.jsonl")
    snapshot = snapshot_message(_message(1))
    store.path.parent.mkdir(parents=True, exist_ok=True)
    from dataclasses import asdict
    import json

    payload = asdict(snapshot)
    payload["normalized_payload"] = payload["normalized_payload"].replace('"message_id":"message-1"', '"message_id":"tampered"')
    store.path.write_text(json.dumps(payload) + "\n", encoding="utf-8")

    with pytest.raises(ValueError, match="fingerprint does not match"):
        store.read_all()


def test_store_comparison_reports_matches_discovered_only_and_stored_only():
    discovered_first = snapshot_message(_message(1))
    discovered_second = snapshot_message(_message(2))
    stored_first = snapshot_message(_message(1))
    stored_third = snapshot_message(_message(3))

    comparison, = compare_application_snapshots(
        (discovered_first, discovered_second),
        (stored_first, stored_third),
    )

    assert comparison.application_id == "app-1"
    assert comparison.matched_count == 1
    assert {issue.code for issue in comparison.issues} == {
        "DISCOVERED_NOT_STORED", "STORED_NOT_IN_DISCOVERY",
    }


def test_store_comparison_reports_changed_content_as_conflict():
    discovered = snapshot_message(_message(1))
    changed_message = V4Message(
        message_id="message-1",
        application_id="app-1",
        implementation_guide_version="1.7",
        submission_unit=V4SubmissionUnit(
            submission_unit_id="unit-1",
            sequence_number=1,
            context_of_use=(V4ContextOfUse(
                context_of_use_id="changed-context",
                document_reference_id="changed-document",
                code="ich_2.5",
                code_system="example",
            ),),
        ),
    )
    stored = snapshot_message(changed_message)

    comparison, = compare_application_snapshots((discovered,), (stored,))

    assert comparison.matched_count == 0
    assert [issue.code for issue in comparison.issues] == ["SNAPSHOT_CONFLICT"]


def test_store_comparison_reports_duplicate_discovered_identity():
    snapshot = snapshot_message(_message(1))
    comparison, = compare_application_snapshots((snapshot, snapshot), ())
    assert {issue.code for issue in comparison.issues} == {
        "DUPLICATE_DISCOVERED_SNAPSHOT_IDENTITY",
        "DISCOVERED_NOT_STORED",
    }


def test_source_fingerprint_change_is_a_snapshot_conflict_even_when_normalized_model_is_same(tmp_path: Path):
    source = tmp_path / "submissionunit.xml"
    source.write_text("<message>first</message>", encoding="utf-8")
    original = snapshot_message(_message(1, source=source))
    source.write_text("<message>second</message>", encoding="utf-8")
    changed_source = snapshot_message(_message(1, source=source))

    assert original.provenance.normalized_sha256 == changed_source.provenance.normalized_sha256
    assert original.provenance.source_sha256 != changed_source.provenance.source_sha256

    comparison, = compare_application_snapshots((changed_source,), (original,))
    assert [issue.code for issue in comparison.issues] == ["SNAPSHOT_CONFLICT"]

    store = V4JsonlSnapshotStore(tmp_path / "history.jsonl")
    store.append(original)
    with pytest.raises(ValueError, match="Conflicting snapshot"):
        store.append_many((changed_source,))


def test_imported_history_baseline_requires_explicit_scope_evidence():
    with pytest.raises(ValueError, match="requires a non-empty scope evidence reference"):
        build_application_history(
            [_message(5), _message(6)],
            baseline_start_sequence=5,
        )


def test_imported_history_baseline_can_start_above_one_with_evidence():
    history = build_application_history(
        [_message(6), _message(5)],
        baseline_start_sequence=5,
        baseline_evidence="reviewed-import:case-2026-014",
    )

    assert history.sequence_numbers == (5, 6)
    assert history.complete
    assert history.issues == ()


def test_imported_history_baseline_still_detects_internal_gaps():
    history = build_application_history(
        [_message(5), _message(7)],
        baseline_start_sequence=5,
        baseline_evidence="reviewed-import:case-2026-015",
    )

    assert not history.complete
    assert any(
        issue.code == "SEQUENCE_GAP" and issue.sequence_number == 6
        for issue in history.issues
    )


def test_imported_history_baseline_rejects_start_mismatch():
    history = build_application_history(
        [_message(6), _message(7)],
        baseline_start_sequence=5,
        baseline_evidence="reviewed-import:case-2026-016",
    )

    assert not history.complete
    assert any(issue.code == "BASELINE_START_MISMATCH" for issue in history.issues)


def test_imported_history_baseline_is_retained_on_history_result():
    history = build_application_history(
        [_message(5), _message(6)],
        baseline_start_sequence=5,
        baseline_evidence="reviewed-import:case-2026-017",
    )

    assert history.baseline is not None
    assert history.baseline.start_sequence == 5
    assert history.baseline.evidence_reference == "reviewed-import:case-2026-017"


def test_unscoped_history_has_no_imported_baseline_metadata():
    history = build_application_history([_message(1), _message(2)])
    assert history.baseline is None


def test_imported_baseline_marks_operator_declared_completeness_basis_only():
    history = build_application_history(
        [_message(5), _message(6)],
        baseline_start_sequence=5,
        baseline_evidence="reviewed-import:case-2026-017",
    )

    assert history.complete
    assert history.completeness_basis == "operator_declared_imported_baseline"
    assert history.authority_completeness_verified is False


def test_sequence_one_history_does_not_claim_authority_completeness():
    history = build_application_history([_message(1), _message(2)])

    assert history.complete
    assert history.completeness_basis == "observed_from_sequence_one"
    assert history.authority_completeness_verified is False
