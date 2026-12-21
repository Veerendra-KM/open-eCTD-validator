"""Application-wide eCTD v4.0 change timeline from verified snapshots."""
from __future__ import annotations

from dataclasses import dataclass

from .application_history import V4ApplicationSnapshot, validate_snapshot_integrity
from .sequence_change_report import V4SequenceChangeReport, compare_sequence_snapshots


@dataclass(frozen=True, slots=True)
class V4SequenceGap:
    after_sequence: int
    before_sequence: int
    missing_sequences: tuple[int, ...]


@dataclass(frozen=True, slots=True)
class V4ApplicationChangeTimeline:
    application_id: str
    sequence_numbers: tuple[int, ...]
    transitions: tuple[V4SequenceChangeReport, ...]
    gaps: tuple[V4SequenceGap, ...]

    @property
    def added_count(self) -> int:
        return sum(item.added_count for item in self.transitions)

    @property
    def removed_count(self) -> int:
        return sum(item.removed_count for item in self.transitions)

    @property
    def modified_count(self) -> int:
        return sum(item.modified_count for item in self.transitions)

    @property
    def is_contiguous(self) -> bool:
        return not self.gaps


def build_application_change_timeline(
    snapshots: tuple[V4ApplicationSnapshot, ...] | list[V4ApplicationSnapshot],
) -> V4ApplicationChangeTimeline:
    """Build an ordered timeline and pairwise reports for one application.

    The supplied snapshot set may represent a partial local archive. Gaps are
    surfaced explicitly and never silently filled. Duplicate sequence numbers
    are rejected, even when the records appear identical, to avoid hiding
    ambiguous archive provenance.
    """
    if not snapshots:
        raise ValueError("At least one application snapshot is required.")

    for snapshot in snapshots:
        validate_snapshot_integrity(snapshot)

    application_ids = {snapshot.application_id for snapshot in snapshots}
    if len(application_ids) != 1:
        raise ValueError("All snapshots in a timeline must belong to the same application.")

    ordered = sorted(snapshots, key=lambda item: item.sequence_number or 0)
    if any(item.sequence_number is None for item in ordered):
        raise ValueError("Every application snapshot must have a sequence number.")

    sequence_numbers = tuple(item.sequence_number for item in ordered)
    if len(set(sequence_numbers)) != len(sequence_numbers):
        raise ValueError("Duplicate sequence numbers make the application timeline ambiguous.")

    transitions = tuple(
        compare_sequence_snapshots(previous, current)
        for previous, current in zip(ordered, ordered[1:])
    )
    gaps = tuple(
        V4SequenceGap(
            after_sequence=previous,
            before_sequence=current,
            missing_sequences=tuple(range(previous + 1, current)),
        )
        for previous, current in zip(sequence_numbers, sequence_numbers[1:])
        if current - previous > 1
    )
    return V4ApplicationChangeTimeline(
        application_id=next(iter(application_ids)),
        sequence_numbers=sequence_numbers,
        transitions=transitions,
        gaps=gaps,
    )
