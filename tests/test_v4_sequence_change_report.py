import json
from hashlib import sha256

import pytest

from open_ectd_validator.v4.application_history import (
    V4ApplicationSnapshot,
    V4HistoryProvenance,
)
from open_ectd_validator.v4.sequence_change_report import compare_sequence_snapshots


def _snapshot(sequence, payload):
    normalized = json.dumps(payload, sort_keys=True, separators=(",", ":"))
    submission_unit = payload["submission_unit"]
    return V4ApplicationSnapshot(
        application_id=payload["application_id"],
        sequence_number=sequence,
        submission_unit_id=submission_unit["submission_unit_id"],
        message_id=payload["message_id"],
        provenance=V4HistoryProvenance(
            source_name=f"{sequence}.xml",
            source_sha256=None,
            normalized_sha256=sha256(normalized.encode()).hexdigest(),
            implementation_guide_version="1.7",
        ),
        normalized_payload=normalized,
    )


def test_sequence_change_report_identifies_document_and_context_deltas():
    previous = _snapshot(1, {
        "application_id": "APP-1",
        "message_id": "MSG-1",
        "submission_unit": {"submission_unit_id": "SU-1", "sequence_number": 1},
        "submission_unit_data": {
            "context_of_use": [{"context_of_use_id": "COU-1", "status_code": "active"}],
            "document_references": [{"document_id": "DOC-1", "title": "Protocol"}],
        },
    })
    current = _snapshot(2, {
        "application_id": "APP-1",
        "message_id": "MSG-2",
        "submission_unit": {"submission_unit_id": "SU-2", "sequence_number": 2},
        "submission_unit_data": {
            "context_of_use": [{"context_of_use_id": "COU-1", "status_code": "suspended"}],
            "document_references": [
                {"document_id": "DOC-1", "title": "Protocol"},
                {"document_id": "DOC-2", "title": "Safety update"},
            ],
        },
    })

    report = compare_sequence_snapshots(previous, current)

    assert report.application_id == "APP-1"
    assert (report.from_sequence, report.to_sequence) == (1, 2)
    assert report.modified_count > 0
    assert report.added_count > 0
    assert any(change.category == "context_of_use" for change in report.changes)
    assert any(change.category == "document_reference" for change in report.changes)


def test_sequence_change_report_rejects_cross_application_or_reverse_order():
    first = _snapshot(1, {"application_id": "APP-1", "message_id": "MSG-1",
                          "submission_unit": {"submission_unit_id": "SU-1", "sequence_number": 1}})
    second = _snapshot(2, {"application_id": "APP-1", "message_id": "MSG-2",
                           "submission_unit": {"submission_unit_id": "SU-2", "sequence_number": 2}})
    with pytest.raises(ValueError, match="later"):
        compare_sequence_snapshots(second, first)
    other = _snapshot(2, {"application_id": "APP-2", "message_id": "MSG-2",
                           "submission_unit": {"submission_unit_id": "SU-2", "sequence_number": 2}})
    with pytest.raises(ValueError, match="same application"):
        compare_sequence_snapshots(first, other)
