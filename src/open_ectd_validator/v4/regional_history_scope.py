"""Explicit regional applicability contract for eCTD v4.0 history evaluation.

This is an operator-declared scope gate, not an automatic regulatory
interpretation engine. It deliberately does not infer message origin from
unverified XML fields. A caller must bind the declaration to a regional
profile, its source evidence and the exact population supplied for evaluation.
"""
from __future__ import annotations

from dataclasses import dataclass
from enum import Enum


class V4HistoryPopulation(str, Enum):
    """Declared message population represented by the supplied history set."""

    APPLICANT_ONLY = "applicant_only"
    TWO_WAY = "two_way"
    UNKNOWN = "unknown"


@dataclass(frozen=True, slots=True)
class V4RegionalHistoryScope:
    """Auditable declaration of the regional scope for one history evaluation."""

    profile_id: str
    authority: str
    procedure_scope: str
    population: V4HistoryPopulation
    profile_scope_verified: bool
    source_references: tuple[str, ...]
    operator_attestation: str
    sender_partition_field: str | None = None
    sender_partition_source: str | None = None


@dataclass(frozen=True, slots=True)
class V4RegionalHistoryScopeDecision:
    """Whether the supplied regional declaration is sufficient to evaluate history."""

    permitted: bool
    status: str
    reason: str
    profile_id: str | None
    population: V4HistoryPopulation


def evaluate_v4_regional_history_scope(
    scope: V4RegionalHistoryScope,
) -> V4RegionalHistoryScopeDecision:
    """Conservatively gate regional history evaluation using explicit evidence.

    Applicant-only histories are permitted only when the profile scope is
    explicitly verified and the operator attests that every supplied message
    belongs to that applicant-issued population. Two-way histories additionally
    require a named sender partition field and a source that defines its
    semantics. This contract does not verify the XML mapping itself.
    """
    profile_id = scope.profile_id.strip()
    population = scope.population

    def blocked(status: str, reason: str) -> V4RegionalHistoryScopeDecision:
        return V4RegionalHistoryScopeDecision(
            False, status, reason, profile_id or None, population
        )

    if not profile_id or not scope.authority.strip() or not scope.procedure_scope.strip():
        return blocked(
            "blocked_missing_profile_scope",
            "A profile ID, authority and procedure scope are required.",
        )
    if not scope.profile_scope_verified:
        return blocked(
            "blocked_unverified_profile_scope",
            "The regional profile's history population has not been verified against its governing guidance.",
        )
    if not scope.source_references or any(not item.strip() for item in scope.source_references):
        return blocked(
            "blocked_missing_source_evidence",
            "At least one non-empty regional source reference is required.",
        )
    if not scope.operator_attestation.strip():
        return blocked(
            "blocked_missing_population_attestation",
            "The operator must attest that the supplied messages match the declared regional population.",
        )
    if population is V4HistoryPopulation.UNKNOWN:
        return blocked(
            "blocked_unknown_population",
            "The message population is unknown; sequence history cannot be evaluated safely.",
        )
    if population is V4HistoryPopulation.TWO_WAY:
        if not scope.sender_partition_field or not scope.sender_partition_field.strip():
            return blocked(
                "blocked_missing_sender_partition",
                "Two-way history requires an explicitly mapped sender/party partition field.",
            )
        if not scope.sender_partition_source or not scope.sender_partition_source.strip():
            return blocked(
                "blocked_missing_sender_partition_source",
                "The sender/party partition field must cite a source defining its meaning.",
            )
        return blocked(
            "blocked_unverified_sender_mapping",
            "A declared sender field is not sufficient: its XML mapping and semantics must be independently verified before two-way history is permitted.",
        )
    if population is V4HistoryPopulation.APPLICANT_ONLY:
        return V4RegionalHistoryScopeDecision(
            True,
            "permitted_applicant_only",
            "The operator-declared applicant-only population is scoped to a verified regional profile and supported by source references. This gate does not independently prove that the supplied messages are complete or applicant-originated.",
            profile_id,
            population,
        )
    return blocked(
        "blocked_unsupported_population",
        "The declared history population is not supported.",
    )
