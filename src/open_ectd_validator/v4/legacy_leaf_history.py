"""Explicit v3.2.2 Leaf Reference bridge for admitted v4.0 history.

The v3 Leaf index contains document-history evidence, not v4 Context of Use
group metadata. This adapter therefore evaluates only the historical-existence
parts of eCTD4-080 and eCTD4-026, and never treats a documentReference as either
of those rule subjects. It never mutates either submission.
"""
from __future__ import annotations

from dataclasses import dataclass, replace
from typing import Mapping

from ..v3_legacy_history_bridge import (
    LEGACY_LEAF_REFERENCE_ROOT,
    V3LegacyLeafHistoryIndex,
    resolve_v4_legacy_leaf_reference,
)
from .history_context import (
    V4AdmittedHistoryContext,
    V4AdmittedHistoryEvaluation,
    evaluate_v4_admitted_history,
)
from .lifecycle import V4Finding
from .legacy_context_crosswalk import (
    V3LegacyContextEquivalenceEvidence,
    evaluate_legacy_context_equivalence,
)


@dataclass(frozen=True, slots=True)
class V4LegacyLeafFindingEvidence:
    """Source evidence retained for one legacy Leaf Reference decision."""

    finding: V4Finding
    application_id: str
    application_association_evidence: str | None
    validation_evidence_refs: tuple[str, ...]
    source_index_sha256s: tuple[tuple[str, str], ...]
    schema_or_dtd_ids: tuple[str, ...]
    schema_or_dtd_sha256s: tuple[str, ...]
    validator_ids: tuple[str, ...]
    crosswalk_source_evidence_ref: str | None = None
    crosswalk_source_evidence_sha256: str | None = None
    crosswalk_reviewer_id: str | None = None
    crosswalk_review_decision_id: str | None = None


@dataclass(frozen=True, slots=True)
class V4LegacyLeafHistoryEvaluation:
    """Combined v4 admitted-history result and legacy Leaf Reference checks."""

    history_evaluation: V4AdmittedHistoryEvaluation
    findings: tuple[V4Finding, ...]
    finding_evidence: tuple[V4LegacyLeafFindingEvidence, ...]

    @property
    def executed(self) -> bool:
        return self.history_evaluation.executed


def evaluate_v4_admitted_history_with_legacy_leaf_bridge(
    context: V4AdmittedHistoryContext,
    legacy_indexes: Mapping[str, V3LegacyLeafHistoryIndex],
    legacy_context_crosswalks: tuple[V3LegacyContextEquivalenceEvidence, ...] = (),
) -> V4LegacyLeafHistoryEvaluation:
    """Evaluate the legacy Leaf portions of eCTD4-080 and eCTD4-026.

    eCTD4-080 applies to a suspended Context of Use identifier. eCTD4-026
    applies to Related Context of Use identifiers. A prior-active Leaf proves
    existence for eCTD4-026, but this index has no v3 context-group metadata,
    so eCTD4-025 is evaluated only when a unique accepted reviewer crosswalk is supplied.

    documentReference identifiers are deliberately not evaluated here:
    eCTD4-080 is not a documentReference rule. The ordinary v4 admission and
    completeness gates run first and cannot be bypassed.
    """
    prefix = LEGACY_LEAF_REFERENCE_ROOT + "#"
    base = evaluate_v4_admitted_history(context)
    if not base.executed:
        return V4LegacyLeafHistoryEvaluation(base, (), ())

    # Replace the lifecycle engine's deliberately conservative "external
    # history not loaded" warnings for the exact legacy references evaluated
    # below. Keep unrelated findings and their evidence rows unchanged.
    suspended_legacy_ids = {
        cou.context_of_use_id
        for message in context.messages
        for cou in message.submission_unit.context_of_use
        if (cou.status_code or "").strip().lower() == "suspended"
        and (cou.context_of_use_id or "").startswith(prefix)
    }
    related_context_ids = {
        cou.context_of_use_id
        for message in context.messages
        for cou in message.submission_unit.context_of_use
        if any(item.startswith(prefix) for item in cou.related_context_of_use_ids)
    }
    retained = [
        (finding, evidence)
        for finding, evidence in zip(base.findings, base.finding_evidence)
        if not (
            finding.rule_id == "eCTD4-080"
            and finding.context_of_use_id in suspended_legacy_ids
            and "forward-compatibility Leaf Reference" in finding.message
        )
        and not (
            finding.rule_id == "eCTD4-026"
            and finding.context_of_use_id in related_context_ids
            and "forward-compatibility Leaf Reference" in finding.message
        )
    ]
    base = replace(
        base,
        findings=tuple(item[0] for item in retained),
        finding_evidence=tuple(item[1] for item in retained),
    )

    findings: list[V4Finding] = []
    evidence_rows: list[V4LegacyLeafFindingEvidence] = []
    index = legacy_indexes.get(context.application_id)

    def record(
        *,
        rule_id: str,
        severity: str,
        message: str,
        context_of_use_id: str | None,
        identifier: str,
    ) -> None:
        finding = V4Finding(
            rule_id,
            severity,
            message,
            context_of_use_id=context_of_use_id,
            document_id=identifier,
        )
        findings.append(finding)
        if index is None:
            evidence_rows.append(V4LegacyLeafFindingEvidence(
                finding, context.application_id, None, (), (), (), (), ()
            ))
        else:
            evidence_rows.append(V4LegacyLeafFindingEvidence(
                finding=finding,
                application_id=index.application_id,
                application_association_evidence=index.application_association_evidence,
                validation_evidence_refs=tuple(
                    item.evidence_ref for item in index.index_evidence
                ),
                source_index_sha256s=index.source_index_sha256s,
                schema_or_dtd_ids=tuple(
                    item.schema_or_dtd_id for item in index.index_evidence
                ),
                schema_or_dtd_sha256s=tuple(
                    item.schema_or_dtd_sha256 for item in index.index_evidence
                ),
                validator_ids=tuple(
                    item.validator_id for item in index.index_evidence
                ),
            ))

    def evaluate_reference(
        identifier: str,
        *,
        rule_id: str,
        context_of_use_id: str | None,
    ) -> None:
        if not identifier.startswith(prefix):
            return
        if index is None:
            record(
                rule_id=rule_id,
                severity="warning",
                message=(
                    "Legacy v3.2.2 Leaf Reference was not evaluated because no "
                    "application-matched, evidence-gated v3 history index was supplied."
                ),
                context_of_use_id=context_of_use_id,
                identifier=identifier,
            )
            return

        resolution = resolve_v4_legacy_leaf_reference(
            index, identifier, application_id=context.application_id
        )
        if resolution.status == "incomplete_history":
            record(
                rule_id=rule_id,
                severity="warning",
                message=(
                    f"Legacy Leaf history could not be evaluated ({resolution.status}): "
                    f"{resolution.reason}"
                ),
                context_of_use_id=context_of_use_id,
                identifier=identifier,
            )
            return
        if not resolution.prior_active:
            record(
                rule_id=rule_id,
                severity="error",
                message=(
                    f"Legacy Leaf Reference is not uniquely prior-active "
                    f"({resolution.status}): {resolution.reason}"
                ),
                context_of_use_id=context_of_use_id,
                identifier=identifier,
            )
            return
        if rule_id == "eCTD4-026":
            leaf_id = identifier[len(prefix):]
            equivalence = evaluate_legacy_context_equivalence(
                application_id=context.application_id,
                leaf_id=leaf_id,
                current_code=next((
                    cou.code for message in context.messages
                    for cou in message.submission_unit.context_of_use
                    if cou.context_of_use_id == context_of_use_id
                ), None),
                current_code_system=next((
                    cou.code_system for message in context.messages
                    for cou in message.submission_unit.context_of_use
                    if cou.context_of_use_id == context_of_use_id
                ), None),
                current_keywords=next((
                    cou.keywords for message in context.messages
                    for cou in message.submission_unit.context_of_use
                    if cou.context_of_use_id == context_of_use_id
                ), {}),
                crosswalks=legacy_context_crosswalks,
            )
            if equivalence.status == "matched":
                continue
            record(
                rule_id="eCTD4-025",
                severity="error" if equivalence.status == "mismatch" else "warning",
                message=(
                    f"Related Context of Use legacy equivalence is {equivalence.status}: "
                    f"{equivalence.reason}"
                ),
                context_of_use_id=context_of_use_id,
                identifier=identifier,
            )
            if equivalence.evidence is not None:
                evidence_rows[-1] = replace(
                    evidence_rows[-1],
                    crosswalk_source_evidence_ref=equivalence.evidence.source_evidence_ref,
                    crosswalk_source_evidence_sha256=equivalence.evidence.source_evidence_sha256,
                    crosswalk_reviewer_id=equivalence.evidence.reviewer_id,
                    crosswalk_review_decision_id=equivalence.evidence.review_decision_id,
                )

    for message in context.messages:
        for cou in message.submission_unit.context_of_use:
            # eCTD4-080 is about the identifier of a Context of Use being
            # suspended, not its derivedFrom/documentReference identifier.
            if (cou.status_code or "").strip().lower() == "suspended":
                evaluate_reference(
                    cou.context_of_use_id,
                    rule_id="eCTD4-080",
                    context_of_use_id=cou.context_of_use_id or None,
                )

            # eCTD4-026 is about each Related Context of Use identifier.
            for related_id in cou.related_context_of_use_ids:
                evaluate_reference(
                    related_id,
                    rule_id="eCTD4-026",
                    context_of_use_id=cou.context_of_use_id or None,
                )

    return V4LegacyLeafHistoryEvaluation(
        history_evaluation=base,
        findings=tuple(findings),
        finding_evidence=tuple(evidence_rows),
    )
