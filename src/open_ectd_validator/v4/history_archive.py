"""Durable, integrity-checked snapshots for discovered eCTD v4.0 history."""
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from .application_history import (
    V4ApplicationSnapshot,
    V4JsonlSnapshotStore,
    build_application_history,
    snapshot_message,
)
from .application_history_discovery import V4LocalHistoryInventory
from .message_parser import parse_v4_message


@dataclass(frozen=True, slots=True)
class V4HistoryArchiveResult:
    application_id: str
    store_path: Path
    sequence_numbers: tuple[int, ...]
    snapshots_appended: int
    snapshots_already_present: int
    total_snapshots_for_application: int


def archive_discovered_application_history(
    inventory: V4LocalHistoryInventory,
    store_path: str | Path,
) -> V4HistoryArchiveResult:
    """Persist a discovered application history as verified append-only snapshots.

    The function re-parses every discovered source message, rebuilds the
    application history contract, and refuses to write if identity, sequence,
    or completeness checks fail. Existing identical snapshots are idempotently
    retained; conflicting records are rejected by the store before the batch
    is appended. This archive is an audit aid, not proof that the selected
    dossier root represents every submission transmitted to an authority.
    """
    paths = (*inventory.prior_message_files, inventory.current_message)
    messages = tuple(
        parse_v4_message(path, implementation_guide_version="1.7")
        for path in paths
    )
    history = build_application_history(messages)
    if history.application_id != inventory.application_id:
        raise ValueError("Discovered history application identity changed before archival.")
    if not history.complete:
        details = "; ".join(issue.message for issue in history.issues)
        raise ValueError(f"Cannot archive incomplete application history: {details}")
    sequence_numbers = history.sequence_numbers
    if sequence_numbers != inventory.sequence_numbers:
        raise ValueError("Discovered sequence inventory changed before archival.")

    snapshots: tuple[V4ApplicationSnapshot, ...] = tuple(
        snapshot_message(message) for message in messages
    )
    store = V4JsonlSnapshotStore(store_path)
    existing = store.read_all()
    existing_for_application = tuple(
        item for item in existing if item.application_id == inventory.application_id
    )
    appended = store.append_many(snapshots)
    return V4HistoryArchiveResult(
        application_id=inventory.application_id,
        store_path=Path(store_path),
        sequence_numbers=sequence_numbers,
        snapshots_appended=len(appended),
        snapshots_already_present=len(snapshots) - len(appended),
        total_snapshots_for_application=len(existing_for_application) + len(appended),
    )
