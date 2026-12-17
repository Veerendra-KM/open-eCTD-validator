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
        arcs = self.oid.split(".")
        if (
            len(arcs) < 2
            or any(not arc.isdigit() or (len(arc) > 1 and arc.startswith("0")) for arc in arcs)
        ):
            raise ValueError("OID must be a canonical dotted-decimal identifier.")
        if int(arcs[0]) not in {0, 1, 2}:
            raise ValueError("OID first arc must be 0, 1 or 2.")
        if int(arcs[0]) < 2 and int(arcs[1]) > 39:
            raise ValueError("OID second arc must be between 0 and 39 when first arc is 0 or 1.")
        if self.source_sha256 is not None and (
            len(self.source_sha256) != 64
            or any(char not in "0123456789abcdefABCDEF" for char in self.source_sha256)
        ):
            raise ValueError("OID source_sha256 must be a 64-character hexadecimal digest.")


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


    def conflicts(self) -> tuple[tuple[str, str, str, str, tuple[str, ...]], ...]:
        """Report one OID/version assigned to multiple vocabularies in a track.

        Cross-authority and cross-region reuse is retained as separate context.
        """
        grouped: dict[tuple[str, str, str, str], set[str]] = {}
        for item in self._items.values():
            key = (
                item.authority.casefold(), item.region.casefold(),
                item.version, item.oid,
            )
            grouped.setdefault(key, set()).add(item.vocabulary_id)
        return tuple(
            (authority, region, version, oid, tuple(sorted(vocabulary_ids)))
            for (authority, region, version, oid), vocabulary_ids in sorted(grouped.items())
            if len(vocabulary_ids) > 1
        )

    def registrations(self) -> tuple[OIDRegistration, ...]:
        return tuple(self._items[key] for key in sorted(self._items))


def load_oid_registry(path: str) -> OIDRegistry:
    """Load explicit authority/region/release OID registrations from YAML.

    The file is data, not an inference source: every registration must declare
    its authority, region, vocabulary ID, release and dotted-decimal OID.
    """
    from pathlib import Path

    import yaml

    try:
        data = yaml.safe_load(Path(path).read_text(encoding="utf-8"))
    except (OSError, yaml.YAMLError) as exc:
        raise ValueError(f"Could not load OID registry: {exc}") from exc

    if (
        not isinstance(data, dict)
        or not isinstance(data.get("registrations"), list)
        or not data["registrations"]
    ):
        raise ValueError("OID registry file must contain a non-empty registrations list.")

    registrations: list[OIDRegistration] = []
    for index, item in enumerate(data["registrations"], start=1):
        if not isinstance(item, dict):
            raise ValueError(f"OID registration {index} must be an object.")
        required = ("authority", "region", "vocabulary_id", "version", "oid")
        missing = [key for key in required if not str(item.get(key, "")).strip()]
        if missing:
            raise ValueError(
                f"OID registration {index} requires: {', '.join(missing)}."
            )
        registrations.append(OIDRegistration(
            authority=str(item["authority"]).strip(),
            region=str(item["region"]).strip(),
            vocabulary_id=str(item["vocabulary_id"]).strip(),
            version=str(item["version"]).strip(),
            oid=str(item["oid"]).strip(),
            source_name=(str(item["source_name"]).strip() or None)
                if item.get("source_name") is not None else None,
            source_version=(str(item["source_version"]).strip() or None)
                if item.get("source_version") is not None else None,
            source_sha256=(str(item["source_sha256"]).strip() or None)
                if item.get("source_sha256") is not None else None,
        ))
    return OIDRegistry(registrations)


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
