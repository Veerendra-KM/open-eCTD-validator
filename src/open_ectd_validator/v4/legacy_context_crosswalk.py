"""Evidence contract for reviewer-approved v3-to-v4 Context of Use equivalence.

The crosswalk is deliberately explicit: it does not derive legacy values from
Leaf IDs, filenames, folder names, or document metadata. Supplied source bytes
are hashed against the declared digest. This verifies byte integrity, but does
not independently authenticate the reviewer or validate the interpretation.
"""
from __future__ import annotations

from dataclasses import dataclass
from hashlib import sha256
import re
from typing import Mapping, Sequence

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
        string_fields = (
            ("application_id", self.application_id),
            ("leaf_id", self.leaf_id),
            ("context_of_use_code", self.context_of_use_code),
            ("context_of_use_code_system", self.context_of_use_code_system),
            ("source_evidence_ref", self.source_evidence_ref),
            ("source_evidence_sha256", self.source_evidence_sha256),
            ("reviewer_id", self.reviewer_id),
            ("review_decision_id", self.review_decision_id),
            ("review_decision", self.review_decision),
        )
        for field_name, value in string_fields:
            if not isinstance(value, str):
                issues.append(f"{field_name} must be a string.")
        if issues:
            return tuple(issues)

        if self.application_id != application_id:
            issues.append("Crosswalk application does not match the evaluated application.")
        if self.leaf_id != leaf_id:
            issues.append("Crosswalk Leaf ID does not match the referenced legacy Leaf.")
        if not self.context_of_use_code.strip() or not self.context_of_use_code_system.strip():
            issues.append("Legacy Context of Use code and code system are both required.")

        if not isinstance(self.keyword_codes, (tuple, list)) or not self.keyword_codes:
            issues.append("A complete keyword-code combination is required; an empty mapping is not accepted.")
        else:
            normalized_pairs: list[tuple[str, str]] = []
            for pair in self.keyword_codes:
                if not isinstance(pair, (tuple, list)) or len(pair) != 2:
                    issues.append("Every keyword entry must be a code-system/code pair.")
                    continue
                system, code = pair
                if not isinstance(system, str) or not isinstance(code, str):
                    issues.append("Every keyword code system and code must be a string.")
                    continue
                if not system.strip() or not code.strip():
                    issues.append("Every keyword must retain both code system and code.")
                normalized_pairs.append((system, code))

        if not self.source_evidence_ref.strip():
            issues.append("A stable source-evidence reference is required.")
        digest = self.source_evidence_sha256.lower()
        if not _SHA256.fullmatch(digest):
            issues.append("Source-evidence SHA-256 must be 64 hexadecimal characters.")
        elif not isinstance(self.source_evidence_bytes, bytes):
            issues.append("Source-evidence bytes must be supplied so the declared digest can be verified.")
        elif sha256(self.source_evidence_bytes).hexdigest() != digest:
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
    current_keywords: Mapping[str, str] | None = None,
    current_keyword_pairs: Sequence[tuple[str, str]] | None = None,
    crosswalks: tuple[V3LegacyContextEquivalenceEvidence, ...] | list[V3LegacyContextEquivalenceEvidence] = (),
) -> V3LegacyContextEquivalenceResult:
    """Compare the complete v4 CoU code and keyword-code combination to evidence."""
    if not isinstance(leaf_id, str) or not isinstance(application_id, str):
        return V3LegacyContextEquivalenceResult(
            "unverified", "Application ID and legacy Leaf ID must be strings."
        )
    if not isinstance(crosswalks, (tuple, list)):
        return V3LegacyContextEquivalenceResult(
            "unverified", "Crosswalk records must be supplied as a list or tuple."
        )
    if any(not isinstance(item, V3LegacyContextEquivalenceEvidence) for item in crosswalks):
        return V3LegacyContextEquivalenceResult(
            "unverified", "One or more crosswalk records have an unsupported data type."
        )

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
    if not isinstance(current_code, str) or not current_code.strip() or not isinstance(current_code_system, str) or not current_code_system.strip():
        return V3LegacyContextEquivalenceResult(
            "unverified", "The current Context of Use code or code system is missing or invalid.", evidence
        )
    current_pairs: list[tuple[str, str]] = []
    if current_keyword_pairs is not None:
        if not isinstance(current_keyword_pairs, (tuple, list)):
            return V3LegacyContextEquivalenceResult("unverified", "Current keyword pairs must be supplied as an ordered sequence.", evidence)
        for pair in current_keyword_pairs:
            if not isinstance(pair, (tuple, list)) or len(pair) != 2:
                return V3LegacyContextEquivalenceResult("unverified", "Every current keyword pair must contain code and code system.", evidence)
            code, system = pair
            if not isinstance(code, str) or not isinstance(system, str) or not code.strip() or not system.strip():
                return V3LegacyContextEquivalenceResult("unverified", "Current keyword code systems and codes cannot be empty.", evidence)
            current_pairs.append((system, code))
    elif isinstance(current_keywords, Mapping):
        for key, value in current_keywords.items():
            if not isinstance(key, str) or "|" not in key or not isinstance(value, str):
                return V3LegacyContextEquivalenceResult("unverified", "Current keyword entries must use code-system|key keys and string codes.", evidence)
            system = key.split("|", 1)[0]
            if not system.strip() or not value.strip():
                return V3LegacyContextEquivalenceResult("unverified", "Current keyword code systems and codes cannot be empty.", evidence)
            current_pairs.append((system, value))
    else:
        return V3LegacyContextEquivalenceResult("unverified", "Current keyword codes must be supplied as coded pairs or a mapping.", evidence)
    legacy_pairs = tuple(sorted(evidence.keyword_codes))
    if (
        current_code != evidence.context_of_use_code
        or current_code_system != evidence.context_of_use_code_system
        or tuple(sorted(current_pairs)) != legacy_pairs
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
