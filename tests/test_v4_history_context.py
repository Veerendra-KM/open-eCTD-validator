from dataclasses import replace
from pathlib import Path

import pytest

from open_ectd_validator.v4.application_history import snapshot_message
from open_ectd_validator.v4.history_admission import (
    V4HistoryAdmission, V4SnapshotVerification,
)
from open_ectd_validator.v4.history_context import (
    V4AdmittedHistoryItem,
    build_admitted_history_context,
    evaluate_v4_admitted_history,
    evaluate_v4_scoped_admitted_history,
    evaluate_v4_registered_scoped_admitted_history,
)
from open_ectd_validator.v4.models import V4ContextOfUse, V4Message, V4SubmissionUnit


def _item(sequence=1, message_id="message-1"):
    message = V4Message(
        message_id=message_id,
        application_id="app-1",
        implementation_guide_version="1.7",
        source_xml=Path(__file__),
        submission_unit=V4SubmissionUnit(
            submission_unit_id=f"unit-{message_id}",
            sequence_number=sequence,
            context_of_use=(V4ContextOfUse(
                context_of_use_id=f"cou-{message_id}",
                document_reference_id=f"doc-{message_id}",
                code="ich_2.5",
                code_system="2.16.840.1.113883.3.989.2.2.1.1.1",
                status_code="active",
            ),),
        ),
    )
    snapshot = snapshot_message(message)
    source_hash = snapshot.provenance.source_sha256
    verification = V4SnapshotVerification(
        status="verified",
        application_id=snapshot.application_id,
        sequence_number=snapshot.sequence_number,
        message_id=snapshot.message_id,
        submission_unit_id=snapshot.submission_unit_id,
        source_path="/verified/source.xml",
        expected_source_sha256=source_hash,
        actual_source_sha256=source_hash,
        expected_normalized_sha256=snapshot.provenance.normalized_sha256,
        actual_normalized_sha256=snapshot.provenance.normalized_sha256,
        schema_file="/schema/entry.xsd",
        schema_package_root="/schema",
        schema_package_sha256="a" * 64,
        errors=(),
    )
    admission = V4HistoryAdmission(
        admitted=True,
        decision_id=f"decision-{message_id}",
        decision="prefer_discovered",
        reviewer="Reviewer A",
        rationale="Source and schema revalidated.",
        snapshot_normalized_sha256=snapshot.provenance.normalized_sha256,
        snapshot_source_sha256=source_hash,
        verification=verification,
        reason="Admitted.",
    )
    return V4AdmittedHistoryItem(snapshot, message, admission)


def test_unattested_admitted_history_is_not_evaluated():
    context = build_admitted_history_context([_item()], application_id="app-1")
    result = evaluate_v4_admitted_history(context)
    assert not result.executed
    assert result.findings == ()
    assert result.evidence_ids == ("decision-message-1",)
    assert "completeness attestation" in result.reason


def test_complete_attested_history_is_evaluated_and_returns_evidence_ids():
    context = build_admitted_history_context(
        [_item()], application_id="app-1",
        completeness_attestation="I reviewed the application history inventory and attest this selected set is complete for this evaluation.",
    )
    result = evaluate_v4_admitted_history(context)
    assert result.executed
    assert result.evidence_ids == ("decision-message-1",)
    assert result.reason


def test_context_rejects_unadmitted_or_unverified_evidence():
    item = _item()
    with pytest.raises(ValueError, match="Unadmitted"):
        build_admitted_history_context(
            [replace(item, admission=replace(item.admission, admitted=False))],
            application_id="app-1",
            completeness_attestation="complete",
        )
    with pytest.raises(ValueError, match="source verification"):
        build_admitted_history_context(
            [replace(item, admission=replace(
                item.admission,
                verification=replace(item.admission.verification, status="source_changed"),
            ))],
            application_id="app-1",
            completeness_attestation="complete",
        )


def test_context_rejects_cross_application_or_changed_message():
    item = _item()
    with pytest.raises(ValueError, match="Cross-application"):
        build_admitted_history_context([item], application_id="other-app")
    changed_message = replace(item.message, message_id="forged-message")
    with pytest.raises(ValueError, match="does not reproduce"):
        build_admitted_history_context(
            [replace(item, message=changed_message)],
            application_id="app-1",
            completeness_attestation="complete",
        )


def test_context_orders_messages_numerically_and_rejects_duplicate_identity():
    first = _item(1, "message-1")
    second = _item(2, "message-2")
    context = build_admitted_history_context(
        [second, first], application_id="app-1",
        completeness_attestation="complete",
    )
    assert [item.snapshot.sequence_number for item in context.items] == [1, 2]
    with pytest.raises(ValueError, match="Duplicate sequence"):
        build_admitted_history_context(
            [first, first], application_id="app-1",
            completeness_attestation="complete",
        )



def test_history_findings_include_rule_level_source_and_reviewer_provenance():
    first = _item(1, "message-1")
    second = _item(2, "message-2")
    # A repeated sequence produces the eCTD4-015 finding.
    duplicate = _item(2, "message-2b")
    context = build_admitted_history_context(
        [first, second, duplicate], application_id="app-1",
        completeness_attestation="Reviewed all supplied application sequences and attest this set is complete.",
    )
    result = evaluate_v4_admitted_history(context)
    sequence_findings = [row for row in result.finding_evidence if row.finding.rule_id == "eCTD4-015"]
    assert len(sequence_findings) == 1
    evidence = sequence_findings[0]
    assert set(evidence.evidence_ids) == {
        "decision-message-1", "decision-message-2", "decision-message-2b"
    }
    assert len(evidence.source_sha256s) == 3
    assert len(evidence.normalized_sha256s) == 3
    assert set(evidence.schema_package_sha256s) == {"a" * 64}
    assert set(evidence.reviewer_ids) == {"Reviewer A"}
    assert evidence.completeness_attestation.startswith("Reviewed all supplied")
    assert evidence.finding.rule_id == "eCTD4-015"



def _eu_applicant_scope(**overrides):
    from open_ectd_validator.v4.regional_history_scope import (
        V4HistoryPopulation, V4RegionalHistoryScope,
    )

    values = dict(
        profile_id="EU-ECTD-4.0",
        authority="EMA",
        procedure_scope="Centralised Procedure applicant submissions",
        population=V4HistoryPopulation.APPLICANT_ONLY,
        profile_scope_verified=True,
        source_references=("EU Practical Guidance v1.0, section 1",),
        operator_attestation="All supplied messages belong to the applicant submission population.",
    )
    values.update(overrides)
    return V4RegionalHistoryScope(**values)


def test_scoped_history_withholds_two_way_population_without_sender_partition():
    from open_ectd_validator.v4.regional_history_scope import V4HistoryPopulation

    context = build_admitted_history_context(
        [_item()], application_id="app-1",
        completeness_attestation="Reviewed the complete selected history.",
    )
    result = evaluate_v4_scoped_admitted_history(
        context, _eu_applicant_scope(population=V4HistoryPopulation.TWO_WAY)
    )
    assert not result.executed
    assert result.findings == ()
    assert result.scope_decision is not None
    assert result.scope_decision.status == "blocked_missing_sender_partition"


def test_scoped_history_requires_both_scope_and_completeness_gates():
    context = build_admitted_history_context(
        [_item()], application_id="app-1"
    )
    result = evaluate_v4_scoped_admitted_history(
        context, _eu_applicant_scope()
    )
    assert not result.executed
    assert result.scope_decision is not None
    assert result.scope_decision.permitted
    assert "completeness attestation" in result.reason


def test_scoped_history_executes_only_after_both_gates_pass():
    context = build_admitted_history_context(
        [_item()], application_id="app-1",
        completeness_attestation="Reviewed the complete selected history.",
    )
    result = evaluate_v4_scoped_admitted_history(
        context, _eu_applicant_scope()
    )
    assert result.executed
    assert result.scope_decision is not None
    assert result.scope_decision.status == "permitted_applicant_only"



def test_registered_profile_entry_point_requires_completeness_and_exact_profile():
    context = build_admitted_history_context(
        [_item()], application_id="app-1",
        completeness_attestation="Reviewed the complete selected Centralised Procedure applicant history.",
    )
    result = evaluate_v4_registered_scoped_admitted_history(
        context,
        "EU-ECTD-4.0-CP-PRACTICAL-GUIDANCE-1.0",
        operator_attestation="All supplied messages belong to the EU Centralised Procedure applicant submission series.",
    )
    assert result.executed
    assert result.scope_decision is not None
    assert result.scope_decision.permitted
    assert result.scope_decision.profile_id == "EU-ECTD-4.0-CP-PRACTICAL-GUIDANCE-1.0"


def test_registered_profile_entry_point_withholds_unknown_profile():
    context = build_admitted_history_context(
        [_item()], application_id="app-1",
        completeness_attestation="Reviewed the complete selected history.",
    )
    result = evaluate_v4_registered_scoped_admitted_history(
        context,
        "EU-ECTD-4.0-MRP",
        operator_attestation="All messages belong to this unverified profile.",
    )
    assert not result.executed
    assert result.findings == ()
    assert result.scope_decision is not None
    assert not result.scope_decision.permitted
