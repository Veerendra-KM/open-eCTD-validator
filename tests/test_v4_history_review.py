import json

import pytest

from open_ectd_validator.v4.application_history import snapshot_message
from open_ectd_validator.v4.models import V4ContextOfUse, V4Message, V4SubmissionUnit
from open_ectd_validator.v4.history_review import (
    V4HistoryReviewDecisionStore,
    create_review_decision,
)

def _message(sequence):
    return V4Message(
        message_id=f"message-{sequence}",
        application_id="app-1",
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
        ),
    )


def _decision(discovered, stored=None, previous=None, *, reviewer="Reviewer A", rationale="Compared source and normalized fingerprints."):
    return create_review_decision(
        reviewer=reviewer,
        rationale=rationale,
        decision="prefer_discovered",
        application_id=discovered.application_id,
        sequence_number=discovered.sequence_number,
        message_id=discovered.message_id,
        submission_unit_id=discovered.submission_unit_id,
        discovered=discovered,
        stored=stored,
        previous_record_sha256=previous,
        recorded_at="2026-12-17T10:00:00+00:00",
    )


def test_reviewer_decision_log_appends_hash_chained_records_without_mutating_snapshots(tmp_path):
    discovered = snapshot_message(_message(1))
    stored = snapshot_message(_message(1))
    original_payload = discovered.normalized_payload
    store = V4HistoryReviewDecisionStore(tmp_path / "review-decisions.jsonl")

    first = _decision(discovered, stored)
    store.append(first)
    second = create_review_decision(
        reviewer="Reviewer B",
        rationale="Second reviewer defers pending source package confirmation.",
        decision="defer_unresolved",
        application_id=discovered.application_id,
        sequence_number=discovered.sequence_number,
        message_id=discovered.message_id,
        submission_unit_id=discovered.submission_unit_id,
        discovered=discovered,
        stored=stored,
        previous_record_sha256=first.decision_sha256,
        recorded_at="2026-12-17T11:00:00+00:00",
    )
    store.append(second)

    loaded = store.read_all()
    assert loaded == (first, second)
    assert second.previous_record_sha256 == first.decision_sha256
    assert discovered.normalized_payload == original_payload


def test_reviewer_decision_requires_reviewer_and_rationale():
    snapshot = snapshot_message(_message(1))
    with pytest.raises(ValueError, match="Reviewer identity is required"):
        _decision(snapshot, reviewer=" ")
    with pytest.raises(ValueError, match="written rationale is required"):
        _decision(snapshot, rationale=" ")


def test_reviewer_decision_rejects_snapshot_identity_mismatch():
    discovered = snapshot_message(_message(1))
    stored = snapshot_message(_message(2))
    with pytest.raises(ValueError, match="identity does not match"):
        create_review_decision(
            reviewer="Reviewer A",
            rationale="Test mismatch",
            decision="retain_stored",
            application_id=discovered.application_id,
            sequence_number=discovered.sequence_number,
            message_id=discovered.message_id,
            submission_unit_id=discovered.submission_unit_id,
            discovered=discovered,
            stored=stored,
            previous_record_sha256=None,
        )


def test_reviewer_decision_log_detects_tampering_and_chain_break(tmp_path):
    snapshot = snapshot_message(_message(1))
    path = tmp_path / "review.jsonl"
    store = V4HistoryReviewDecisionStore(path)
    first = _decision(snapshot)
    store.append(first)

    payload = json.loads(path.read_text(encoding="utf-8"))
    payload["rationale"] = "Edited after the fact"
    path.write_text(json.dumps(payload) + "\n", encoding="utf-8")
    with pytest.raises(ValueError, match="fingerprint does not match"):
        store.read_all()


def test_reviewer_decision_log_rejects_stale_chain_head(tmp_path):
    snapshot = snapshot_message(_message(1))
    store = V4HistoryReviewDecisionStore(tmp_path / "review.jsonl")
    first = _decision(snapshot)
    store.append(first)
    stale = _decision(snapshot)
    with pytest.raises(ValueError, match="stale audit-log head"):
        store.append(stale)
