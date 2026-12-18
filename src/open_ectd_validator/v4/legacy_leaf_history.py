"""Explicit v3.2.2 Leaf Reference bridge for admitted v4.0 history.

This adapter composes the existing v4 admission/completeness gates with the
separate evidence-gated v3.2.2 history index. It never treats a parsed v3
index.xml as official DTD validation and never mutates either submission.
"""
from __future__ import annotations

from dataclasses import dataclass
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
) -> V4LegacyLeafHistoryEvaluation:
    """Evaluate admitted v4 history and resolve any v3 Leaf References.

    Keys in legacy_indexes must be the exact v4 application IDs. A missing
    or incomplete v3 index produces a warning and never a pass. A complete,
    evidence-gated index that cannot resolve a reference to exactly one active
    Leaf produces an error. The ordinary evaluator admission and completeness
    gates run first; this function cannot bypass them.
    """
    base = evaluate_v4_admitted_history(context)
    if not base.executed:
        return V4LegacyLeafHistoryEvaluation(base, (), ())

    findings: list[V4Finding] = []
    evidence_rows: list[V4LegacyLeafFindingEvidence] = []
    prefix = LEGACY_LEAF_REFERENCE_ROOT + "#"

    for message in context.messages:
        for cou in message.submission_unit.context_of_use:
            identifier = cou.document_reference_id or ""
            if not identifier.startswith(prefix):
                continue

            index = legacy_indexes.get(context.application_id)
            if index is None:
                finding = V4Finding(
                    "eCTD4-080", "warning",
                    "Legacy v3.2.2 Leaf Reference was not evaluated because no "
                    "application-matched, evidence-gated v3 history index was supplied.",
                    context_of_use_id=cou.context_of_use_id or None,
                    document_id=identifier,
                )
                evidence = V4LegacyLeafFindingEvidence(
                    finding, context.application_id, None, (), (), (), (), ()
                )
            else:
                resolution = resolve_v4_legacy_leaf_reference(
                    index, identifier, application_id=context.application_id
                )
                if resolution.prior_active:
                    continue
                severity = "warning" if resolution.status == "incomplete_history" else "error"
                finding = V4Finding(
                    "eCTD4-080", severity,
                    "Legacy v3.2.2 Leaf Reference could not be confirmed as uniquely "
                    f"prior-active ({resolution.status}): {resolution.reason}",
                    context_of_use_id=cou.context_of_use_id or None,
                    document_id=identifier,
                )
                evidence = V4LegacyLeafFindingEvidence(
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
                )
            findings.append(finding)
            evidence_rows.append(evidence)

    return V4LegacyLeafHistoryEvaluation(
        history_evaluation=base,
        findings=tuple(findings),
        finding_evidence=tuple(evidence_rows),
    )
