"""Version-aware OID registry and controlled-vocabulary release comparison.

This module stores only explicitly supplied identifiers and provenance. It does
not infer authority mappings or regulatory equivalence from names or labels.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Iterable

from .controlled_vocabulary import Vocabulary


@dataclass(frozen=True, slots=True)
class OIDRegistration:
    authority: str
    region: str
    vocabulary_id: str
    version: str
    oid: str
    source_name: str | None = None
    source_version: str | None = None
    source_sha256: str | None = None

    def __post_init__(self) -> None:
        required = {
            "authority": self.authority,
            "region": self.region,
            "vocabulary_id": self.vocabulary_id,
            "version": self.version,
            "oid": self.oid,
        }
        missing = [name for name, value in required.items() if not value.strip()]
        if missing:
            raise ValueError(f"OID registration requires: {', '.join(missing)}.")
        if not all(char.isdigit() or char == "." for char in self.oid) or self.oid.startswith(".") or self.oid.endswith(".") or ".." in self.oid:
            raise ValueError("OID must be a dotted-decimal identifier.")


@dataclass(frozen=True, slots=True)
class VocabularyChange:
    change_type: str
    code: str
    before_label: str | None = None
    after_label: str | None = None
    before_status: str | None = None
    after_status: str | None = None


@dataclass(frozen=True, slots=True)
class VocabularyComparison:
    vocabulary_id: str
    before_version: str
    after_version: str
    before_oid: str | None
    after_oid: str | None
    oid_changed: bool
    changes: tuple[VocabularyChange, ...]

    @property
    def added(self) -> tuple[VocabularyChange, ...]:
        return tuple(change for change in self.changes if change.change_type == "added")

    @property
    def removed(self) -> tuple[VocabularyChange, ...]:
        return tuple(change for change in self.changes if change.change_type == "removed")

    @property
    def modified(self) -> tuple[VocabularyChange, ...]:
        return tuple(change for change in self.changes if change.change_type == "modified")

    @property
    def status_changed(self) -> tuple[VocabularyChange, ...]:
        return tuple(change for change in self.changes if change.change_type == "status_changed")


class OIDRegistry:
    """Resolve OIDs using exact authority, region, vocabulary and release keys."""

    def __init__(self, registrations: Iterable[OIDRegistration] = ()) -> None:
        self._items: dict[tuple[str, str, str, str], OIDRegistration] = {}
        for registration in registrations:
            self.register(registration)

    def register(self, registration: OIDRegistration) -> None:
        key = (
            registration.authority.casefold(),
            registration.region.casefold(),
            registration.vocabulary_id,
            registration.version,
        )
        if key in self._items:
            raise ValueError(
                f"Duplicate OID registration for {registration.authority}/"
                f"{registration.region}/{registration.vocabulary_id}/"
                f"{registration.version}."
            )
        self._items[key] = registration

    def get(
        self, authority: str, region: str, vocabulary_id: str, version: str
    ) -> OIDRegistration | None:
        return self._items.get((
            authority.casefold(), region.casefold(), vocabulary_id, version
        ))

    def find_oid(self, oid: str) -> tuple[OIDRegistration, ...]:
        """Return every exact registration for an OID; never pick one implicitly."""
        return tuple(
            item for item in self._items.values() if item.oid == oid
        )

    def registrations(self) -> tuple[OIDRegistration, ...]:
        return tuple(self._items[key] for key in sorted(self._items))


def compare_vocabularies(
    before: Vocabulary,
    after: Vocabulary,
    *,
    before_oid: str | None = None,
    after_oid: str | None = None,
) -> VocabularyComparison:
    """Compare two explicit releases by code, label and declared status."""
    if before.vocabulary_id != after.vocabulary_id:
        raise ValueError("Cannot compare different vocabulary IDs.")

    changes: list[VocabularyChange] = []
    before_codes = before.codes
    after_codes = after.codes

    for code in sorted(after_codes - before_codes):
        changes.append(VocabularyChange(
            "added", code, after_label=after.labels.get(code),
            after_status=after.statuses.get(code),
        ))
    for code in sorted(before_codes - after_codes):
        changes.append(VocabularyChange(
            "removed", code, before_label=before.labels.get(code),
            before_status=before.statuses.get(code),
        ))
    for code in sorted(before_codes & after_codes):
        old_label = before.labels.get(code)
        new_label = after.labels.get(code)
        old_status = before.statuses.get(code)
        new_status = after.statuses.get(code)
        if old_label != new_label:
            changes.append(VocabularyChange(
                "modified", code, old_label, new_label, old_status, new_status
            ))
        elif old_status != new_status:
            changes.append(VocabularyChange(
                "status_changed", code, old_label, new_label, old_status, new_status
            ))

    return VocabularyComparison(
        vocabulary_id=before.vocabulary_id,
        before_version=before.version,
        after_version=after.version,
        before_oid=before_oid,
        after_oid=after_oid,
        oid_changed=before_oid != after_oid,
        changes=tuple(changes),
    )
