from open_ectd_validator.v4.keyword_definition_history import audit_keyword_definition_history
from open_ectd_validator.v4.models import V4KeywordDefinition, V4KeywordValue, V4Message, V4SubmissionUnit


def _message(sequence, message_id, keyword_type, display_name="Indication", value_code="IND-1"):
    return V4Message(
        message_id=message_id,
        application_id="app-1",
        submission_unit=V4SubmissionUnit(
            submission_unit_id=f"unit-{sequence}", sequence_number=sequence
        ),
        keyword_definitions=(
            V4KeywordDefinition(
                code=keyword_type,
                code_system="1.2.3.type",
                values=(V4KeywordValue(
                    code=value_code, code_system="1.2.3.value",
                    display_name=display_name,
                ),),
            ),
        ),
    )


def test_keyword_history_reports_cross_sequence_sender_definition_conflict():
    report = audit_keyword_definition_history([
        _message(1, "m1", "type-indication"),
        _message(2, "m2", "type-study"),
    ])
    assert report.conflict_count == 1
    conflict = report.events[0]
    assert conflict.kind == "conflicting_sender_definition"
    assert conflict.sequence_number == 2
    assert conflict.previous_keyword_types == (
        ("type-indication", "1.2.3.type"),
        ("type-study", "1.2.3.type"),
    )


def test_keyword_history_reports_display_name_change_across_sequences():
    report = audit_keyword_definition_history([
        _message(1, "m1", "type-indication", "Initial"),
        _message(2, "m2", "type-indication", "Revised"),
    ])
    assert report.display_name_change_count == 1
    assert report.events[0].kind == "display_name_changed"
    assert report.events[0].previous_display_name == "Initial"
    assert report.events[0].current_display_name == "Revised"


def test_keyword_history_does_not_depend_on_message_input_order():
    messages = [
        _message(1, "m1", "type-indication"),
        _message(2, "m2", "type-study"),
    ]
    forward = audit_keyword_definition_history(messages)
    reverse = audit_keyword_definition_history(reversed(messages))
    assert forward == reverse


def test_keyword_history_rejects_duplicate_sequence_numbers():
    messages = [
        _message(1, "m1", "type-indication"),
        _message(1, "m2", "type-indication"),
    ]
    try:
        audit_keyword_definition_history(messages)
    except ValueError as exc:
        assert "Duplicate sequence" in str(exc)
    else:
        raise AssertionError("Expected duplicate sequence rejection")



def test_keyword_history_ignores_incomplete_sender_defined_identities():
    message = V4Message(
        message_id="m1",
        application_id="app-1",
        submission_unit=V4SubmissionUnit(
            submission_unit_id="unit-1", sequence_number=1
        ),
        keyword_definitions=(
            V4KeywordDefinition(
                code=None,
                code_system=None,
                values=(V4KeywordValue(
                    code=None, code_system=None, display_name="Unresolved"
                ),),
            ),
        ),
    )
    report = audit_keyword_definition_history([message])
    assert report.events == ()


def test_keyword_history_audit_is_exported_from_v4_package():
    from open_ectd_validator.v4 import audit_keyword_definition_history as public_audit
    assert public_audit is audit_keyword_definition_history
