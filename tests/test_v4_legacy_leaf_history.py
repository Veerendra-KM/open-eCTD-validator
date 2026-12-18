from pathlib import Path

from open_ectd_validator.v3_legacy_history_bridge import (
    LEGACY_LEAF_REFERENCE_ROOT,
    V3ActiveLeafReference,
    V3IndexValidationEvidence,
    V3LegacyLeafHistoryIndex,
)
from open_ectd_validator.v4.application_history import snapshot_message
from open_ectd_validator.v4.history_admission import (
    V4HistoryAdmission,
    V4SnapshotVerification,
)
from open_ectd_validator.v4.history_context import (
    V4AdmittedHistoryItem,
    build_admitted_history_context,
)
from open_ectd_validator.v4.legacy_leaf_history import (
    evaluate_v4_admitted_history_with_legacy_leaf_bridge,
)
from open_ectd_validator.v4.models import (
    V4ContextOfUse,
    V4Message,
    V4SubmissionUnit,
)


def _context(*, leaf_id="legacy-a", completeness=True):
    source = Path(__file__)
    message = V4Message(
        message_id="v4-message-1",
        application_id="app-1",
        implementation_guide_version="1.7",
        source_xml=source,
        submission_unit=V4SubmissionUnit(
            submission_unit_id="unit-1",
            sequence_number=1,
            context_of_use=(V4ContextOfUse(
                context_of_use_id="cou-1",
                document_reference_id=f"{LEGACY_LEAF_REFERENCE_ROOT}#{leaf_id}",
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
        application_id="app-1",
        sequence_number=2,
        message_id="v4-message-1",
        submission_unit_id="unit-1",
        source_path=str(source),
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
        decision_id="decision-1",
        decision="prefer_discovered",
        reviewer="Reviewer A",
        rationale="Source and schema evidence reviewed.",
        snapshot_normalized_sha256=snapshot.provenance.normalized_sha256,
        snapshot_source_sha256=source_hash,
        verification=verification,
        reason="Admitted.",
    )
    return build_admitted_history_context(
        [V4AdmittedHistoryItem(snapshot, message, admission)],
        application_id="app-1",
        completeness_attestation=(
            "Reviewed the selected complete application history." if completeness else None
        ),
    )


def _legacy_index(*, active_leaf="legacy-a", complete=True):
    evidence = V3IndexValidationEvidence(
        sequence_number="0001",
        index_sha256="b" * 64,
        schema_or_dtd_id="ICH-v3.2.2-DTD",
        schema_or_dtd_sha256="c" * 64,
        validator_id="controlled-validator",
        evidence_ref="validation-report-0001.xml",
    )
    active = () if active_leaf is None else (
        V3ActiveLeafReference(
            leaf_id=active_leaf,
            sequence_number="0001",
            document_id="doc-1",
            href="m3/a.pdf",
            introduced_in_sequence="0001",
        ),
    )
    return V3LegacyLeafHistoryIndex(
        application_id="app-1",
        submission_root="/controlled/dossier",
        application_association_evidence="reviewed application mapping A-1",
        index_evidence=(evidence,),
        active_leaf_references=active,
        source_index_sha256s=(("0001", "b" * 64),),
        complete=complete,
        issues=() if complete else ("Missing validation evidence.",),
    )


def test_legacy_leaf_resolution_runs_only_after_v4_admission_and_completeness():
    result = evaluate_v4_admitted_history_with_legacy_leaf_bridge(
        _context(completeness=False), {"app-1": _legacy_index()}
    )
    assert not result.executed
    assert result.findings == ()


def test_prior_active_legacy_leaf_resolves_without_finding():
    result = evaluate_v4_admitted_history_with_legacy_leaf_bridge(
        _context(), {"app-1": _legacy_index()}
    )
    assert result.executed
    assert result.findings == ()
    assert result.finding_evidence == ()


def test_unresolved_legacy_leaf_is_error_with_source_validation_provenance():
    result = evaluate_v4_admitted_history_with_legacy_leaf_bridge(
        _context(leaf_id="missing-leaf"),
        {"app-1": _legacy_index(active_leaf=None)},
    )
    assert result.executed
    assert len(result.findings) == 1
    finding = result.findings[0]
    assert finding.rule_id == "eCTD4-080"
    assert finding.severity == "error"
    evidence = result.finding_evidence[0]
    assert evidence.application_association_evidence == "reviewed application mapping A-1"
    assert evidence.validation_evidence_refs == ("validation-report-0001.xml",)
    assert evidence.source_index_sha256s == (("0001", "b" * 64),)
    assert evidence.schema_or_dtd_ids == ("ICH-v3.2.2-DTD",)
    assert evidence.validator_ids == ("controlled-validator",)


def test_missing_or_incomplete_legacy_history_never_becomes_a_pass():
    missing = evaluate_v4_admitted_history_with_legacy_leaf_bridge(_context(), {})
    incomplete = evaluate_v4_admitted_history_with_legacy_leaf_bridge(
        _context(), {"app-1": _legacy_index(complete=False)}
    )
    assert missing.findings[0].severity == "warning"
    assert incomplete.findings[0].severity == "warning"
    assert all(item.rule_id == "eCTD4-080" for item in missing.findings + incomplete.findings)
