"""Deterministic sequence-to-sequence change intelligence for eCTD v4.0 snapshots.

The report describes normalized message changes. It does not infer regulatory
meaning, lifecycle operations, or authority acceptance from structural deltas.
"""
from __future__ import annotations

from dataclasses import dataclass
import json

from .application_history import V4ApplicationSnapshot, validate_snapshot_integrity


@dataclass(frozen=True, slots=True)
class V4SequenceChange:
    category: str
    operation: str
    path: str
    before: object | None
    after: object | None


@dataclass(frozen=True, slots=True)
class V4SequenceChangeReport:
    application_id: str
    from_sequence: int
    to_sequence: int
    from_message_id: str
    to_message_id: str
    changes: tuple[V4SequenceChange, ...]

    @property
    def added_count(self) -> int:
        return sum(change.operation == "added" for change in self.changes)

    @property
    def removed_count(self) -> int:
        return sum(change.operation == "removed" for change in self.changes)

    @property
    def modified_count(self) -> int:
        return sum(change.operation == "modified" for change in self.changes)


def _flatten(value: object, prefix: str = "") -> dict[str, object]:
    result: dict[str, object] = {}
    if isinstance(value, dict):
        if not value:
            result[prefix or "$"] = {}
        for key in sorted(value):
            path = f"{prefix}.{key}" if prefix else key
            result.update(_flatten(value[key], path))
    elif isinstance(value, list):
        if not value:
            result[prefix or "$"] = []
        for index, item in enumerate(value):
            result.update(_flatten(item, f"{prefix}[{index}]"))
    else:
        result[prefix or "$"] = value
    return result


def _category(path: str) -> str:
    lowered = path.casefold()
    if "context_of_use" in lowered:
        return "context_of_use"
    if "document_references" in lowered or "document_id" in lowered:
        return "document_reference"
    if "keyword_definitions" in lowered or ".keywords" in lowered:
        return "keyword"
    if "submission_unit" in lowered:
        return "submission_unit"
    return "message_metadata"


def compare_sequence_snapshots(
    previous: V4ApplicationSnapshot,
    current: V4ApplicationSnapshot,
) -> V4SequenceChangeReport:
    """Compare two verified snapshots from successive sequences of one application.

    Paths are deterministic JSON paths into the normalized message payload.
    Array positions are retained, so callers should interpret changes as
    structural deltas rather than inferred semantic operations.
    """
    validate_snapshot_integrity(previous)
    validate_snapshot_integrity(current)
    if previous.application_id != current.application_id:
        raise ValueError("Sequence snapshots must belong to the same application.")
    if previous.sequence_number is None or current.sequence_number is None:
        raise ValueError("Both snapshots must have a sequence number.")
    if current.sequence_number <= previous.sequence_number:
        raise ValueError("Current sequence must be later than previous sequence.")

    before_payload = json.loads(previous.normalized_payload)
    after_payload = json.loads(current.normalized_payload)
    before = _flatten(before_payload)
    after = _flatten(after_payload)
    changes: list[V4SequenceChange] = []
    for path in sorted(set(before) | set(after)):
        if path not in before:
            operation, old_value, new_value = "added", None, after[path]
        elif path not in after:
            operation, old_value, new_value = "removed", before[path], None
        elif before[path] != after[path]:
            operation, old_value, new_value = "modified", before[path], after[path]
        else:
            continue
        changes.append(V4SequenceChange(
            category=_category(path),
            operation=operation,
            path=path,
            before=old_value,
            after=new_value,
        ))

    return V4SequenceChangeReport(
        application_id=previous.application_id,
        from_sequence=previous.sequence_number,
        to_sequence=current.sequence_number,
        from_message_id=previous.message_id,
        to_message_id=current.message_id,
        changes=tuple(changes),
    )
