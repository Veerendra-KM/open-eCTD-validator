from open_ectd_validator.v4.context_lifecycle import project_current_contexts
from open_ectd_validator.v4.models import V4ContextOfUse, V4Message, V4SubmissionUnit


def _context(
    context_id, *, status="active", related=(), document_id="__default__",
    code="m5-32", code_system="1.2.3.4",
    keyword_pairs=(("study-123", "1.2.3.5"),),
):
    if document_id == "__default__":
        document_id = f"doc-{context_id}" if status == "active" else None
    return V4ContextOfUse(
        context_of_use_id=context_id,
        document_reference_id=document_id,
        status_code=status,
        related_context_of_use_ids=tuple(related),
        code=code,
        code_system=code_system,
        keyword_pairs=tuple(keyword_pairs),
    )


def _message(sequence, *contexts):
    return V4Message(
        message_id=f"message-{sequence}",
        application_id="app-1",
        submission_unit=V4SubmissionUnit(
            submission_unit_id=f"unit-{sequence}",
            sequence_number=sequence,
            context_of_use=tuple(contexts),
        ),
    )


def test_projection_keeps_active_unreplaced_contexts():
    result = project_current_contexts([_message(1, _context("cou-1"))])

    assert result.status == "resolved"
    assert [item.context.context_of_use_id for item in result.current_contexts] == ["cou-1"]
    assert result.suspended_context_ids == ()
    assert result.replaced_context_ids == ()


def test_projection_excludes_suspended_context_after_same_id_update():
    result = project_current_contexts([
        _message(1, _context("cou-1")),
        _message(2, _context("cou-1", status="suspended")),
    ])

    assert result.status == "resolved"
    assert result.current_contexts == ()
    assert result.suspended_context_ids == ("cou-1",)


def test_projection_marks_replaced_context_obsolete_in_effective_view():
    result = project_current_contexts([
        _message(1, _context("old")),
        _message(2, _context("new", related=("old",))),
    ])

    assert result.status == "resolved"
    assert [item.context.context_of_use_id for item in result.current_contexts] == ["new"]
    assert result.replaced_context_ids == ("old",)


def test_projection_supports_one_to_many_replacement():
    result = project_current_contexts([
        _message(1, _context("old")),
        _message(
            2,
            _context("new-a", related=("old",)),
            _context("new-b", related=("old",)),
        ),
    ])

    assert result.status == "resolved"
    assert [item.context.context_of_use_id for item in result.current_contexts] == ["new-a", "new-b"]
    assert result.replaced_context_ids == ("old",)


def test_projection_supports_many_to_one_replacement():
    result = project_current_contexts([
        _message(1, _context("old-a"), _context("old-b")),
        _message(2, _context("new", related=("old-a", "old-b"))),
    ])

    assert result.status == "resolved"
    assert [item.context.context_of_use_id for item in result.current_contexts] == ["new"]
    assert result.replaced_context_ids == ("old-a", "old-b")


def test_projection_is_not_evaluable_for_unresolved_replacement_reference():
    result = project_current_contexts([
        _message(2, _context("new", related=("missing",))),
    ])

    assert result.status == "not_evaluable"
    assert any("unknown or non-prior CoU" in error for error in result.errors)


def test_projection_is_not_evaluable_for_unknown_status():
    result = project_current_contexts([
        _message(1, _context("cou-1", status="obsolete")),
    ])

    assert result.status == "not_evaluable"
    assert any("unknown or missing status" in error for error in result.errors)


def test_projection_is_not_evaluable_for_active_context_without_document():
    result = project_current_contexts([
        _message(1, _context("cou-1", document_id=None)),
    ])

    assert result.status == "not_evaluable"
    assert any("no Document Reference" in error for error in result.errors)


def test_projection_is_not_evaluable_for_duplicate_sequence_numbers():
    result = project_current_contexts([
        _message(1, _context("cou-1")),
        _message(1, _context("cou-2")),
    ])

    assert result.status == "not_evaluable"
    assert any("more than one message" in error for error in result.errors)


def test_projection_uses_sequence_order_not_input_order():
    result = project_current_contexts([
        _message(2, _context("new", related=("old",))),
        _message(1, _context("old")),
    ])

    assert result.status == "resolved"
    assert [item.context.context_of_use_id for item in result.current_contexts] == ["new"]



def test_projection_rejects_replacement_when_context_of_use_code_changes():
    result = project_current_contexts([
        _message(1, _context("old")),
        _message(2, _context("new", related=("old",), code="m5-33")),
    ])
    assert result.status == "not_evaluable"
    assert any("changes the coded context group" in error for error in result.errors)


def test_projection_rejects_replacement_when_context_code_system_changes():
    result = project_current_contexts([
        _message(1, _context("old")),
        _message(2, _context("new", related=("old",), code_system="9.9.9")),
    ])
    assert result.status == "not_evaluable"
    assert any("changes the coded context group" in error for error in result.errors)


def test_projection_rejects_replacement_when_keyword_code_changes():
    result = project_current_contexts([
        _message(1, _context("old")),
        _message(2, _context("new", related=("old",), keyword_pairs=(("study-456", "1.2.3.5"),))),
    ])
    assert result.status == "not_evaluable"
    assert any("changes the coded context group" in error for error in result.errors)


def test_projection_rejects_replacement_when_keyword_code_system_changes():
    result = project_current_contexts([
        _message(1, _context("old")),
        _message(2, _context("new", related=("old",), keyword_pairs=(("study-123", "9.9.9"),))),
    ])
    assert result.status == "not_evaluable"
    assert any("changes the coded context group" in error for error in result.errors)


def test_projection_preserves_keyword_multiplicity_in_group_identity():
    result = project_current_contexts([
        _message(1, _context("old", keyword_pairs=(("study-123", "1.2.3.5"), ("study-123", "1.2.3.5")))),
        _message(2, _context("new", related=("old",), keyword_pairs=(("study-123", "1.2.3.5"),))),
    ])
    assert result.status == "not_evaluable"
    assert any("changes the coded context group" in error for error in result.errors)


def test_projection_rejects_replacement_when_group_identity_is_incomplete():
    result = project_current_contexts([
        _message(1, _context("old", code=None)),
        _message(2, _context("new", related=("old",), code=None)),
    ])
    assert result.status == "not_evaluable"
    assert any("identity is incomplete" in error for error in result.errors)


def test_projection_rejects_replacement_of_previously_suspended_context():
    result = project_current_contexts([
        _message(1, _context("old")),
        _message(2, _context("old", status="suspended")),
        _message(3, _context("new", related=("old",))),
    ])
    assert result.status == "not_evaluable"
    assert any("was not active" in error for error in result.errors)


def test_projection_rejects_replacing_same_context_again_in_later_sequence():
    result = project_current_contexts([
        _message(1, _context("old")),
        _message(2, _context("new-a", related=("old",))),
        _message(3, _context("new-b", related=("old",))),
    ])
    assert result.status == "not_evaluable"
    assert any("already replaced in an earlier sequence" in error for error in result.errors)


def test_projection_allows_keyword_order_to_differ_when_group_is_identical():
    result = project_current_contexts([
        _message(1, _context("old", keyword_pairs=(("study-123", "1.2.3.5"), ("indication-a", "1.2.3.6")))),
        _message(2, _context("new", related=("old",), keyword_pairs=(("indication-a", "1.2.3.6"), ("study-123", "1.2.3.5")))),
    ])
    assert result.status == "resolved"
    assert [item.context.context_of_use_id for item in result.current_contexts] == ["new"]
