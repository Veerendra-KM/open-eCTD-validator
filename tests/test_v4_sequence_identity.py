from open_ectd_validator.v4.models import V4Message, V4SubmissionUnit
from open_ectd_validator.v4.sequence_identity import validate_v4_sequence_identity_history
from open_ectd_validator.v4.lifecycle import validate_v4_history_rules


def _message(sequence, message_id):
    return V4Message(
        message_id=message_id,
        application_id="application-1",
        submission_unit=V4SubmissionUnit(
            submission_unit_id=f"unit-{message_id}",
            sequence_number=sequence,
        ),
    )


def test_initial_sequence_rule_uses_numeric_order_not_input_order():
    findings = validate_v4_sequence_identity_history([
        _message(2, "message-2"),
        _message(1, "message-1"),
    ])
    assert not [item for item in findings if item.rule_id == "eCTD4-014"]
    assert not [item for item in findings if item.rule_id == "eCTD4-015"]


def test_initial_sequence_rule_flags_history_starting_after_one():
    findings = validate_v4_sequence_identity_history([
        _message(3, "message-3"),
        _message(2, "message-2"),
    ])
    assert [item.rule_id for item in findings] == ["eCTD4-014"]


def test_sequence_uniqueness_rule_flags_duplicate_sequence():
    findings = validate_v4_sequence_identity_history([
        _message(1, "message-1"),
        _message(2, "message-2a"),
        _message(2, "message-2b"),
    ])
    assert [item.rule_id for item in findings] == ["eCTD4-015"]


def test_sequence_identity_does_not_mislabel_gaps_as_014_or_015():
    findings = validate_v4_sequence_identity_history([
        _message(1, "message-1"),
        _message(3, "message-3"),
    ])
    assert findings == ()



def test_public_history_evaluator_executes_sequence_identity_rules():
    findings = validate_v4_history_rules([
        _message(2, "message-2"),
        _message(1, "message-1"),
    ])
    assert not [item for item in findings if item.rule_id in {"eCTD4-014", "eCTD4-015"}]


def test_public_history_evaluator_reports_duplicate_sequence():
    findings = validate_v4_history_rules([
        _message(1, "message-1"),
        _message(2, "message-2a"),
        _message(2, "message-2b"),
    ])
    assert [item.rule_id for item in findings if item.rule_id in {"eCTD4-014", "eCTD4-015"}] == ["eCTD4-015"]
