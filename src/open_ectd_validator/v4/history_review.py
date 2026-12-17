"""Append-only reviewer decisions for v4.0 history reconciliation.

A decision documents a human review; it never edits snapshots or authorizes
stored content for evaluator input.
"""
from __future__ import annotations

from dataclasses import asdict, dataclass
from datetime import datetime, timezone
from hashlib import sha256
import json
from pathlib import Path
from typing import Iterable
from uuid import uuid4

from .application_history import V4ApplicationSnapshot, validate_snapshot_integrity

REVIEW_DECISION_SCHEMA_VERSION = "1.0"
ALLOWED_DECISIONS = frozenset({
    "retain_stored",
    "prefer_discovered",
    "defer_unresolved",
})


@dataclass(frozen=True, slots=True)
class V4HistoryReviewDecision:
    decision_id: str
    schema_version: str
    recorded_at: str
    reviewer: str
    rationale: str
    decision: str
    application_id: str
    sequence_number: int | None
    message_id: str
    submission_unit_id: str
    discovered_normalized_sha256: str | None
    discovered_source_sha256: str | None
    stored_normalized_sha256: str | None
    stored_source_sha256: str | None
    previous_record_sha256: str | None
    decision_sha256: str


def _canonical_payload(decision: V4HistoryReviewDecision) -> str:
    payload = asdict(decision)
    payload.pop("decision_sha256")
    return json.dumps(payload, sort_keys=True, separators=(",", ":"), ensure_ascii=False)


def validate_review_decision(decision: V4HistoryReviewDecision) -> None:
    if decision.schema_version != REVIEW_DECISION_SCHEMA_VERSION:
        raise ValueError(f"Unsupported review decision schema: {decision.schema_version}.")
    if decision.decision not in ALLOWED_DECISIONS:
        raise ValueError(f"Unsupported reviewer decision: {decision.decision}.")
    if not decision.reviewer.strip():
        raise ValueError("Reviewer identity is required.")
    if not decision.rationale.strip():
        raise ValueError("A written rationale is required.")
    if not decision.application_id.strip() or not decision.message_id.strip():
        raise ValueError("Application and message identities are required.")
    if not decision.submission_unit_id.strip() or not decision.recorded_at.strip():
        raise ValueError("Submission Unit identity and decision timestamp are required.")
    if decision.sequence_number is not None and decision.sequence_number < 1:
        raise ValueError("Sequence number must be positive when supplied.")
    for label, digest in (
        ("discovered normalized", decision.discovered_normalized_sha256),
        ("discovered source", decision.discovered_source_sha256),
        ("stored normalized", decision.stored_normalized_sha256),
        ("stored source", decision.stored_source_sha256),
        ("previous record", decision.previous_record_sha256),
    ):
        if digest is not None and (
            len(digest) != 64
            or any(character not in "0123456789abcdef" for character in digest.lower())
        ):
            raise ValueError(f"{label.title()} fingerprint must be a SHA-256 hex digest.")
    expected = sha256(_canonical_payload(decision).encode("utf-8")).hexdigest()
    if expected != decision.decision_sha256:
        raise ValueError("Reviewer decision fingerprint does not match its contents.")


def create_review_decision(
    *,
    reviewer: str,
    rationale: str,
    decision: str,
    application_id: str,
    sequence_number: int | None,
    message_id: str,
    submission_unit_id: str,
    discovered: V4ApplicationSnapshot | None,
    stored: V4ApplicationSnapshot | None,
    previous_record_sha256: str | None,
    recorded_at: str | None = None,
) -> V4HistoryReviewDecision:
    """Create a fingerprinted decision without mutating either source snapshot."""
    if decision not in ALLOWED_DECISIONS:
        raise ValueError(f"Unsupported reviewer decision: {decision}.")
    if discovered is None and stored is None:
        raise ValueError("At least one compared snapshot is required.")
    if decision == "retain_stored" and stored is None:
        raise ValueError("Cannot retain a stored version when no stored snapshot exists.")
    if decision == "prefer_discovered" and discovered is None:
        raise ValueError("Cannot prefer a discovered version when no discovered snapshot exists.")
    for snapshot in (discovered, stored):
        if snapshot is not None:
            validate_snapshot_integrity(snapshot)
    for snapshot in (discovered, stored):
        if snapshot is not None and (
            snapshot.application_id != application_id
            or snapshot.message_id != message_id
            or snapshot.sequence_number != sequence_number
            or snapshot.submission_unit_id != submission_unit_id
        ):
            raise ValueError("Compared snapshot identity does not match the review target.")

    draft = V4HistoryReviewDecision(
        decision_id=str(uuid4()),
        schema_version=REVIEW_DECISION_SCHEMA_VERSION,
        recorded_at=recorded_at or datetime.now(timezone.utc).isoformat(),
        reviewer=reviewer.strip(),
        rationale=rationale.strip(),
        decision=decision,
        application_id=application_id,
        sequence_number=sequence_number,
        message_id=message_id,
        submission_unit_id=submission_unit_id,
        discovered_normalized_sha256=(
            discovered.provenance.normalized_sha256 if discovered else None
        ),
        discovered_source_sha256=(
            discovered.provenance.source_sha256 if discovered else None
        ),
        stored_normalized_sha256=(
            stored.provenance.normalized_sha256 if stored else None
        ),
        stored_source_sha256=(
            stored.provenance.source_sha256 if stored else None
        ),
        previous_record_sha256=previous_record_sha256,
        decision_sha256="",
    )
    result = V4HistoryReviewDecision(
        **{
            **asdict(draft),
            "decision_sha256": sha256(
                _canonical_payload(draft).encode("utf-8")
            ).hexdigest(),
        }
    )
    validate_review_decision(result)
    return result


class V4HistoryReviewDecisionStore:
    """Append-only, hash-chained reviewer decision log.

    This detects accidental or unsophisticated edits/reordering, but is not a
    digital signature, trusted timestamp, or multi-process transaction system.
    """

    def __init__(self, path: str | Path):
        self.path = Path(path)

    def read_all(self) -> tuple[V4HistoryReviewDecision, ...]:
        if not self.path.exists():
            return ()
        records: list[V4HistoryReviewDecision] = []
        previous_hash = None
        seen_ids: set[str] = set()
        with self.path.open("r", encoding="utf-8") as stream:
            for line_number, line in enumerate(stream, start=1):
                if not line.strip():
                    continue
                try:
                    payload = json.loads(line)
                    record = V4HistoryReviewDecision(**payload)
                    validate_review_decision(record)
                    if record.decision_id in seen_ids:
                        raise ValueError("Duplicate reviewer decision ID.")
                    if record.previous_record_sha256 != previous_hash:
                        raise ValueError("Reviewer decision chain is broken.")
                    seen_ids.add(record.decision_id)
                    records.append(record)
                    previous_hash = record.decision_sha256
                except (TypeError, ValueError, KeyError, json.JSONDecodeError) as exc:
                    raise ValueError(
                        f"Invalid reviewer decision at line {line_number}: {exc}"
                    ) from exc
        return tuple(records)

    def append(self, decision: V4HistoryReviewDecision) -> None:
        validate_review_decision(decision)
        existing = self.read_all()
        expected_previous = existing[-1].decision_sha256 if existing else None
        if decision.previous_record_sha256 != expected_previous:
            raise ValueError("Reviewer decision was created against a stale audit-log head.")
        if any(item.decision_id == decision.decision_id for item in existing):
            raise ValueError("Reviewer decision ID already exists.")
        self.path.parent.mkdir(parents=True, exist_ok=True)
        line = json.dumps(asdict(decision), sort_keys=True, separators=(",", ":"), ensure_ascii=False)
        with self.path.open("a", encoding="utf-8", newline="\n") as stream:
            stream.write(line + "\n")
