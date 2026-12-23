from open_ectd_validator.v4.fda_562_declaration_ledger import (
    build_fda_562_declaration_ledger,
)
from open_ectd_validator.v4.models import (
    V4Identifier,
    V4Message,
    V4Submission,
    V4SubmissionUnit,
)


UUID_A = "11111111-1111-4111-8111-111111111111"
UUID_B = "22222222-2222-4222-8222-222222222222"


def _message(sequence, submissions, *, message_id=None, unit_type="unit-type-x"):
    return V4Message(
        message_id=message_id or f"message-{sequence}",
        application_id="app-1",
        implementation_guide_version="1.7",
        submission_unit=V4SubmissionUnit(
            submission_unit_id=f"unit-{sequence}",
            sequence_number=sequence,
            submission_unit_type=unit_type,
            submission_unit_type_code_system="unit-type-code-system",
            submissions=tuple(submissions),
        ),
    )


def _submission(*identifiers, code="submission-type-1"):
    return V4Submission(
        identifiers=tuple(identifiers),
        code=code,
        code_system="submission-type-code-system",
    )


def test_ledger_preserves_each_grouped_declaration_in_source_order():
    grouped = _message(1, [
        _submission(V4Identifier(UUID_A), code="first"),
        _submission(V4Identifier(UUID_B), code="second"),
    ])

    ledger = build_fda_562_declaration_ledger(
        [grouped], admitted_history_complete=True
    )

    assert len(ledger.declarations) == 2
    assert [row.declaration_index for row in ledger.declarations] == [0, 1]
    assert [row.submission_type_code for row in ledger.declarations] == [
        "first", "second"
    ]
    assert [row.identifiers[0].root for row in ledger.declarations] == [
        UUID_A, UUID_B
    ]


def test_ledger_does_not_merge_repeated_uuid_declarations():
    messages = [
        _message(1, [_submission(V4Identifier(UUID_A))]),
        _message(2, [_submission(V4Identifier(UUID_A))]),
    ]

    ledger = build_fda_562_declaration_ledger(
        messages, admitted_history_complete=True
    )

    assert len(ledger.declarations) == 2
    assert [row.sequence_number for row in ledger.declarations] == [1, 2]
    assert all(row.identifiers[0].root == UUID_A for row in ledger.declarations)


def test_ledger_preserves_all_identifier_items_including_legacy_alias():
    legacy_oid = "2.16.840.1.113883.3.989.5.1.2.2.1.16.1"
    message = _message(1, [
        _submission(
            V4Identifier(UUID_A),
            V4Identifier(legacy_oid, "0010"),
        )
    ])

    ledger = build_fda_562_declaration_ledger(
        [message], admitted_history_complete=True
    )

    assert [item.root for item in ledger.declarations[0].identifiers] == [
        UUID_A, legacy_oid
    ]
    assert ledger.declarations[0].identifiers[1].extension == "0010"


def test_activity_start_classification_remains_not_evaluable_without_source_mapping():
    message = _message(1, [_submission(V4Identifier(UUID_A))])

    ledger = build_fda_562_declaration_ledger(
        [message], admitted_history_complete=True
    )

    row = ledger.declarations[0]
    assert row.activity_start_classification == "not_evaluable"
    assert row.classification_source is None
    assert not ledger.evaluable_for_562


def test_ledger_without_history_attestation_is_not_evaluable():
    message = _message(1, [_submission(V4Identifier(UUID_A))])

    ledger = build_fda_562_declaration_ledger([message])

    assert not ledger.history_attested
    assert not ledger.evaluable_for_562
    assert "ADMITTED_HISTORY_NOT_ATTESTED" in {
        issue.code for issue in ledger.issues
    }


def test_ledger_reports_missing_submission_element():
    message = _message(1, [])

    ledger = build_fda_562_declaration_ledger(
        [message], admitted_history_complete=True
    )

    assert not ledger.declarations
    assert "SUBMISSION_ELEMENT_MISSING" in {
        issue.code for issue in ledger.issues
    }
