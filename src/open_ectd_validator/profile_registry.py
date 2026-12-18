"""Exact-ID registry and coverage inventory for authority validation profiles.

This registry discovers versioned YAML manifests without treating profile
presence as proof of regulatory completeness. Coverage summaries preserve the
manifest's declared status for each rule and keep generic checks separate from
regulatory criteria.
"""
from __future__ import annotations

import re
from collections import Counter
from dataclasses import dataclass
from pathlib import Path
from types import MappingProxyType
from typing import Iterable, Mapping

from .profiles import ValidationProfile, load_profile


_PROFILE_FILENAME = re.compile(
    r"^[a-z0-9]+(?:_[a-z0-9]+)*_ectd_(?:[0-9]+_[0-9]+|[0-9]+_[0-9]+_[0-9]+)\.yaml$",
    re.IGNORECASE,
)


@dataclass(frozen=True, slots=True)
class ProfileCoverageSummary:
    """A transparent inventory of declared rule statuses, not a pass score."""

    profile_id: str
    authority: str
    ectd_version: str
    module_1_version: str
    source_count: int
    total_rule_count: int
    regulatory_rule_count: int
    generic_rule_count: int
    all_rule_status_counts: Mapping[str, int]
    regulatory_rule_status_counts: Mapping[str, int]


class ValidationProfileRegistry:
    """Immutable exact-ID registry for loaded authority/version manifests."""

    def __init__(
        self,
        profiles: Iterable[ValidationProfile],
        *,
        source_paths: Mapping[str, str] | None = None,
    ) -> None:
        indexed: dict[str, ValidationProfile] = {}
        for profile in profiles:
            profile_id = profile.profile_id.strip()
            if not profile_id:
                raise ValueError("Validation profile IDs must be non-empty.")
            if profile_id in indexed:
                raise ValueError(f"Duplicate validation profile ID: {profile_id}")
            indexed[profile_id] = profile
        self._profiles = MappingProxyType(indexed)
        self._source_paths = MappingProxyType(dict(source_paths or {}))

    @classmethod
    def from_directory(cls, directory: str | Path) -> "ValidationProfileRegistry":
        """Load recognized authority/version profile manifests in filename order.

        Package manifests and other YAML configuration files are excluded by
        the filename contract; they must not be mistaken for validation profiles.
        """
        root = Path(directory)
        if not root.is_dir():
            raise ValueError(f"Profile directory does not exist: {root}")
        paths = sorted(
            path for path in root.iterdir()
            if path.is_file() and _PROFILE_FILENAME.fullmatch(path.name)
        )
        profiles: list[ValidationProfile] = []
        source_paths: dict[str, str] = {}
        for path in paths:
            profile = load_profile(path)
            profiles.append(profile)
            source_paths[profile.profile_id] = path.name
        return cls(profiles, source_paths=source_paths)

    def get(self, profile_id: str) -> ValidationProfile | None:
        """Resolve an exact profile ID. No authority-name or version guessing."""
        return self._profiles.get(profile_id.strip())

    def require(self, profile_id: str) -> ValidationProfile:
        profile = self.get(profile_id)
        if profile is None:
            raise KeyError(f"Unknown validation profile ID: {profile_id}")
        return profile

    def all_profiles(self) -> tuple[ValidationProfile, ...]:
        return tuple(self._profiles[key] for key in sorted(self._profiles))

    def source_path(self, profile_id: str) -> str | None:
        return self._source_paths.get(profile_id.strip())

    def matching(
        self,
        *,
        authority: str,
        ectd_version: str,
    ) -> tuple[ValidationProfile, ...]:
        """Return all exact authority/version matches; ambiguity is preserved."""
        authority_key = authority.strip().casefold()
        version_key = ectd_version.strip()
        return tuple(
            profile for profile in self.all_profiles()
            if profile.authority.strip().casefold() == authority_key
            and profile.ectd_version.strip() == version_key
        )

    def execute(
        self,
        profile_id: str,
        submission_root: str | Path,
        *,
        handlers=None,
        generic_rule_ids: frozenset[str] = frozenset(),
        options: Mapping[str, object] | None = None,
    ):
        """Execute the exact registered profile through the shared rule engine.

        Import is local to avoid coupling profile discovery to the rule engine.
        The engine's execution ledger still reports unimplemented rules as
        skipped; registry lookup never promotes their status.
        """
        from .rule_engine import execute_profile

        return execute_profile(
            self.require(profile_id),
            submission_root,
            handlers=handlers,
            generic_rule_ids=generic_rule_ids,
            options=options,
        )

    def coverage_summary(self, profile_id: str) -> ProfileCoverageSummary:
        """Summarize declared statuses without promoting pre-checks to full coverage."""
        profile = self.require(profile_id)
        all_counts = Counter(rule.status for rule in profile.rules)
        regulatory = tuple(rule for rule in profile.rules if rule.regulatory_criterion)
        regulatory_counts = Counter(rule.status for rule in regulatory)
        return ProfileCoverageSummary(
            profile_id=profile.profile_id,
            authority=profile.authority,
            ectd_version=profile.ectd_version,
            module_1_version=profile.module_1_version,
            source_count=len(profile.sources),
            total_rule_count=len(profile.rules),
            regulatory_rule_count=len(regulatory),
            generic_rule_count=len(profile.rules) - len(regulatory),
            all_rule_status_counts=MappingProxyType(dict(sorted(all_counts.items()))),
            regulatory_rule_status_counts=MappingProxyType(
                dict(sorted(regulatory_counts.items()))
            ),
        )
