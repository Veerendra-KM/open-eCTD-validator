"""Evidence contract for reviewer-approved v3-to-v4 Context of Use equivalence.

The crosswalk is deliberately explicit: it does not derive legacy values from
Leaf IDs, filenames, folder names, or document metadata. A supplied digest is
a provenance assertion; this module validates its shape but does not claim to
re-hash an external source unless the caller separately verifies those bytes.
"""
from __future__ import annotations

from dataclasses import dataclass
from hashlib import sha256
import re
from typing import Mapping

_SHA256 = re.compile(r"^[0-9a-f]{64}$")


@dataclass(frozen=True, slots=True)
class V3LegacyContextEquivalenceEvidence:
    """Reviewed mapping of one v3 Leaf to its legacy CoU coding equivalent."""

    application_id: str
    leaf_id: str
    context_of_use_code: str
    context_of_use_code_system: str
    keyword_codes: tuple[tuple[str, str], ...]
    source_evidence_ref: str
    source_evidence_sha256: str
    reviewer_id: str
    review_decision_id: str
    review_decision: str = "accepted"
    source_evidence_bytes: bytes | None = None

    def validate(self, *, application_id: str, leaf_id: str) -> tuple[str, ...]:
        issues: list[str] = []
        if self.application_id != application_id:
            issues.append("Crosswalk application does not match the evaluated application.")
        if self.leaf_id != leaf_id:
            issues.append("Crosswalk Leaf ID does not match the referenced legacy Leaf.")
        if not self.context_of_use_code.strip() or not self.context_of_use_code_system.strip():
            issues.append("Legacy Context of Use code and code system are both required.")
        if not self.keyword_codes:
            issues.append("A complete keyword-code combination is required; an empty mapping is not accepted.")
        if any(not system.strip() or not code.strip() for system, code in self.keyword_codes):
            issues.append("Every keyword must retain both code system and code.")
        if len(set(self.keyword_codes)) != len(self.keyword_codes):
            issues.append("Duplicate keyword code pairs are not permitted.")
        if not self.source_evidence_ref.strip():
            issues.append("A stable source-evidence reference is required.")
        if not _SHA256.fullmatch(self.source_evidence_sha256.lower()):
            issues.append("Source-evidence SHA-256 must be 64 hexadecimal characters.")
        elif self.source_evidence_bytes is None:
            issues.append("Source-evidence bytes must be supplied so the declared digest can be verified.")
        elif sha256(self.source_evidence_bytes).hexdigest() != self.source_evidence_sha256.lower():
            issues.append("Source-evidence bytes do not match the declared SHA-256.")
        if not self.reviewer_id.strip() or not self.review_decision_id.strip():
            issues.append("Reviewer identity and review decision ID are required.")
        if self.review_decision != "accepted":
            issues.append("Only an explicitly accepted reviewer decision can be used.")
        return tuple(issues)


@dataclass(frozen=True, slots=True)
class V3LegacyContextEquivalenceResult:
    status: str
    reason: str
    evidence: V3LegacyContextEquivalenceEvidence | None = None


def evaluate_legacy_context_equivalence(
    *,
    application_id: str,
    leaf_id: str,
    current_code: str | None,
    current_code_system: str | None,
    current_keywords: Mapping[str, str],
    crosswalks: tuple[V3LegacyContextEquivalenceEvidence, ...] | list[V3LegacyContextEquivalenceEvidence],
) -> V3LegacyContextEquivalenceResult:
    """Compare the complete v4 CoU code and keyword-code combination to evidence."""
    matches = [item for item in crosswalks if item.leaf_id == leaf_id]
    if not matches:
        return V3LegacyContextEquivalenceResult(
            "unverified", "No reviewer-approved crosswalk exists for this legacy Leaf."
        )
    if len(matches) != 1:
        return V3LegacyContextEquivalenceResult(
            "conflict", "Multiple crosswalk records exist for this legacy Leaf; equivalence is ambiguous."
        )
    evidence = matches[0]
    issues = evidence.validate(application_id=application_id, leaf_id=leaf_id)
    if issues:
        return V3LegacyContextEquivalenceResult("unverified", " ".join(issues), evidence)
    if not current_code or not current_code_system:
        return V3LegacyContextEquivalenceResult(
            "unverified", "The current Context of Use code or code system is missing.", evidence
        )
    current_pairs = tuple(sorted(
        (str(system), str(code))
        for system, code in (
            (key.split("|", 1)[0], value)
            for key, value in current_keywords.items()
        )
    ))
    legacy_pairs = tuple(sorted(evidence.keyword_codes))
    if (
        current_code != evidence.context_of_use_code
        or current_code_system != evidence.context_of_use_code_system
        or current_pairs != legacy_pairs
    ):
        return V3LegacyContextEquivalenceResult(
            "mismatch",
            "The Context of Use code, code system, or complete keyword-code combination differs from the reviewed legacy equivalent.",
            evidence,
        )
    return V3LegacyContextEquivalenceResult(
        "matched",
        "The Context of Use code, code system, and complete keyword-code combination match the accepted crosswalk.",
        evidence,
    )
