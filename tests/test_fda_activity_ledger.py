from __future__ import annotations

from open_ectd_validator.v4.fda_activity_ledger import (
    build_fda_activity_declaration_ledger,
)
from open_ectd_validator.v4.models import V4Identifier
from open_ectd_validator.v4.submission_activity import (
    V4ActivityDeclaration,
    V4SubmissionActivity,
    V4SubmissionActivityProjection,
)


UUID_A = "11111111-1111-4111-8111-111111111111"
UUID_B = "22222222-2222-4222-8222-222222222222"
CBER_OID = "2.16.840.1.113883.3.989.5.1.2.2.1.15.1"


def _declaration(sequence, index, *identifiers, message=None, unit_type="unit-1"):
    return V4ActivityDeclaration(
        sequence_number=sequence,
        message_id=message or f"message-{sequence}",
        source_xml=f"/submission/{sequence}/submissionunit.xml",
        submission_type_code="submission-type-1",
        submission_type_code_system="submission-type-oid",
        submission_unit_type_code=unit_type,
        submission_unit_type_code_system="unit-type-oid",
        submission_identifiers=tuple(identifiers),
        declaration_index=index,
    )


def _projection(declarations, *, evaluable=True):
    activity = V4SubmissionActivity(
        application_id="app-root#123456",
        identifiers=(V4Identifier(UUID_A),),
        sequence_numbers=tuple(sorted({item.sequence_number for item in declarations})),
        message_ids=tuple(sorted({item.message_id for item in declarations})),
        submission_types=(("submission-type-1", "submission-type-oid"),),
        declarations=tuple(declarations),
    )
    return V4SubmissionActivityProjection(
        application_id="app-root#123456",
        activities=(activity,),
        issues=(),
        history_contiguous=evaluable,
        admitted_history_complete=True,
    )


def test_ledger_preserves_each_declaration_and_source_order():
    projection = _projection([
        _declaration(2, 0, V4Identifier(UUID_A)),
        _declaration(1, 1, V4Identifier(UUID_B)),
        _declaration(1, 0, V4Identifier(UUID_A), message="grouped"),
    ])

    ledger = build_fda_activity_declaration_ledger(projection)

    assert ledger.history_evaluable
    assert [(item.sequence_number, item.message_id, item.declaration_index) for item in ledger.entries] == [
        (1, "grouped", 0),
        (1, "message-1", 1),
        (2, "message-2", 0),
    ]
    assert all(item.activity_start_classification == "not_determined" for item in ledger.entries)


def test_ledger_preserves_uuid_and_legacy_alias_identity_shape():
    declaration = _declaration(
        1, 0, V4Identifier(UUID_A), V4Identifier(CBER_OID, "0010")
    )

    ledger = build_fda_activity_declaration_ledger(_projection([declaration]))

    entry = ledger.entries[0]
    assert entry.identity_shape == "uuid_with_legacy_alias"
    assert entry.uuid_values == (UUID_A,)
    assert entry.legacy_aliases == ((CBER_OID, "0010"),)
    assert entry.identifiers == ((UUID_A, None), (CBER_OID, "0010"))


def test_repeated_uuid_is_reported_as_diagnostic_not_automatically_a_violation():
    ledger = build_fda_activity_declaration_ledger(_projection([
        _declaration(1, 0, V4Identifier(UUID_A)),
        _declaration(2, 0, V4Identifier(UUID_A)),
    ]))

    assert ledger.repeated_uuid_values == (UUID_A,)
    assert len(ledger.uuid_occurrences[UUID_A]) == 2
    assert all(item.activity_start_classification == "not_determined" for item in ledger.uuid_occurrences[UUID_A])


def test_ledger_keeps_multiple_uuid_declaration_ambiguous():
    ledger = build_fda_activity_declaration_ledger(_projection([
        _declaration(1, 0, V4Identifier(UUID_A), V4Identifier(UUID_B)),
    ]))

    assert ledger.entries[0].identity_shape == "multiple_uuids"
    assert ledger.entries[0].uuid_values == (UUID_A, UUID_B)


def test_ledger_propagates_history_evaluability_gate():
    ledger = build_fda_activity_declaration_ledger(
        _projection([_declaration(1, 0, V4Identifier(UUID_A))], evaluable=False)
    )

    assert not ledger.history_evaluable
    assert len(ledger.entries) == 1
