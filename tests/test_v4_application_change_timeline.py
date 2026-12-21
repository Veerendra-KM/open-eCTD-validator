import json
from hashlib import sha256

import pytest

from open_ectd_validator.v4.application_history import V4ApplicationSnapshot, V4HistoryProvenance
from open_ectd_validator.v4.application_change_timeline import build_application_change_timeline


def _snapshot(sequence, title):
    payload = {
        "application_id": "APP-1",
        "message_id": f"MSG-{sequence}",
        "submission_unit": {"submission_unit_id": f"SU-{sequence}", "sequence_number": sequence},
        "document_references": [{"document_id": "DOC-1", "title": title}],
    }
    normalized = json.dumps(payload, sort_keys=True, separators=(",", ":"))
    return V4ApplicationSnapshot(
        application_id="APP-1",
        sequence_number=sequence,
        submission_unit_id=f"SU-{sequence}",
        message_id=f"MSG-{sequence}",
        provenance=V4HistoryProvenance(
            source_name=f"{sequence}.xml",
            source_sha256=None,
            normalized_sha256=sha256(normalized.encode()).hexdigest(),
            implementation_guide_version="1.7",
        ),
        normalized_payload=normalized,
    )


def test_timeline_orders_snapshots_and_reports_gaps_and_transition_totals():
    timeline = build_application_change_timeline([
        _snapshot(3, "Revised protocol"),
        _snapshot(1, "Protocol"),
    ])

    assert timeline.sequence_numbers == (1, 3)
    assert len(timeline.transitions) == 1
    assert timeline.gaps[0].missing_sequences == (2,)
    assert timeline.is_contiguous is False
    assert timeline.modified_count > 0


def test_timeline_rejects_duplicate_sequences_and_mixed_applications():
    first = _snapshot(1, "Protocol")
    with pytest.raises(ValueError, match="Duplicate sequence"):
        build_application_change_timeline([first, first])

    second = _snapshot(2, "Revised protocol")
    normalized = json.loads(second.normalized_payload)
    normalized["application_id"] = "APP-2"
    payload = json.dumps(normalized, sort_keys=True, separators=(",", ":"))
    other = V4ApplicationSnapshot(
        application_id="APP-2",
        sequence_number=2,
        submission_unit_id=second.submission_unit_id,
        message_id=second.message_id,
        provenance=V4HistoryProvenance(
            source_name="other.xml",
            source_sha256=None,
            normalized_sha256=sha256(payload.encode()).hexdigest(),
            implementation_guide_version="1.7",
        ),
        normalized_payload=payload,
    )
    with pytest.raises(ValueError, match="same application"):
        build_application_change_timeline([first, other])
