from pathlib import Path

import pytest

from open_ectd_validator.v4.application_history import (
    V4JsonlSnapshotStore,
    build_application_history,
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
