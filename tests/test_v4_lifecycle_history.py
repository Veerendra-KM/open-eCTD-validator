from __future__ import annotations

from open_ectd_validator.v4.lifecycle import validate_v4_history_rules
from open_ectd_validator.v4.models import (
    V4ContextOfUse,
    V4KeywordDefinition,
    V4KeywordValue,
    V4Message,
    V4SubmissionUnit,
)


def _message(sequence: int, message_id: str, *contexts: V4ContextOfUse) -> V4Message:
    return V4Message(
        message_id=message_id,
        application_id="application-1",
        implementation_guide_version="1.7",
        submission_unit=V4SubmissionUnit(
            submission_unit_id=f"unit-{message_id}",
            sequence_number=sequence,
            context_of_use=tuple(contexts),
        ),
    )


def _context(
    context_id: str,
    *,
    status: str = "active",
    code: str = "ich_2.5",
    code_system: str = "2.16.840.1.113883.3.989.2.2.1.1.1",
    keywords: dict[str, str] | None = None,
    related: tuple[str, ...] = (),
) -> V4ContextOfUse:
    return V4ContextOfUse(
        context_of_use_id=context_id,
        document_reference_id=None if status == "suspended" else f"doc-{context_id}",
        code=code,
        code_system=code_system,
        keywords=keywords or {},
        status_code=status,
        related_context_of_use_ids=related,
    )


def _rule_findings(messages, rule_id: str):
    return [
        finding for finding in validate_v4_history_rules(messages)
        if finding.rule_id == rule_id
    ]


def test_context_group_match_accepts_valid_replacement_in_out_of_order_input():
    initial = _message(1, "message-1", _context("cou-1"))
    replacement = _message(
        2, "message-2", _context("cou-2", related=("cou-1",))
    )

    assert _rule_findings([replacement, initial], "eCTD4-025") == []
    assert _rule_findings([replacement, initial], "eCTD4-026") == []


def test_context_group_mismatch_is_reported_as_rule_025():
    initial = _message(1, "message-1", _context("cou-1", code="ich_2.5"))
    replacement = _message(
        2, "message-2",
        _context("cou-2", code="ich_3.1", related=("cou-1",)),
    )

    findings = _rule_findings([initial, replacement], "eCTD4-025")

    assert len(findings) == 1
    assert findings[0].severity == "error"
    assert "context" in findings[0].message.lower()


def test_related_context_must_resolve_to_prior_application_history():
    current = _message(
        1, "message-1", _context("cou-new", related=("cou-missing",))
    )

    findings = _rule_findings([current], "eCTD4-026")

    assert len(findings) == 1
    assert findings[0].severity == "error"
    assert "does not resolve" in findings[0].message


def test_related_context_must_have_been_active_before_replacement():
    initial = _message(1, "message-1", _context("cou-1"))
    suspension = _message(2, "message-2", _context("cou-1", status="suspended"))
    replacement = _message(
        3, "message-3", _context("cou-2", related=("cou-1",))
    )

    findings = _rule_findings(
        [initial, suspension, replacement], "eCTD4-026"
    )

    assert len(findings) == 1
    assert findings[0].severity == "error"
    assert "previously submitted with active status" in findings[0].message


def test_suspension_requires_a_previously_existing_active_context():
    unknown_suspension = _message(
        1, "message-1", _context("cou-unknown", status="suspended")
    )

    findings = _rule_findings([unknown_suspension], "eCTD4-080")

    assert len(findings) == 1
    assert findings[0].severity == "error"
    assert "not found in earlier messages" in findings[0].message


def test_valid_suspension_of_prior_active_context_passes_rule_080():
    initial = _message(1, "message-1", _context("cou-1"))
    suspension = _message(2, "message-2", _context("cou-1", status="suspended"))

    assert _rule_findings([initial, suspension], "eCTD4-080") == []


def test_incomplete_history_warns_and_does_not_claim_context_rules_pass_or_fail():
    initial = _message(1, "message-1", _context("cou-1"))
    replacement = _message(
        3, "message-3", _context("cou-2", related=("cou-1",))
    )

    findings = validate_v4_history_rules([initial, replacement])
    by_rule = {
        rule_id: [finding for finding in findings if finding.rule_id == rule_id]
        for rule_id in ("eCTD4-025", "eCTD4-026")
    }

    assert all(len(items) == 1 for items in by_rule.values())
    assert all(items[0].severity == "warning" for items in by_rule.values())
    assert all("history is incomplete" in items[0].message for items in by_rule.values())


def test_incomplete_history_warns_when_suspension_state_cannot_be_confirmed():
    initial = _message(1, "message-1", _context("cou-1"))
    suspension = _message(3, "message-3", _context("cou-1", status="suspended"))

    findings = _rule_findings([initial, suspension], "eCTD4-080")

    assert len(findings) == 1
    assert findings[0].severity == "warning"
    assert "history is incomplete" in findings[0].message


def test_suspended_legacy_leaf_reference_maps_to_rule_080():
    legacy_leaf = "2.16.840.1.113883.3.989.2.2.1.13.1#legacy-a"
    message = _message(
        1, "message-1",
        _context(legacy_leaf, status="suspended"),
    )

    findings = validate_v4_history_rules([message])

    assert [item.rule_id for item in findings] == ["eCTD4-080"]
    assert findings[0].severity == "warning"
    assert "not been source-verified and admitted" in findings[0].message
    assert _rule_findings([message], "eCTD4-026") == []


def test_related_legacy_leaf_reference_maps_to_rule_026():
    legacy_leaf = "2.16.840.1.113883.3.989.2.2.1.13.1#legacy-a"
    message = _message(
        1, "message-1",
        V4ContextOfUse(context_of_use_id="cou-new", document_reference_id=None, code="ich_2.5", code_system="2.16.840.1.113883.3.989.2.2.1.1.1", related_context_of_use_ids=(legacy_leaf,)),
    )

    findings = validate_v4_history_rules([message])

    assert [item.rule_id for item in findings] == ["eCTD4-026"]
    assert findings[0].severity == "warning"



def _keyword_message(sequence: int, message_id: str, display_name: str) -> V4Message:
    return V4Message(
        message_id=message_id,
        application_id="application-1",
        implementation_guide_version="1.7",
        submission_unit=V4SubmissionUnit(
            submission_unit_id=f"unit-{message_id}",
            sequence_number=sequence,
        ),
        keyword_definitions=(
            V4KeywordDefinition(
                code="ich_keyword_type_1",
                code_system="2.16.840.1.113883.3.989.2.2.1.5.4",
                values=(
                    V4KeywordValue(
                        code="IND-1",
                        code_system="1.2.3.4",
                        display_name=display_name,
                    ),
                ),
            ),
        ),
    )


def test_keyword_display_name_change_is_reported_with_complete_history():
    initial = _keyword_message(1, "message-1", "Initial indication")
    changed = _keyword_message(2, "message-2", "Changed indication")

    findings = _rule_findings([initial, changed], "eCTD4-068")

    assert len(findings) == 1
    assert findings[0].severity == "error"
    assert "displayName differs" in findings[0].message


def test_keyword_display_name_change_is_not_asserted_with_incomplete_history():
    initial = _keyword_message(1, "message-1", "Initial indication")
    changed = _keyword_message(3, "message-3", "Changed indication")

    findings = _rule_findings([initial, changed], "eCTD4-068")

    assert len(findings) == 1
    assert findings[0].severity == "warning"
    assert "history is incomplete or ambiguous" in findings[0].message
