"""Lossless FDA activity-declaration ledger for source-gated criterion 562 work.

This module deliberately does not decide whether a Submission Unit Type starts
a regulatory activity. FDA source review has not established an exhaustive
code-to-classification mapping. The ledger preserves the evidence needed to
apply such a mapping later without treating repeated UUIDs as automatic errors.
"""
from __future__ import annotations

from collections import defaultdict
from dataclasses import dataclass
from pathlib import Path
from uuid import UUID

from .submission_activity import V4ActivityDeclaration, V4SubmissionActivityProjection


FDA_LEGACY_CENTER_OIDS = frozenset({
    "2.16.840.1.113883.3.989.5.1.2.2.1.15.1",  # CBER
    "2.16.840.1.113883.3.989.5.1.2.2.1.16.1",  # CDER
})


@dataclass(frozen=True, slots=True)
class FDAActivityDeclarationLedgerEntry:
    """One source-ordered Submission declaration with identity evidence."""

    application_id: str
    sequence_number: int | None
    message_id: str
    source_xml: str | None
    declaration_index: int
    submission_type_code: str | None
    submission_type_code_system: str | None
    submission_unit_type_code: str | None
    submission_unit_type_code_system: str | None
    identifiers: tuple[tuple[str, str | None], ...]
    uuid_values: tuple[str, ...]
    legacy_aliases: tuple[tuple[str, str], ...]
    identity_shape: str
    activity_start_classification: str = "not_determined"

    @property
    def source_key(self) -> tuple[int, str, int]:
        return (
            self.sequence_number if self.sequence_number is not None else -1,
            self.message_id,
            self.declaration_index,
        )


@dataclass(frozen=True, slots=True)
class FDAActivityDeclarationLedger:
    """Declaration ledger and UUID occurrence index for one admitted application."""

    application_id: str
    entries: tuple[FDAActivityDeclarationLedgerEntry, ...]
    history_evaluable: bool

    @property
    def uuid_occurrences(self) -> dict[str, tuple[FDAActivityDeclarationLedgerEntry, ...]]:
        grouped: dict[str, list[FDAActivityDeclarationLedgerEntry]] = defaultdict(list)
        for entry in self.entries:
            for value in entry.uuid_values:
                grouped[value].append(entry)
        return {
            value: tuple(sorted(items, key=lambda item: item.source_key))
            for value, items in grouped.items()
        }

    @property
    def repeated_uuid_values(self) -> tuple[str, ...]:
        """UUIDs seen in multiple declarations; repetition is diagnostic only."""
        return tuple(sorted(
            value for value, entries in self.uuid_occurrences.items()
            if len(entries) > 1
        ))


def _uuid_values(declaration: V4ActivityDeclaration) -> tuple[str, ...]:
    values: set[str] = set()
    for identifier in declaration.submission_identifiers:
        try:
            values.add(str(UUID(identifier.root)))
        except (ValueError, AttributeError, TypeError):
            continue
    return tuple(sorted(values))


def _legacy_aliases(declaration: V4ActivityDeclaration) -> tuple[tuple[str, str], ...]:
    return tuple(sorted({
        (identifier.root, identifier.extension)
        for identifier in declaration.submission_identifiers
        if identifier.root in FDA_LEGACY_CENTER_OIDS
        and isinstance(identifier.extension, str)
        and identifier.extension.strip()
    }))


def _identity_shape(uuid_values: tuple[str, ...], aliases: tuple[tuple[str, str], ...]) -> str:
    if len(uuid_values) > 1:
        return "multiple_uuids"
    if len(uuid_values) == 1 and aliases:
        return "uuid_with_legacy_alias"
    if len(uuid_values) == 1:
        return "uuid_only"
    if aliases:
        return "legacy_alias_only"
    return "unclassified_identifier"


def build_fda_activity_declaration_ledger(
    projection: V4SubmissionActivityProjection,
) -> FDAActivityDeclarationLedger:
    """Flatten retained activity declarations without discarding boundaries.

    A projection that failed the admitted-history gate is represented in the
    result but marked not evaluable. Consumers must not use it for criterion
    findings. Activity-start classification remains explicitly undetermined.
    """
    entries: list[FDAActivityDeclarationLedgerEntry] = []
    for activity in projection.activities:
        for declaration in activity.declarations:
            uuids = _uuid_values(declaration)
            aliases = _legacy_aliases(declaration)
            entries.append(FDAActivityDeclarationLedgerEntry(
                application_id=activity.application_id,
                sequence_number=declaration.sequence_number,
                message_id=declaration.message_id,
                source_xml=declaration.source_xml,
                declaration_index=declaration.declaration_index,
                submission_type_code=declaration.submission_type_code,
                submission_type_code_system=declaration.submission_type_code_system,
                submission_unit_type_code=declaration.submission_unit_type_code,
                submission_unit_type_code_system=declaration.submission_unit_type_code_system,
                identifiers=tuple(
                    (item.root, item.extension)
                    for item in declaration.submission_identifiers
                ),
                uuid_values=uuids,
                legacy_aliases=aliases,
                identity_shape=_identity_shape(uuids, aliases),
            ))
    entries.sort(key=lambda item: item.source_key)
    return FDAActivityDeclarationLedger(
        application_id=projection.application_id,
        entries=tuple(entries),
        history_evaluable=projection.evaluable,
    )
