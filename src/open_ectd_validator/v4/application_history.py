"""Versioned, application-scoped eCTD v4.0 history contract and snapshot store.

This module records normalized v4.0 messages without borrowing v3.2.2
index.xml lifecycle semantics. Snapshots are append-only JSONL records with
source and normalized-content fingerprints. Missing history is represented
explicitly and is never silently treated as an empty, complete dossier.
"""
from __future__ import annotations

from dataclasses import asdict, dataclass
from hashlib import sha256
import json
from pathlib import Path
from typing import Iterable

from .models import V4Message

HISTORY_CONTRACT_VERSION = "1.0"


@dataclass(frozen=True, slots=True)
class V4HistoryProvenance:
    source_name: str | None
    source_sha256: str | None
    normalized_sha256: str
    implementation_guide_version: str | None
    contract_version: str = HISTORY_CONTRACT_VERSION


@dataclass(frozen=True, slots=True)
class V4ApplicationSnapshot:
    application_id: str
    sequence_number: int | None
    submission_unit_id: str
    message_id: str
    provenance: V4HistoryProvenance
    normalized_payload: str


@dataclass(frozen=True, slots=True)
class V4HistoryIssue:
    code: str
    severity: str
    message: str
    sequence_number: int | None = None


@dataclass(frozen=True, slots=True)
class V4HistoryBaseline:
    """Declared starting point for an imported application-history scope.

    The evidence reference is retained for traceability; it is not itself
    authentication or proof that the imported history is exhaustive.
    """

    start_sequence: int
    evidence_reference: str


@dataclass(frozen=True, slots=True)
class V4ApplicationHistory:
    application_id: str
    snapshots: tuple[V4ApplicationSnapshot, ...]
    issues: tuple[V4HistoryIssue, ...]
    complete: bool
    baseline: V4HistoryBaseline | None = None
    completeness_basis: str = "observed_from_sequence_one"
    authority_completeness_verified: bool = False

    @property
    def sequence_numbers(self) -> tuple[int, ...]:
        return tuple(
            item.sequence_number for item in self.snapshots
            if item.sequence_number is not None
        )


@dataclass(frozen=True, slots=True)
class V4HistoryStoreComparison:
    application_id: str
    matched_count: int
    issues: tuple[V4HistoryIssue, ...]


def validate_snapshot_integrity(snapshot: V4ApplicationSnapshot) -> None:
    """Validate a stored snapshot's contract version, payload identity and hash."""
    if snapshot.provenance.contract_version != HISTORY_CONTRACT_VERSION:
        raise ValueError(
            f"Unsupported history contract version: {snapshot.provenance.contract_version}."
        )
    actual_hash = sha256(snapshot.normalized_payload.encode("utf-8")).hexdigest()
    if actual_hash != snapshot.provenance.normalized_sha256:
        raise ValueError("Normalized snapshot fingerprint does not match its payload.")
    try:
        payload = json.loads(snapshot.normalized_payload)
    except json.JSONDecodeError as exc:
        raise ValueError("Normalized snapshot payload is not valid JSON.") from exc

    unit = payload.get("submission_unit") if isinstance(payload, dict) else None
    if (
        not isinstance(payload, dict)
        or payload.get("application_id") != snapshot.application_id
        or payload.get("message_id") != snapshot.message_id
        or not isinstance(unit, dict)
        or unit.get("submission_unit_id") != snapshot.submission_unit_id
        or unit.get("sequence_number") != snapshot.sequence_number
    ):
        raise ValueError("Snapshot envelope identity does not match its normalized payload.")
    source_hash = snapshot.provenance.source_sha256
    if source_hash is not None and (
        len(source_hash) != 64 or any(character not in "0123456789abcdef" for character in source_hash.lower())
    ):
        raise ValueError("Source fingerprint must be a 64-character SHA-256 hex digest.")


def compare_application_snapshots(
    discovered: Iterable[V4ApplicationSnapshot],
    stored: Iterable[V4ApplicationSnapshot],
) -> tuple[V4HistoryStoreComparison, ...]:
    """Compare discovered, schema-validated snapshots with a verified JSONL store.

    Persisted-only records are reported, not silently added to evaluator input.
    """
    discovered_items = tuple(discovered)
    stored_items = tuple(stored)
    for item in (*discovered_items, *stored_items):
        validate_snapshot_integrity(item)

    def _index(items):
        indexed = {}
        duplicates = []
        for item in items:
            identity = (item.application_id, item.sequence_number, item.message_id)
            if identity in indexed:
                duplicates.append(identity)
            else:
                indexed[identity] = item
        return indexed, duplicates

    discovered_by_id, discovered_duplicates = _index(discovered_items)
    stored_by_id, stored_duplicates = _index(stored_items)
    application_ids = sorted({
        item.application_id for item in (*discovered_items, *stored_items)
    })
    results: list[V4HistoryStoreComparison] = []

    for application_id in application_ids:
        issues: list[V4HistoryIssue] = []
        for identity in discovered_duplicates:
            if identity[0] == application_id:
                issues.append(V4HistoryIssue(
                    "DUPLICATE_DISCOVERED_SNAPSHOT_IDENTITY", "error",
                    f"Discovery returned duplicate message identity {identity[2]}.",
                    identity[1],
                ))
        for identity in stored_duplicates:
            if identity[0] == application_id:
                issues.append(V4HistoryIssue(
                    "DUPLICATE_STORED_SNAPSHOT_IDENTITY", "error",
                    f"The supplied store data contains duplicate message identity {identity[2]}.",
                    identity[1],
                ))
        matched = 0
        identities = sorted(
            identity for identity in set(discovered_by_id) | set(stored_by_id)
            if identity[0] == application_id
        )
        for identity in identities:
            current = discovered_by_id.get(identity)
            prior = stored_by_id.get(identity)
            sequence = identity[1]
            if current is None:
                issues.append(V4HistoryIssue(
                    "STORED_NOT_IN_DISCOVERY", "warning",
                    f"Stored snapshot {identity[2]} is not present in the current discovery set; it was not added to evaluator input.",
                    sequence,
                ))
            elif prior is None:
                issues.append(V4HistoryIssue(
                    "DISCOVERED_NOT_STORED", "info",
                    f"Discovered snapshot {identity[2]} has no matching stored record.",
                    sequence,
                ))
            elif current != prior:
                issues.append(V4HistoryIssue(
                    "SNAPSHOT_CONFLICT", "error",
                    f"Discovered and stored content differ for message {identity[2]}.",
                    sequence,
                ))
            else:
                matched += 1
        results.append(V4HistoryStoreComparison(
            application_id=application_id,
            matched_count=matched,
            issues=tuple(issues),
        ))
    return tuple(results)


def _json_value(value):
    if isinstance(value, Path):
        return value.as_posix()
    if isinstance(value, dict):
        return {str(key): _json_value(item) for key, item in sorted(value.items(), key=lambda pair: str(pair[0]))}
    if isinstance(value, (list, tuple)):
        return [_json_value(item) for item in value]
    return value


def _normalized_message(message: V4Message) -> str:
    payload = _json_value(asdict(message))
    return json.dumps(payload, sort_keys=True, separators=(",", ":"), ensure_ascii=False)


def _source_fingerprint(message: V4Message) -> tuple[str | None, str | None]:
    source = message.source_xml
    if source is None:
        return None, None
    path = Path(source)
    if not path.is_file():
        return path.name, None
    return path.name, sha256(path.read_bytes()).hexdigest()


def snapshot_message(message: V4Message) -> V4ApplicationSnapshot:
    """Create a deterministic immutable snapshot of one parsed v4.0 message."""
    if not message.application_id.strip():
        raise ValueError("Application identity is required for a v4.0 history snapshot.")
    if not message.message_id.strip():
        raise ValueError("Message identity is required for a v4.0 history snapshot.")
    if not message.submission_unit.submission_unit_id.strip():
        raise ValueError("Submission Unit identity is required for a v4.0 history snapshot.")

    normalized = _normalized_message(message)
    source_name, source_sha = _source_fingerprint(message)
    provenance = V4HistoryProvenance(
        source_name=source_name,
        source_sha256=source_sha,
        normalized_sha256=sha256(normalized.encode("utf-8")).hexdigest(),
        implementation_guide_version=message.implementation_guide_version,
    )
    return V4ApplicationSnapshot(
        application_id=message.application_id,
        sequence_number=message.submission_unit.sequence_number,
        submission_unit_id=message.submission_unit.submission_unit_id,
        message_id=message.message_id,
        provenance=provenance,
        normalized_payload=normalized,
    )


def build_application_history(
    messages: Iterable[V4Message],
    *,
    baseline_start_sequence: int | None = None,
    baseline_evidence: str | None = None,
) -> V4ApplicationHistory:
    """Build an ordered history and flag missing, duplicate or ambiguous identity.

    Sequence gaps and missing sequence numbers make the history incomplete.
    An imported baseline may start above sequence 1 only when the caller
    supplies both its positive starting sequence and a non-empty evidence
    reference describing the imported scope. This records an operator assertion,
    not independent proof that the source is authoritative or exhaustive.
    """
    supplied = tuple(messages)
    if not supplied:
        raise ValueError("At least one v4.0 message is required to build application history.")

    application_ids = {message.application_id for message in supplied}
    if len(application_ids) != 1 or not next(iter(application_ids), "").strip():
        raise ValueError("All messages must belong to one non-empty application identity.")
    application_id = next(iter(application_ids))

    if baseline_start_sequence is not None and baseline_start_sequence < 1:
        raise ValueError("Imported baseline starting sequence must be positive.")
    if baseline_start_sequence is None and baseline_evidence:
        raise ValueError("Baseline evidence cannot be supplied without a starting sequence.")
    if baseline_start_sequence is not None and not (baseline_evidence or "").strip():
        raise ValueError("Imported baseline requires a non-empty scope evidence reference.")

    snapshots = [snapshot_message(message) for message in supplied]
    snapshots.sort(key=lambda item: (
        item.sequence_number is None,
        item.sequence_number if item.sequence_number is not None else 0,
        item.message_id,
    ))

    issues: list[V4HistoryIssue] = []
    seen_sequences: set[int] = set()
    seen_messages: set[str] = set()
    for snapshot in snapshots:
        sequence = snapshot.sequence_number
        if sequence is None:
            issues.append(V4HistoryIssue(
                "MISSING_SEQUENCE_NUMBER", "error",
                f"Message {snapshot.message_id} has no sequence number.",
            ))
        elif sequence < 1:
            issues.append(V4HistoryIssue(
                "INVALID_SEQUENCE_NUMBER", "error",
                f"Sequence number must be positive: {sequence}.", sequence,
            ))
        elif sequence in seen_sequences:
            issues.append(V4HistoryIssue(
                "DUPLICATE_SEQUENCE_NUMBER", "error",
                f"Sequence number {sequence} occurs more than once in this application.",
                sequence,
            ))
        seen_sequences.add(sequence) if sequence is not None else None

        if snapshot.message_id in seen_messages:
            issues.append(V4HistoryIssue(
                "DUPLICATE_MESSAGE_ID", "error",
                f"Message identifier is duplicated: {snapshot.message_id}.", sequence,
            ))
        seen_messages.add(snapshot.message_id)

    valid_sequences = sorted(value for value in seen_sequences if value > 0)
    if valid_sequences:
        expected_start = baseline_start_sequence if baseline_start_sequence is not None else 1
        if valid_sequences[0] != expected_start:
            issues.append(V4HistoryIssue(
                "BASELINE_START_MISMATCH" if baseline_start_sequence is not None else "INITIAL_SEQUENCE_NOT_ONE",
                "error",
                f"First available sequence is {valid_sequences[0]}, expected {expected_start}.",
                valid_sequences[0],
            ))
        for expected in range(expected_start, valid_sequences[-1] + 1):
            if expected not in seen_sequences:
                issues.append(V4HistoryIssue(
                    "SEQUENCE_GAP", "warning",
                    f"Sequence {expected} is absent from supplied history.", expected,
                ))

    return V4ApplicationHistory(
        application_id=application_id,
        snapshots=tuple(snapshots),
        issues=tuple(issues),
        complete=not issues,
        baseline=(
            V4HistoryBaseline(
                start_sequence=baseline_start_sequence,
                evidence_reference=baseline_evidence.strip(),
            )
            if baseline_start_sequence is not None and baseline_evidence is not None
            else None
        ),
        completeness_basis=(
            "operator_declared_imported_baseline"
            if baseline_start_sequence is not None
            else "observed_from_sequence_one"
        ),
        authority_completeness_verified=False,
    )


class V4JsonlSnapshotStore:
    """Append-only local snapshot store; existing records are never overwritten."""

    def __init__(self, path: str | Path):
        self.path = Path(path)

    @staticmethod
    def _identity(snapshot: V4ApplicationSnapshot) -> tuple[str, int | None, str]:
        return (
            snapshot.application_id,
            snapshot.sequence_number,
            snapshot.message_id,
        )

    def append_many(
        self, snapshots: Iterable[V4ApplicationSnapshot]
    ) -> tuple[V4ApplicationSnapshot, ...]:
        """Append a batch after preflighting existing and intra-batch identities.

        Identical records already present are skipped. Conflicting records are
        rejected before any bytes from this batch are written. This is a
        single-process append workflow, not a transactional multi-process store.
        """
        supplied = tuple(snapshots)
        if not supplied:
            return ()
        for snapshot in supplied:
            validate_snapshot_integrity(snapshot)

        existing = self.read_all()
        by_identity = {self._identity(item): item for item in existing}
        pending: list[V4ApplicationSnapshot] = []
        for snapshot in supplied:
            identity = self._identity(snapshot)
            prior = by_identity.get(identity)
            if prior is not None:
                if prior == snapshot:
                    continue
                raise ValueError(
                    "Conflicting snapshot for the same application, sequence and message identity."
                )
            by_identity[identity] = snapshot
            pending.append(snapshot)

        if pending:
            self.path.parent.mkdir(parents=True, exist_ok=True)
            lines = [
                json.dumps(asdict(snapshot), sort_keys=True, separators=(",", ":"), ensure_ascii=False)
                for snapshot in pending
            ]
            with self.path.open("a", encoding="utf-8", newline="\n") as stream:
                stream.write("\n".join(lines) + "\n")
        return tuple(pending)

    def append(self, snapshot: V4ApplicationSnapshot) -> None:
        """Append one snapshot, rejecting an identical duplicate as before."""
        appended = self.append_many((snapshot,))
        if not appended:
            raise ValueError("Identical snapshot already exists; duplicate append rejected.")

    def read_all(self) -> tuple[V4ApplicationSnapshot, ...]:
        if not self.path.exists():
            return ()
        records: list[V4ApplicationSnapshot] = []
        seen_identities: set[tuple[str, int | None, str]] = set()
        with self.path.open("r", encoding="utf-8") as stream:
            for line_number, line in enumerate(stream, start=1):
                if not line.strip():
                    continue
                try:
                    value = json.loads(line)
                    provenance = V4HistoryProvenance(**value.pop("provenance"))
                    snapshot = V4ApplicationSnapshot(
                        provenance=provenance, **value
                    )
                    validate_snapshot_integrity(snapshot)
                    identity = self._identity(snapshot)
                    if identity in seen_identities:
                        raise ValueError("Duplicate snapshot identity in JSONL store.")
                    seen_identities.add(identity)
                    records.append(snapshot)
                except (TypeError, ValueError, KeyError, json.JSONDecodeError) as exc:
                    raise ValueError(f"Invalid history snapshot at line {line_number}: {exc}") from exc
        return tuple(records)
