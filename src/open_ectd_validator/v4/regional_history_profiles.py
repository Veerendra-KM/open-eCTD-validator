"""Reviewed, versioned regional profiles for eCTD v4 history scoping.

The registry is an applicability aid, not a source-package signature verifier.
Only explicitly approved, narrowly bounded profiles may open the applicant-only
history gate. Two-way and unknown populations remain blocked.
"""
from __future__ import annotations

from dataclasses import dataclass
from datetime import date
from types import MappingProxyType
from typing import Mapping

from .regional_history_scope import (
    V4HistoryPopulation,
    V4RegionalHistoryScope,
)


@dataclass(frozen=True, slots=True)
class V4RegionalHistoryProfile:
    profile_id: str
    authority: str
    procedure_scope: str
    population: V4HistoryPopulation
    source_title: str
    source_version: str
    source_url: str
    source_reviewed_on: str
    review_status: str
    approved_for_scope_gate: bool
    review_note: str

    def __post_init__(self) -> None:
        if not isinstance(self.population, V4HistoryPopulation):
            raise ValueError("Regional history profile population must use V4HistoryPopulation.")
        required = (
            self.profile_id, self.authority, self.procedure_scope,
            self.source_title, self.source_version, self.source_url,
            self.source_reviewed_on, self.review_status, self.review_note,
        )
        if any(not value.strip() for value in required):
            raise ValueError("Regional history profile metadata must be non-empty.")
        if not self.source_url.startswith("https://"):
            raise ValueError("Regional history profile sources must use HTTPS URLs.")
        try:
            date.fromisoformat(self.source_reviewed_on)
        except ValueError as exc:
            raise ValueError("source_reviewed_on must be an ISO date.") from exc
        if self.review_status not in {"draft", "reviewed", "withdrawn"}:
            raise ValueError("Unsupported regional history profile review status.")
        if self.approved_for_scope_gate and (
            self.review_status != "reviewed"
            or self.population is not V4HistoryPopulation.APPLICANT_ONLY
        ):
            raise ValueError("Only reviewed applicant-only profiles may be approved; two-way profiles require verified sender mapping.")

    def to_scope(self, operator_attestation: str) -> V4RegionalHistoryScope:
        """Build a scope declaration from this immutable registry record."""
        return V4RegionalHistoryScope(
            profile_id=self.profile_id,
            authority=self.authority,
            procedure_scope=self.procedure_scope,
            population=self.population,
            profile_scope_verified=(
                self.review_status == "reviewed"
                and self.approved_for_scope_gate
            ),
            source_references=(
                f"{self.source_title} {self.source_version}: {self.source_url}",
            ),
            operator_attestation=operator_attestation,
        )


class V4RegionalHistoryProfileRegistry:
    """Read-only lookup of source-reviewed, explicitly bounded profiles."""

    def __init__(self, profiles: tuple[V4RegionalHistoryProfile, ...]):
        indexed: dict[str, V4RegionalHistoryProfile] = {}
        for profile in profiles:
            key = profile.profile_id.strip()
            if not key:
                raise ValueError("Regional history profile IDs must be non-empty.")
            if key in indexed:
                raise ValueError(f"Duplicate regional history profile ID: {key}")
            if profile.population is V4HistoryPopulation.TWO_WAY and profile.approved_for_scope_gate:
                raise ValueError("Two-way profiles cannot be approved without verified sender mapping.")
            indexed[key] = profile
        self._profiles: Mapping[str, V4RegionalHistoryProfile] = MappingProxyType(indexed)

    def get(self, profile_id: str) -> V4RegionalHistoryProfile | None:
        return self._profiles.get(profile_id.strip())

    def all_profiles(self) -> tuple[V4RegionalHistoryProfile, ...]:
        return tuple(self._profiles[key] for key in sorted(self._profiles))


BUILTIN_V4_REGIONAL_HISTORY_PROFILES = V4RegionalHistoryProfileRegistry((
    V4RegionalHistoryProfile(
        profile_id="FDA-ECTD-4.0-REGIONAL-IG-1.9",
        authority="US Food and Drug Administration",
        procedure_scope="FDA eCTD v4.0 applicant submissions under Regional Module 1 IG v1.9",
        population=V4HistoryPopulation.APPLICANT_ONLY,
        source_title="FDA Regional eCTD v4.0 Module 1 Implementation Guide",
        source_version="v1.9 (August 2026)",
        source_url="https://www.fda.gov/media/194432/download",
        source_reviewed_on="2026-12-17",
        review_status="reviewed",
        approved_for_scope_gate=True,
        review_note="Bounded to applicant submission scope; the reviewed change history records removal of two-way communication elements in v1.3. Recheck on every source revision.",
    ),
    V4RegionalHistoryProfile(
        profile_id="PMDA-JP-ECTD-4.0-IG-1.6.0",
        authority="Japan PMDA",
        procedure_scope="Japan applicant-to-authority eCTD v4.0 submissions under JP IG v1.6.0",
        population=V4HistoryPopulation.APPLICANT_ONLY,
        source_title="PMDA Japan eCTD v4.0 Implementation Guide",
        source_version="v1.6.0 (March 2025)",
        source_url="https://www.pmda.go.jp/files/000274378.pdf",
        source_reviewed_on="2026-12-17",
        review_status="reviewed",
        approved_for_scope_gate=True,
        review_note="Bounded to the applicant-to-authority scope stated by the reviewed guide. Domestic package checks remain separately pending.",
    ),
    V4RegionalHistoryProfile(
        profile_id="EU-ECTD-4.0-CP-PRACTICAL-GUIDANCE-1.0",
        authority="European Medicines Agency",
        procedure_scope="EU Centralised Procedure applicant submissions within Practical Guidance v1.0",
        population=V4HistoryPopulation.APPLICANT_ONLY,
        source_title="EU eCTD v4.0 Practical Guidance",
        source_version="v1.0 (December 2025)",
        source_url="https://esubmission.ema.europa.eu/eCTD%20NMV/docs/EU%20eCTD%20v4.0%20Practical%20Guidance%20v1.pdf",
        source_reviewed_on="2026-12-17",
        review_status="reviewed",
        approved_for_scope_gate=True,
        review_note="Strictly Centralised Procedure applicant workflow. Do not extrapolate to MRP, DCP, NP, authority-originated messages or future procedures.",
    ),
))


def resolve_v4_regional_history_profile(
    profile_id: str,
    registry: V4RegionalHistoryProfileRegistry = BUILTIN_V4_REGIONAL_HISTORY_PROFILES,
) -> V4RegionalHistoryProfile | None:
    """Resolve an exact, reviewed profile ID; no fuzzy authority matching."""
    return registry.get(profile_id)


def build_v4_registered_history_scope(
    profile_id: str,
    *,
    operator_attestation: str,
    registry: V4RegionalHistoryProfileRegistry = BUILTIN_V4_REGIONAL_HISTORY_PROFILES,
) -> V4RegionalHistoryScope:
    """Return a registry-derived scope; unknown IDs become fail-closed scopes."""
    profile = resolve_v4_regional_history_profile(profile_id, registry)
    if profile is None:
        return V4RegionalHistoryScope(
            profile_id=profile_id,
            authority="",
            procedure_scope="",
            population=V4HistoryPopulation.UNKNOWN,
            profile_scope_verified=False,
            source_references=(),
            operator_attestation=operator_attestation,
        )
    return profile.to_scope(operator_attestation)
