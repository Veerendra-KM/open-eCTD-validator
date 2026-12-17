"""Explicit bridge from source-revalidated admissions to v4.0 history evaluation.

The ordinary message evaluator never reads an admission ledger. Callers must
supply the exact in-memory message, snapshot and admission triple. A separate
operator completeness attestation is required before historical messages are
eligible for evaluation; admission of individual files alone is not proof of
complete application history.
"""
from __future__ import annotations

from dataclasses import dataclass, replace
from typing import Iterable

from .application_history import V4ApplicationSnapshot, snapshot_message, validate_snapshot_integrity
from .history_admission import V4HistoryAdmission
from .lifecycle import V4Finding, validate_v4_history_rules
from .models import V4Message
from .regional_history_scope import (
    V4RegionalHistoryScope,
    V4RegionalHistoryScopeDecision,
    evaluate_v4_regional_history_scope,
)


@dataclass(frozen=True, slots=True)
class V4AdmittedHistoryItem:
    snapshot: V4ApplicationSnapshot
    message: V4Message
    admission: V4HistoryAdmission


@dataclass(frozen=True, slots=True)
class V4AdmittedHistoryContext:
    application_id: str
    items: tuple[V4AdmittedHistoryItem, ...]
    completeness_attestation: str | None

    @property
    def complete(self) -> bool:
        return bool(self.completeness_attestation and self.completeness_attestation.strip())

    @property
    def evidence_ids(self) -> tuple[str, ...]:
        return tuple(item.admission.decision_id for item in self.items)

    @property
    def messages(self) -> tuple[V4Message, ...]:
        return tuple(item.message for item in self.items)


@dataclass(frozen=True, slots=True)
class V4HistoryFindingEvidence:
    """Rule-level link from a history finding to its admitted source evidence."""

    finding: V4Finding
    evidence_ids: tuple[str, ...]
    source_sha256s: tuple[str, ...]
    normalized_sha256s: tuple[str, ...]
    schema_package_sha256s: tuple[str, ...]
    reviewer_ids: tuple[str, ...]
    completeness_attestation: str


@dataclass(frozen=True, slots=True)
class V4AdmittedHistoryEvaluation:
    application_id: str
    executed: bool
    findings: tuple[V4Finding, ...]
    evidence_ids: tuple[str, ...]
    reason: str
    finding_evidence: tuple[V4HistoryFindingEvidence, ...] = ()
    scope_decision: V4RegionalHistoryScopeDecision | None = None


def build_admitted_history_context(
    items: Iterable[V4AdmittedHistoryItem],
    *,
    application_id: str,
    completeness_attestation: str | None = None,
) -> V4AdmittedHistoryContext:
    """Validate and freeze the exact admitted message set for one application.

    The attestation is an explicit operator assertion that the supplied
    admitted set represents the complete history needed for the intended
    evaluation. This API does not independently prove dossier completeness.
    """
    supplied = tuple(items)
    if not application_id.strip():
        raise ValueError("A non-empty application ID is required.")
    if not supplied:
        raise ValueError("At least one admitted history item is required.")

    seen: set[tuple[int | None, str]] = set()
    for item in supplied:
        snapshot = item.snapshot
        admission = item.admission
        validate_snapshot_integrity(snapshot)
        if not admission.admitted:
            raise ValueError("Unadmitted evidence cannot enter the evaluator context.")
        if (
            admission.decision not in {"prefer_discovered", "retain_stored"}
            or not admission.decision_id.strip()
            or not admission.reviewer.strip()
            or not admission.rationale.strip()
        ):
            raise ValueError("Admission must retain a valid reviewer decision ID, reviewer and rationale.")
        verification = admission.verification
        if not verification.verified:
            raise ValueError("Evidence without successful source verification cannot enter the evaluator context.")
        if (
            not verification.source_path
            or len(verification.schema_package_sha256) != 64
            or any(character not in "0123456789abcdef" for character in verification.schema_package_sha256.lower())
        ):
            raise ValueError("Verification must retain a source path and valid schema-package SHA-256.")
        if snapshot.application_id != application_id or item.message.application_id != application_id:
            raise ValueError("Cross-application historical evidence is not permitted.")
        recomputed = snapshot_message(item.message)
        if recomputed != snapshot:
            raise ValueError("Supplied message does not reproduce the admitted snapshot and provenance.")
        if (
            admission.snapshot_normalized_sha256 != snapshot.provenance.normalized_sha256
            or admission.snapshot_source_sha256 != snapshot.provenance.source_sha256
            or verification.actual_source_sha256 != snapshot.provenance.source_sha256
            or verification.actual_normalized_sha256 != snapshot.provenance.normalized_sha256
            or verification.application_id != snapshot.application_id
            or verification.sequence_number != snapshot.sequence_number
            or verification.message_id != snapshot.message_id
            or verification.submission_unit_id != snapshot.submission_unit_id
        ):
            raise ValueError("Admission verification fingerprints or identity do not match the supplied snapshot.")
        identity = (snapshot.sequence_number, snapshot.message_id)
        if identity in seen:
            raise ValueError("Duplicate sequence/message identity in admitted history context.")
        seen.add(identity)

    ordered = tuple(sorted(
        supplied,
        key=lambda item: (
            item.snapshot.sequence_number is None,
            item.snapshot.sequence_number if item.snapshot.sequence_number is not None else 0,
            item.snapshot.message_id,
        ),
    ))
    attestation = completeness_attestation.strip() if completeness_attestation else None
    return V4AdmittedHistoryContext(
        application_id=application_id,
        items=ordered,
        completeness_attestation=attestation or None,
    )


def evaluate_v4_admitted_history(
    context: V4AdmittedHistoryContext,
) -> V4AdmittedHistoryEvaluation:
    """Evaluate only a complete, explicitly attested admitted history context.

    Individual file admission is not sufficient to establish application
    history completeness. Without an attestation, no Appendix 2 history rule
    is executed and no pass is inferred.
    """
    if not context.complete:
        return V4AdmittedHistoryEvaluation(
            application_id=context.application_id,
            executed=False,
            findings=(),
            evidence_ids=context.evidence_ids,
            reason=(
                "History evaluation was withheld: admitted snapshots are present, "
                "but no operator completeness attestation was supplied."
            ),
        )
    findings = validate_v4_history_rules(context.messages)
    evidence_ids = context.evidence_ids
    source_hashes = tuple(item.snapshot.provenance.source_sha256 or "" for item in context.items)
    normalized_hashes = tuple(item.snapshot.provenance.normalized_sha256 for item in context.items)
    schema_hashes = tuple(item.admission.verification.schema_package_sha256 for item in context.items)
    reviewer_ids = tuple(item.admission.reviewer for item in context.items)
    finding_evidence = tuple(
        V4HistoryFindingEvidence(
            finding=finding,
            evidence_ids=evidence_ids,
            source_sha256s=source_hashes,
            normalized_sha256s=normalized_hashes,
            schema_package_sha256s=schema_hashes,
            reviewer_ids=reviewer_ids,
            completeness_attestation=context.completeness_attestation or "",
        )
        for finding in findings
    )
    return V4AdmittedHistoryEvaluation(
        application_id=context.application_id,
        executed=True,
        findings=findings,
        evidence_ids=evidence_ids,
        reason=(
            "History rules were evaluated against the explicitly admitted message set. "
            "The evidence IDs identify the reviewer decisions supporting this input; "
            "the completeness attestation remains an operator assertion, not an "
            "independent proof that no historical submissions are missing."
        ),
        finding_evidence=finding_evidence,
    )



def evaluate_v4_scoped_admitted_history(
    context: V4AdmittedHistoryContext,
    scope: V4RegionalHistoryScope,
) -> V4AdmittedHistoryEvaluation:
    """Evaluate admitted history only after regional population scope passes.

    This is the recommended entry point when a regional profile is known.
    It composes the regional scope gate with the existing completeness gate.
    A permitted scope is still an operator declaration, not proof of message
    origin or dossier completeness.
    """
    decision = evaluate_v4_regional_history_scope(scope)
    if not decision.permitted:
        return V4AdmittedHistoryEvaluation(
            application_id=context.application_id,
            executed=False,
            findings=(),
            evidence_ids=context.evidence_ids,
            reason=f"History evaluation was withheld by regional scope gate: {decision.reason}",
            scope_decision=decision,
        )
    result = evaluate_v4_admitted_history(context)
    return replace(result, scope_decision=decision)



def evaluate_v4_registered_scoped_admitted_history(
    context: V4AdmittedHistoryContext,
    profile_id: str,
    *,
    operator_attestation: str,
) -> V4AdmittedHistoryEvaluation:
    """Evaluate using an exact built-in reviewed regional profile ID.

    Unknown profile IDs fail closed. The operator must still attest that the
    supplied messages belong to the registered population, and the separate
    completeness attestation on the context remains mandatory.
    """
    from .regional_history_profiles import build_v4_registered_history_scope

    scope = build_v4_registered_history_scope(
        profile_id,
        operator_attestation=operator_attestation,
    )
    return evaluate_v4_scoped_admitted_history(context, scope)
