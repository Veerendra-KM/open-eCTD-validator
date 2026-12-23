from __future__ import annotations

from open_ectd_validator.v4.models import (
    V4Identifier,
    V4Message,
    V4Submission,
    V4SubmissionUnit,
)
from open_ectd_validator.v4.submission_activity import project_submission_activities


UUID_A = "11111111-1111-4111-8111-111111111111"
UUID_B = "22222222-2222-4222-8222-222222222222"
LEGACY_OID = "2.16.840.1.113883.3.989.5.1.2.2.1.16.1"


def _message(sequence, submissions, *, message_id=None):
    return V4Message(
        message_id=message_id or f"message-{sequence}",
        application_id="app-1",
        implementation_guide_version="1.7",
        submission_unit=V4SubmissionUnit(
            submission_unit_id=f"unit-{sequence}",
            sequence_number=sequence,
            submissions=tuple(submissions),
        ),
    )


def _submission(*identifiers, code="submission-type-1", code_system="submission-type-oid"):
    return V4Submission(
        identifiers=tuple(identifiers),
        code=code,
        code_system=code_system,
    )


def test_activity_projection_connects_uuid_to_legacy_alias_and_later_uuid_only_message():
    first = _message(1, [
        _submission(V4Identifier(UUID_A), V4Identifier(LEGACY_OID, "0010"))
    ])
    second = _message(2, [_submission(V4Identifier(UUID_A))])

    projection = project_submission_activities(
        (second, first),
        admitted_history_complete=True,
    )

    assert projection.evaluable
    assert len(projection.activities) == 1
    activity = projection.activities[0]
    assert {item.root for item in activity.identifiers} == {UUID_A, LEGACY_OID}
    assert activity.sequence_numbers == (1, 2)
    assert activity.message_ids == ("message-1", "message-2")


def test_activity_projection_keeps_distinct_grouped_submission_activities_separate():
    grouped = _message(1, [
        _submission(V4Identifier(UUID_A), code="type-a"),
        _submission(V4Identifier(UUID_B), code="type-b"),
    ])

    projection = project_submission_activities(
        (grouped,),
        admitted_history_complete=True,
    )

    assert projection.evaluable
    assert len(projection.activities) == 2
    assert {item.identifiers[0].root for item in projection.activities} == {UUID_A, UUID_B}
    declarations = [activity.declarations[0] for activity in projection.activities]
    assert {item.declaration_index for item in declarations} == {0, 1}
    assert {
        item.submission_identifiers[0].root for item in declarations
    } == {UUID_A, UUID_B}


def test_activity_projection_does_not_merge_different_legacy_extensions():
    first = _message(1, [
        _submission(V4Identifier(UUID_A), V4Identifier(LEGACY_OID, "0010")),
        _submission(V4Identifier(UUID_B), V4Identifier(LEGACY_OID, "0011")),
    ])

    projection = project_submission_activities(
        (first,),
        admitted_history_complete=True,
    )

    assert projection.evaluable
    assert len(projection.activities) == 2


def test_activity_projection_fails_closed_without_history_attestation():
    message = _message(1, [_submission(V4Identifier(UUID_A))])

    projection = project_submission_activities((message,))

    assert not projection.evaluable
    assert "ADMITTED_HISTORY_NOT_ATTESTED" in {item.code for item in projection.issues}


def test_activity_projection_fails_closed_for_missing_submission_identifier():
    message = _message(1, [_submission()])

    projection = project_submission_activities(
        (message,),
        admitted_history_complete=True,
    )

    assert not projection.evaluable
    assert "SUBMISSION_IDENTIFIER_MISSING" in {item.code for item in projection.issues}


def test_activity_projection_fails_closed_for_noncontiguous_history():
    first = _message(1, [_submission(V4Identifier(UUID_A))])
    third = _message(3, [_submission(V4Identifier(UUID_A))])

    projection = project_submission_activities(
        (first, third),
        admitted_history_complete=True,
    )

    assert not projection.evaluable
    assert "SEQUENCE_GAP" in {item.code for item in projection.issues}


def test_activity_projection_rejects_identifier_reused_by_distinct_grouped_declarations():
    grouped = _message(1, [
        _submission(V4Identifier(UUID_A), V4Identifier(LEGACY_OID, "0010")),
        _submission(V4Identifier(UUID_A)),
    ])

    projection = project_submission_activities(
        (grouped,),
        admitted_history_complete=True,
    )

    assert not projection.evaluable
    assert "IDENTIFIER_REUSED_WITHIN_MESSAGE" in {item.code for item in projection.issues}


def test_activity_projection_rejects_submission_unit_without_submission_element():
    message = _message(1, [])

    projection = project_submission_activities(
        (message,),
        admitted_history_complete=True,
    )

    assert not projection.evaluable
    assert "SUBMISSION_ELEMENT_MISSING" in {item.code for item in projection.issues}


def test_activity_projection_fails_closed_when_legacy_alias_links_multiple_uuids():
    first = _message(1, [
        _submission(V4Identifier(UUID_A), V4Identifier(LEGACY_OID, "0010"))
    ])
    second = _message(2, [
        _submission(V4Identifier(UUID_B), V4Identifier(LEGACY_OID, "0010"))
    ])

    projection = project_submission_activities(
        (first, second),
        admitted_history_complete=True,
    )

    assert not projection.evaluable
    assert "LEGACY_ALIAS_LINKS_MULTIPLE_UUIDS" in {
        item.code for item in projection.issues
    }


def test_activity_projection_exposes_exact_code_enriched_issue_records():
    message = _message(1, [_submission(V4Identifier(UUID_A))])

    projection = project_submission_activities((message,))

    records = projection.issue_records
    record = next(
        item for item in records
        if item["code"] == "ADMITTED_HISTORY_NOT_ATTESTED"
    )

    original = next(
        item for item in projection.issues
        if item.code == "ADMITTED_HISTORY_NOT_ATTESTED"
    )
    assert record["message"] == original.message
    assert record["sequence_number"] == original.sequence_number
    assert record["message_id"] == original.message_id
    assert record["diagnostic_knowledge"]["status"] == "matched"
    assert record["diagnostic_knowledge"]["code"] == record["code"]
    assert record["diagnostic_knowledge"]["remediation"]
    assert "does not replace" in record["diagnostic_knowledge"]["severity_boundary"]
    assert projection.evaluable is False
