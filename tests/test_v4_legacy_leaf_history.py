from hashlib import sha256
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
from open_ectd_validator.v4.legacy_context_crosswalk import V3LegacyContextEquivalenceEvidence
from open_ectd_validator.v4.legacy_leaf_history import (
    evaluate_v4_admitted_history_with_legacy_leaf_bridge,
)
from open_ectd_validator.v4.models import (
    V4ContextOfUse,
    V4Message,
    V4SubmissionUnit,
)


def _context(
    *,
    cou_id="cou-1",
    status="active",
    related=(),
    document_reference_id="doc-v4",
    completeness=True,
    keywords=None,
    keyword_pairs=None,
):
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
                context_of_use_id=cou_id,
                document_reference_id=document_reference_id,
                code="ich_2.5",
                code_system="2.16.840.1.113883.3.989.2.2.1.1.1",
                keywords=keywords or {},
                keyword_pairs=tuple(keyword_pairs or ()),
                status_code=status,
                related_context_of_use_ids=tuple(related),
            ),),
        ),
    )
    snapshot = snapshot_message(message)
    source_hash = snapshot.provenance.source_sha256
    verification = V4SnapshotVerification(
        status="verified",
        application_id="app-1",
        sequence_number=1,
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


def _evaluate(context, index=None):
    indexes = {} if index is None else {"app-1": index}
    return evaluate_v4_admitted_history_with_legacy_leaf_bridge(context, indexes)


def test_legacy_leaf_resolution_runs_only_after_v4_admission_and_completeness():
    result = _evaluate(_context(
        cou_id=f"{LEGACY_LEAF_REFERENCE_ROOT}#legacy-a",
        status="suspended",
        completeness=False,
    ), _legacy_index())
    assert not result.executed
    assert result.findings == ()


def test_document_reference_leaf_is_not_misclassified_as_rule_080():
    result = _evaluate(_context(
        document_reference_id=f"{LEGACY_LEAF_REFERENCE_ROOT}#legacy-a",
    ), _legacy_index())
    assert result.executed
    assert result.findings == ()
    assert result.finding_evidence == ()


def test_prior_active_leaf_suspension_passes_rule_080():
    result = _evaluate(_context(
        cou_id=f"{LEGACY_LEAF_REFERENCE_ROOT}#legacy-a",
        status="suspended",
    ), _legacy_index())
    assert result.executed
    assert result.findings == ()
    assert all(item.rule_id != "eCTD4-080" for item in result.history_evaluation.findings)


def test_unresolved_suspended_leaf_is_rule_080_error_with_provenance():
    result = _evaluate(_context(
        cou_id=f"{LEGACY_LEAF_REFERENCE_ROOT}#missing-leaf",
        status="suspended",
    ), _legacy_index(active_leaf=None))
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


def test_missing_or_incomplete_history_warns_for_suspended_leaf():
    context = _context(
        cou_id=f"{LEGACY_LEAF_REFERENCE_ROOT}#legacy-a",
        status="suspended",
    )
    missing = _evaluate(context)
    incomplete = _evaluate(context, _legacy_index(complete=False))
    assert missing.findings[0].rule_id == "eCTD4-080"
    assert incomplete.findings[0].rule_id == "eCTD4-080"
    assert missing.findings[0].severity == "warning"
    assert incomplete.findings[0].severity == "warning"


def test_prior_active_related_leaf_remains_warning_until_context_group_is_verified():
    result = _evaluate(_context(
        related=(f"{LEGACY_LEAF_REFERENCE_ROOT}#legacy-a",),
    ), _legacy_index())
    assert len(result.findings) == 1
    assert result.findings[0].rule_id == "eCTD4-025"
    assert result.findings[0].severity == "warning"
    assert "legacy equivalence is unverified" in result.findings[0].message


def test_unresolved_related_leaf_is_rule_026_error():
    result = _evaluate(_context(
        related=(f"{LEGACY_LEAF_REFERENCE_ROOT}#missing-leaf",),
    ), _legacy_index(active_leaf=None))
    assert len(result.findings) == 1
    assert result.findings[0].rule_id == "eCTD4-026"
    assert result.findings[0].severity == "error"

def _crosswalk(*, code="ich_2.5", keywords=None, leaf="legacy-a"):
    source_bytes = b"reviewed migration crosswalk row 1"
    return V3LegacyContextEquivalenceEvidence(
        application_id="app-1",
        leaf_id=leaf,
        context_of_use_code=code,
        context_of_use_code_system="2.16.840.1.113883.3.989.2.2.1.1.1",
        keyword_codes=keywords or (
            ("9.8.7", "final"),
            ("9.8.8", "clinical"),
        ),
        source_evidence_ref="migration-crosswalk.csv#row-1",
        source_evidence_sha256=sha256(source_bytes).hexdigest(),
        reviewer_id="Reviewer A",
        review_decision_id="crosswalk-decision-1",
        review_decision="accepted",
        source_evidence_bytes=source_bytes,
    )


def test_matching_crosswalk_suppresses_only_legacy_025_warning():
    context = _context(
        related=(f"{LEGACY_LEAF_REFERENCE_ROOT}#legacy-a",),
        keywords={"9.8.7|final": "final", "9.8.8|clinical": "clinical"},
    )
    result = evaluate_v4_admitted_history_with_legacy_leaf_bridge(
        context, {"app-1": _legacy_index()}, (_crosswalk(),)
    )
    assert result.executed
    assert not any(item.rule_id == "eCTD4-025" for item in result.findings)
    assert not any(item.rule_id == "eCTD4-026" for item in result.findings)


def test_verified_crosswalk_mismatch_emits_025_error_with_provenance():
    context = _context(
        related=(f"{LEGACY_LEAF_REFERENCE_ROOT}#legacy-a",),
        keywords={"9.8.7|final": "final", "9.8.8|clinical": "clinical"},
    )
    result = evaluate_v4_admitted_history_with_legacy_leaf_bridge(
        context, {"app-1": _legacy_index()}, (_crosswalk(code="different-code"),)
    )
    assert len(result.findings) == 1
    finding = result.findings[0]
    assert finding.rule_id == "eCTD4-025"
    assert finding.severity == "error"
    evidence = result.finding_evidence[0]
    assert evidence.crosswalk_source_evidence_ref == "migration-crosswalk.csv#row-1"
    assert evidence.crosswalk_reviewer_id == "Reviewer A"
    assert evidence.crosswalk_review_decision_id == "crosswalk-decision-1"


def test_keyword_combination_mismatch_emits_025_error():
    context = _context(
        related=(f"{LEGACY_LEAF_REFERENCE_ROOT}#legacy-a",),
        keywords={"9.8.7|final": "final", "9.8.8|clinical": "clinical"},
    )
    result = evaluate_v4_admitted_history_with_legacy_leaf_bridge(
        context,
        {"app-1": _legacy_index()},
        (_crosswalk(keywords=(("9.8.7", "final"),)),),
    )
    assert len(result.findings) == 1
    assert result.findings[0].rule_id == "eCTD4-025"
    assert result.findings[0].severity == "error"


def test_crosswalk_does_not_change_suspended_leaf_080_check():
    context = _context(
        cou_id=f"{LEGACY_LEAF_REFERENCE_ROOT}#missing-leaf",
        status="suspended",
        related=(f"{LEGACY_LEAF_REFERENCE_ROOT}#legacy-a",),
        keywords={"9.8.7|final": "final", "9.8.8|clinical": "clinical"},
    )
    result = evaluate_v4_admitted_history_with_legacy_leaf_bridge(
        context, {"app-1": _legacy_index()}, (_crosswalk(),)
    )
    assert any(item.rule_id == "eCTD4-080" and item.severity == "error" for item in result.findings)
    assert not any(item.rule_id == "eCTD4-025" for item in result.findings)


def test_legacy_crosswalk_uses_lossless_repeated_keyword_pairs_from_parser_model():
    context = _context(
        related=(f"{LEGACY_LEAF_REFERENCE_ROOT}#legacy-a",),
        keywords={"9.8.7|final": "final"},
        keyword_pairs=(("final", "9.8.7"), ("final", "9.8.7")),
    )
    result = evaluate_v4_admitted_history_with_legacy_leaf_bridge(
        context,
        {"app-1": _legacy_index()},
        (_crosswalk(keywords=(("9.8.7", "final"), ("9.8.7", "final"))),),
    )
    assert result.executed
    assert not any(item.rule_id == "eCTD4-025" for item in result.findings)