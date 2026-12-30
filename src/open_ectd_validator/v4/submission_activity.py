"""Fail-closed projection of FDA eCTD v4 Submission references into activities.

This is an identity/grouping foundation, not an implementation of FDA
US-eCTD4-560 through -564. It uses only identifiers explicitly carried by
Submission elements. It never infers activity identity from filenames,
sequence folders, sequence numbers, or submission type labels.
"""
from __future__ import annotations

from dataclasses import asdict, dataclass
import json
from typing import Iterable
from uuid import UUID

from ..diagnostic_enrichment import enrich_finding_record_with_knowledge
from ..validation_error_database import load_validation_error_database
from .application_history import build_application_history
from .models import V4Identifier, V4Message


@dataclass(frozen=True, slots=True)
class V4ActivityIssue:
    code: str
    message: str
    sequence_number: int | None = None
    message_id: str | None = None


@dataclass(frozen=True, slots=True)
class V4ActivityDeclaration:
    """One Submission declaration with its message-level FDA unit context."""

    sequence_number: int | None
    message_id: str
    source_xml: str | None
    submission_type_code: str | None
    submission_type_code_system: str | None
    submission_unit_type_code: str | None
    submission_unit_type_code_system: str | None
    # Preserve the exact Submission declaration that contributed this record.
    # This is essential for grouped messages where several activities coexist.
    submission_identifiers: tuple[V4Identifier, ...] = ()
    declaration_index: int = 0


@dataclass(frozen=True, slots=True)
class V4SubmissionActivity:
    """One connected activity identity and the message declarations that cite it."""

    application_id: str
    identifiers: tuple[V4Identifier, ...]
    sequence_numbers: tuple[int, ...]
    message_ids: tuple[str, ...]
    submission_types: tuple[tuple[str | None, str | None], ...]
    declarations: tuple[V4ActivityDeclaration, ...] = ()


@dataclass(frozen=True, slots=True)
class V4SubmissionActivityProjection:
    application_id: str
    activities: tuple[V4SubmissionActivity, ...]
    issues: tuple[V4ActivityIssue, ...]
    history_contiguous: bool
    admitted_history_complete: bool

    @property
    def issue_records(self) -> tuple[dict, ...]:
        """Return issue dictionaries with additive exact-code diagnostic knowledge."""
        database = load_validation_error_database()
        return tuple(
            enrich_finding_record_with_knowledge(asdict(issue), database=database)
            for issue in self.issues
        )

    @property
    def evaluable(self) -> bool:
        return (
            self.admitted_history_complete
            and self.history_contiguous
            and not self.issues
            and bool(self.activities)
        )


def _identifier_key(identifier: V4Identifier) -> tuple[str, str | None]:
    return identifier.root, identifier.extension


def project_submission_activities(
    messages: Iterable[V4Message],
    *,
    admitted_history_complete: bool = False,
    baseline_start_sequence: int | None = None,
    baseline_evidence: str | None = None,
) -> V4SubmissionActivityProjection:
    """Group Submission declarations by exact, explicitly supplied identifiers.

    The caller must explicitly attest that the supplied messages are the
    admitted application history. The projection separately checks that the
    supplied sequence set is contiguous and internally consistent. Neither
    check proves that the authority-transmitted history was completely
    discovered; that assurance belongs to the upstream admission workflow.

    UUID and legacy OID/sequence identifiers in the same Submission are
    aliases for that activity. Repeated exact identifiers across messages
    connect declarations into one activity. Any missing identifier or
    duplicate declaration in one message is reported and blocks evaluation.
    """
    supplied = tuple(messages)
    if not supplied:
        raise ValueError("At least one v4.0 message is required for activity projection.")

    application_ids = {item.application_id for item in supplied}
    if len(application_ids) != 1 or not next(iter(application_ids), "").strip():
        raise ValueError("All messages must belong to one non-empty application identity.")
    application_id = next(iter(application_ids))

    history = build_application_history(
        supplied,
        baseline_start_sequence=baseline_start_sequence,
        baseline_evidence=baseline_evidence,
    )
    issues = [
        V4ActivityIssue(issue.code, issue.message, issue.sequence_number)
        for issue in history.issues
    ]
    if not admitted_history_complete:
        issues.append(V4ActivityIssue(
            "ADMITTED_HISTORY_NOT_ATTESTED",
            "Activity grouping requires an explicit upstream attestation that all supplied messages are admitted application history.",
        ))

    parent: dict[tuple[str, str | None], tuple[str, str | None]] = {}

    def find(value):
        parent.setdefault(value, value)
        if parent[value] != value:
            parent[value] = find(parent[value])
        return parent[value]

    def union(left, right):
        left_root, right_root = find(left), find(right)
        if left_root != right_root:
            low, high = sorted((left_root, right_root), key=lambda item: (item[0], item[1] or ""))
            parent[high] = low

    declarations = []
    declaration_seen = set()
    identifier_usage = {}
    legacy_alias_uuid_usage: dict[tuple[str, str], set[str]] = {}
    legacy_alias_context: dict[tuple[str, str], tuple[int | None, str]] = {}

    for snapshot in history.snapshots:
        payload = json.loads(snapshot.normalized_payload)
        submissions = payload.get("submission_unit", {}).get("submissions", ())
        if not submissions:
            issues.append(V4ActivityIssue(
                "SUBMISSION_ELEMENT_MISSING",
                "The Submission Unit contains no Submission element; regulatory activity identity cannot be assigned.",
                snapshot.sequence_number,
                snapshot.message_id,
            ))
        for declaration_index, submission in enumerate(submissions):
            identifiers = tuple(
                V4Identifier(root=item["root"], extension=item.get("extension"))
                for item in submission.get("identifiers", ())
                if isinstance(item, dict)
                and isinstance(item.get("root"), str)
                and item["root"].strip()
            )
            sequence = snapshot.sequence_number
            if not identifiers:
                issues.append(V4ActivityIssue(
                    "SUBMISSION_IDENTIFIER_MISSING",
                    "A Submission element has no usable id/item root; its activity cannot be inferred.",
                    sequence,
                    snapshot.message_id,
                ))
                continue
            keys = tuple(_identifier_key(item) for item in identifiers)
            if len(set(keys)) != len(keys):
                issues.append(V4ActivityIssue(
                    "DUPLICATE_IDENTIFIER_WITHIN_SUBMISSION",
                    "A Submission element repeats the same identifier item.",
                    sequence,
                    snapshot.message_id,
                ))
            declaration_key = (snapshot.message_id, tuple(sorted(set(keys))))
            if declaration_key in declaration_seen:
                issues.append(V4ActivityIssue(
                    "DUPLICATE_ACTIVITY_DECLARATION",
                    "The same activity identifier set is declared more than once in one message.",
                    sequence,
                    snapshot.message_id,
                ))
            declaration_seen.add(declaration_key)
            for key in set(keys):
                usage_key = (snapshot.message_id, key)
                previous_declaration = identifier_usage.get(usage_key)
                if previous_declaration is not None and previous_declaration != declaration_key:
                    issues.append(V4ActivityIssue(
                        "IDENTIFIER_REUSED_WITHIN_MESSAGE",
                        "A Submission identifier is shared by distinct Submission declarations in the same message; activity grouping is ambiguous.",
                        sequence,
                        snapshot.message_id,
                    ))
                identifier_usage[usage_key] = declaration_key
            uuid_roots = set()
            for identifier in identifiers:
                try:
                    uuid_roots.add(str(UUID(identifier.root)))
                except (ValueError, AttributeError, TypeError):
                    continue
            for identifier in identifiers:
                if identifier.extension is None:
                    continue
                try:
                    UUID(identifier.root)
                except (ValueError, AttributeError, TypeError):
                    alias = (identifier.root, identifier.extension)
                    legacy_alias_uuid_usage.setdefault(alias, set()).update(uuid_roots)
                    legacy_alias_context.setdefault(alias, (sequence, snapshot.message_id))

            for key in keys:
                find(key)
            for key in keys[1:]:
                union(keys[0], key)
            declarations.append((snapshot, submission, identifiers, declaration_index))

    for alias, uuid_roots in legacy_alias_uuid_usage.items():
        if len(uuid_roots) > 1:
            sequence, message_id = legacy_alias_context[alias]
            issues.append(V4ActivityIssue(
                "LEGACY_ALIAS_LINKS_MULTIPLE_UUIDS",
                "The same FDA legacy OID/sequence alias is linked to more than one v4 Submission UUID; regulatory activity identity is ambiguous.",
                sequence,
                message_id,
            ))

    members = {}
    for declaration in declarations:
        snapshot, submission, identifiers, _declaration_index = declaration
        representative = find(_identifier_key(identifiers[0]))
        members.setdefault(representative, []).append(declaration)

    activities = []
    for representative, records in sorted(
        members.items(), key=lambda pair: (pair[0][0], pair[0][1] or "")
    ):
        unique_identifiers = {}
        sequence_numbers = set()
        message_ids = set()
        submission_types = set()
        activity_declarations = []
        for snapshot, submission, identifiers, declaration_index in records:
            for identifier in identifiers:
                unique_identifiers[_identifier_key(identifier)] = identifier
            if snapshot.sequence_number is not None:
                sequence_numbers.add(snapshot.sequence_number)
            message_ids.add(snapshot.message_id)
            submission_types.add((submission.get("code"), submission.get("code_system")))
            payload = json.loads(snapshot.normalized_payload)
            unit = payload.get("submission_unit", {})
            activity_declarations.append(V4ActivityDeclaration(
                sequence_number=snapshot.sequence_number,
                message_id=snapshot.message_id,
                source_xml=payload.get("source_xml"),
                submission_type_code=submission.get("code"),
                submission_type_code_system=submission.get("code_system"),
                submission_unit_type_code=unit.get("submission_unit_type"),
                submission_unit_type_code_system=unit.get("submission_unit_type_code_system"),
                submission_identifiers=identifiers,
                declaration_index=declaration_index,
            ))
        activities.append(V4SubmissionActivity(
            application_id=application_id,
            identifiers=tuple(
                unique_identifiers[key]
                for key in sorted(unique_identifiers, key=lambda item: (item[0], item[1] or ""))
            ),
            sequence_numbers=tuple(sorted(sequence_numbers)),
            message_ids=tuple(sorted(message_ids)),
            submission_types=tuple(sorted(
                submission_types,
                key=lambda item: (item[0] or "", item[1] or ""),
            )),
            declarations=tuple(sorted(
                activity_declarations,
                key=lambda item: (
                    item.sequence_number if item.sequence_number is not None else -1,
                    item.message_id,
                    item.declaration_index,
                    item.submission_type_code or "",
                ),
            )),
        ))

    if not activities:
        issues.append(V4ActivityIssue(
            "NO_SUBMISSION_ACTIVITY_IDENTITIES",
            "No Submission activity could be projected from the supplied messages.",
        ))

    return V4SubmissionActivityProjection(
        application_id=application_id,
        activities=tuple(activities),
        issues=tuple(issues),
        history_contiguous=history.complete,
        admitted_history_complete=admitted_history_complete,
    )
