"""Source-backed revalidation and explicit admission for stored v4.0 history.

Stored JSONL snapshots are claims about prior XML, not substitutes for it.
This module resolves the recorded basename only within an operator-selected
dossier root, revalidates the original bytes against the selected local ICH
schema, reparses the message, and compares both source and normalized hashes.
"""
from __future__ import annotations

from dataclasses import asdict, dataclass
from datetime import datetime, timezone
import json
from hashlib import sha256
from pathlib import Path
from typing import Literal

from .application_history import (
    V4ApplicationHistory,
    V4ApplicationSnapshot,
    V4HistoryBaseline,
    V4HistoryIssue,
    snapshot_message,
    validate_snapshot_integrity,
)
from .history_review import V4HistoryReviewDecision
from .message_parser import parse_v4_message
from .schema import inspect_schema_package, load_v4_schema, validate_v4_message


VerificationStatus = Literal[
    "verified", "missing_source", "ambiguous_source", "unsafe_path",
    "source_changed", "schema_invalid", "identity_mismatch", "unverifiable",
]


@dataclass(frozen=True, slots=True)
class V4SnapshotVerification:
    status: VerificationStatus
    application_id: str
    sequence_number: int | None
    message_id: str
    submission_unit_id: str
    source_path: str | None
    expected_source_sha256: str | None
    actual_source_sha256: str | None
    expected_normalized_sha256: str
    actual_normalized_sha256: str | None
    schema_file: str
    schema_package_root: str
    schema_package_sha256: str
    errors: tuple[str, ...]

    @property
    def verified(self) -> bool:
        return self.status == "verified"


@dataclass(frozen=True, slots=True)
class V4HistoryAdmission:
    """Auditable admission evidence; never mutates the source snapshot."""
    admitted: bool
    decision_id: str
    decision: str
    reviewer: str
    rationale: str
    snapshot_normalized_sha256: str
    snapshot_source_sha256: str | None
    verification: V4SnapshotVerification
    reason: str


def _safe_candidates(root: Path, basename: str) -> tuple[Path, ...]:
    if not basename or Path(basename).name != basename or basename in {".", ".."}:
        return ()
    matches: list[Path] = []
    for candidate in root.rglob(basename):
        # Reject symlinks at every component, not merely the final file.
        try:
            relative = candidate.relative_to(root)
        except ValueError:
            continue
        cursor = root
        unsafe = False
        for part in relative.parts:
            cursor = cursor / part
            if cursor.is_symlink():
                unsafe = True
                break
        if unsafe or not candidate.is_file():
            continue
        resolved = candidate.resolve()
        try:
            resolved.relative_to(root)
        except ValueError:
            continue
        matches.append(resolved)
    return tuple(sorted(set(matches), key=lambda item: item.as_posix().casefold()))


def verify_history_snapshot_source(
    snapshot: V4ApplicationSnapshot,
    *,
    dossier_root: str | Path,
    schema_file: str | Path,
    schema_package_root: str | Path,
    source_file: str | Path | None = None,
) -> V4SnapshotVerification:
    """Revalidate one stored snapshot against its original source XML.

    By default, the source filename is treated as an untrusted basename and
    must resolve uniquely under the dossier root. When an operator explicitly
    selects a source file, that exact file is accepted only if it is contained
    in the root, has no symlink component, and matches the recorded basename.
    """
    validate_snapshot_integrity(snapshot)
    root_input = Path(dossier_root).expanduser().absolute()
    root_cursor = Path(root_input.anchor)
    for part in root_input.parts[1:]:
        root_cursor = root_cursor / part
        if root_cursor.is_symlink():
            raise ValueError("Selected dossier root must not contain symbolic-link path components.")
    root = root_input.resolve()
    if not root.is_dir():
        raise ValueError("Selected dossier root is not an accessible directory.")

    package = load_v4_schema(schema_file, package_root=schema_package_root)
    package_root = Path(schema_package_root).expanduser().resolve()
    # Reuse the package inspector's deterministic inventory digest for evidence.
    package_info = inspect_schema_package(package_root)
    errors: list[str] = []
    expected_source = snapshot.provenance.source_sha256
    expected_normalized = snapshot.provenance.normalized_sha256
    common = dict(
        application_id=snapshot.application_id,
        sequence_number=snapshot.sequence_number,
        message_id=snapshot.message_id,
        submission_unit_id=snapshot.submission_unit_id,
        expected_source_sha256=expected_source,
        expected_normalized_sha256=expected_normalized,
        schema_file=str(Path(schema_file).resolve()),
        schema_package_root=str(package_root),
        schema_package_sha256=package_info.package_sha256,
    )
    if not snapshot.provenance.source_name or not expected_source:
        return V4SnapshotVerification(
            status="unverifiable", source_path=None, actual_source_sha256=None,
            actual_normalized_sha256=None,
            errors=("Snapshot has no original source filename and SHA-256 fingerprint.",),
            **common,
        )

    if source_file is not None:
        selected_input = Path(source_file).expanduser().absolute()
        try:
            lexical_relative = selected_input.relative_to(root)
        except ValueError as exc:
            raise ValueError("Explicitly selected source XML must be inside the selected dossier root.") from exc
        cursor = root
        for part in lexical_relative.parts:
            cursor = cursor / part
            if cursor.is_symlink():
                raise ValueError("Explicitly selected source XML contains symbolic-link path components.")
        selected = selected_input.resolve()
        try:
            selected.relative_to(root)
        except ValueError as exc:
            raise ValueError("Explicitly selected source XML resolves outside the selected dossier root.") from exc
        if not selected.is_file() or selected.name != snapshot.provenance.source_name:
            raise ValueError("Explicitly selected source XML must exist and match the snapshot's recorded source filename.")
        candidates = (selected,)
    else:
        candidates = _safe_candidates(root, snapshot.provenance.source_name)
    if not candidates:
        return V4SnapshotVerification(
            status="missing_source", source_path=None, actual_source_sha256=None,
            actual_normalized_sha256=None,
            errors=("No matching source XML was found within the selected dossier root.",),
            **common,
        )
    if len(candidates) != 1:
        return V4SnapshotVerification(
            status="ambiguous_source", source_path=None, actual_source_sha256=None,
            actual_normalized_sha256=None,
            errors=(f"Found {len(candidates)} files named {snapshot.provenance.source_name}; select a dossier with a unique source filename.",),
            **common,
        )

    source = candidates[0]
    from hashlib import sha256
    actual_source = sha256(source.read_bytes()).hexdigest()
    if actual_source != expected_source:
        return V4SnapshotVerification(
            status="source_changed", source_path=str(source),
            actual_source_sha256=actual_source, actual_normalized_sha256=None,
            errors=("Original XML bytes do not match the stored source SHA-256.",),
            **common,
        )

    schema_errors = validate_v4_message(source, package)
    if schema_errors:
        return V4SnapshotVerification(
            status="schema_invalid", source_path=str(source),
            actual_source_sha256=actual_source, actual_normalized_sha256=None,
            errors=tuple(schema_errors),
            **common,
        )

    try:
        message = parse_v4_message(
            source,
            implementation_guide_version=snapshot.provenance.implementation_guide_version,
        )
        current = snapshot_message(message)
    except (OSError, ValueError) as exc:
        return V4SnapshotVerification(
            status="identity_mismatch", source_path=str(source),
            actual_source_sha256=actual_source, actual_normalized_sha256=None,
            errors=(f"Validated XML could not be normalized: {exc}",),
            **common,
        )

    # Detect source replacement during validation/parsing (best-effort TOCTOU guard).
    final_source_sha256 = sha256(source.read_bytes()).hexdigest()
    if final_source_sha256 != actual_source:
        return V4SnapshotVerification(
            status="source_changed", source_path=str(source),
            actual_source_sha256=final_source_sha256,
            actual_normalized_sha256=current.provenance.normalized_sha256,
            errors=("Original XML changed while schema validation and parsing were in progress.",),
            **common,
        )

    if (
        current.application_id != snapshot.application_id
        or current.sequence_number != snapshot.sequence_number
        or current.message_id != snapshot.message_id
        or current.submission_unit_id != snapshot.submission_unit_id
    ):
        errors.append("Reparsed XML application, sequence, message, or Submission Unit identity differs from the stored snapshot.")
    if current.provenance.normalized_sha256 != expected_normalized:
        errors.append("Reparsed normalized message fingerprint differs from the stored snapshot.")
    if errors:
        return V4SnapshotVerification(
            status="identity_mismatch", source_path=str(source),
            actual_source_sha256=actual_source,
            actual_normalized_sha256=current.provenance.normalized_sha256,
            errors=tuple(errors),
            **common,
        )
    return V4SnapshotVerification(
        status="verified", source_path=str(source),
        actual_source_sha256=actual_source,
        actual_normalized_sha256=current.provenance.normalized_sha256,
        errors=(),
        **common,
    )


def admit_verified_history_snapshot(
    snapshot: V4ApplicationSnapshot,
    verification: V4SnapshotVerification,
    decision: V4HistoryReviewDecision,
) -> V4HistoryAdmission:
    """Admit only the exact snapshot selected by a valid reviewer decision."""
    from .history_review import validate_review_decision
    validate_snapshot_integrity(snapshot)
    validate_review_decision(decision)
    selected_hash = (
        decision.discovered_normalized_sha256
        if decision.decision == "prefer_discovered"
        else decision.stored_normalized_sha256
        if decision.decision == "retain_stored"
        else None
    )
    decision_selects_snapshot = selected_hash == snapshot.provenance.normalized_sha256
    identity_matches = (
        decision.application_id == snapshot.application_id
        and decision.sequence_number == snapshot.sequence_number
        and decision.message_id == snapshot.message_id
        and decision.submission_unit_id == snapshot.submission_unit_id
    )
    admitted = (
        decision.decision in {"prefer_discovered", "retain_stored"}
        and decision_selects_snapshot
        and identity_matches
        and verification.verified
        and verification.application_id == snapshot.application_id
        and verification.sequence_number == snapshot.sequence_number
        and verification.message_id == snapshot.message_id
        and verification.submission_unit_id == snapshot.submission_unit_id
        and verification.expected_source_sha256 == snapshot.provenance.source_sha256
        and verification.actual_source_sha256 == snapshot.provenance.source_sha256
        and verification.expected_normalized_sha256 == snapshot.provenance.normalized_sha256
        and verification.actual_normalized_sha256 == snapshot.provenance.normalized_sha256
        and bool(verification.source_path)
        and len(verification.schema_package_sha256) == 64
    )
    reason = (
        "Reviewer-selected snapshot was revalidated against its source XML and selected ICH schema."
        if admitted else
        "Not admitted: reviewer selection, snapshot identity/fingerprint, and successful source/schema verification must all match. Deferred decisions never admit."
    )
    return V4HistoryAdmission(
        admitted=admitted,
        decision_id=decision.decision_id,
        decision=decision.decision,
        reviewer=decision.reviewer,
        rationale=decision.rationale,
        snapshot_normalized_sha256=snapshot.provenance.normalized_sha256,
        snapshot_source_sha256=snapshot.provenance.source_sha256,
        verification=verification,
        reason=reason,
    )




def build_source_verified_application_history(
    snapshots: tuple[V4ApplicationSnapshot, ...] | list[V4ApplicationSnapshot],
    admissions: tuple[V4HistoryAdmission, ...] | list[V4HistoryAdmission],
    *,
    baseline_start_sequence: int | None = None,
    baseline_evidence: str | None = None,
) -> V4ApplicationHistory:
    """Assemble history only from a one-to-one set of reviewer-admitted snapshots.

    Every supplied snapshot must have exactly one matching successful source
    verification and reviewer admission. The returned complete flag means
    that this admitted inventory is internally consistent and contiguous within
    its declared sequence scope. It does not authenticate the operator's
    population declaration or prove that every authority-transmitted message
    is represented.
    """
    supplied = tuple(snapshots)
    decisions = tuple(admissions)
    if not supplied:
        raise ValueError("At least one snapshot is required to assemble admitted application history.")
    if len(supplied) != len(decisions):
        raise ValueError("Every history snapshot must have exactly one reviewer admission.")

    application_ids = {item.application_id for item in supplied}
    if len(application_ids) != 1 or not next(iter(application_ids), "").strip():
        raise ValueError("All admitted snapshots must belong to one non-empty application identity.")
    application_id = next(iter(application_ids))

    if baseline_start_sequence is not None and (
        not isinstance(baseline_start_sequence, int)
        or isinstance(baseline_start_sequence, bool)
        or baseline_start_sequence < 1
    ):
        raise ValueError("Imported baseline starting sequence must be a positive integer.")
    if baseline_start_sequence is None and baseline_evidence:
        raise ValueError("Baseline evidence cannot be supplied without a starting sequence.")
    if baseline_start_sequence is not None and not (baseline_evidence or "").strip():
        raise ValueError("Imported baseline requires a non-empty scope evidence reference.")

    by_hash: dict[str, list[V4HistoryAdmission]] = {}
    for admission in decisions:
        by_hash.setdefault(admission.snapshot_normalized_sha256, []).append(admission)

    issues: list[V4HistoryIssue] = []
    ordered = tuple(sorted(
        supplied,
        key=lambda item: (
            item.sequence_number is None,
            item.sequence_number if item.sequence_number is not None else 0,
            item.message_id,
        ),
    ))
    seen_sequences: set[int] = set()
    seen_messages: set[str] = set()

    for snapshot in ordered:
        validate_snapshot_integrity(snapshot)
        matches = by_hash.get(snapshot.provenance.normalized_sha256, [])
        if len(matches) != 1:
            raise ValueError(
                "Each snapshot must match exactly one distinct reviewer admission by normalized fingerprint."
            )
        admission = matches[0]
        verification = admission.verification
        if not (
            admission.admitted
            and admission.decision in {"prefer_discovered", "retain_stored"}
            and admission.reviewer.strip()
            and admission.snapshot_source_sha256 == snapshot.provenance.source_sha256
            and verification.verified
            and verification.application_id == snapshot.application_id
            and verification.sequence_number == snapshot.sequence_number
            and verification.message_id == snapshot.message_id
            and verification.submission_unit_id == snapshot.submission_unit_id
            and verification.expected_source_sha256 == snapshot.provenance.source_sha256
            and verification.actual_source_sha256 == snapshot.provenance.source_sha256
            and verification.expected_normalized_sha256 == snapshot.provenance.normalized_sha256
            and verification.actual_normalized_sha256 == snapshot.provenance.normalized_sha256
            and bool(verification.source_path)
            and len(verification.schema_package_sha256) == 64
        ):
            raise ValueError(
                "History contains a snapshot without matching successful source verification and reviewer admission."
            )
        by_hash.pop(snapshot.provenance.normalized_sha256)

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
        if sequence is not None:
            seen_sequences.add(sequence)
        if snapshot.message_id in seen_messages:
            issues.append(V4HistoryIssue(
                "DUPLICATE_MESSAGE_ID", "error",
                f"Message identifier is duplicated: {snapshot.message_id}.", sequence,
            ))
        seen_messages.add(snapshot.message_id)

    if by_hash:
        raise ValueError("Reviewer admission ledger contains records not represented in the supplied snapshot inventory.")

    valid_sequences = sorted(value for value in seen_sequences if value > 0)
    if valid_sequences:
        expected_start = baseline_start_sequence if baseline_start_sequence is not None else 1
        if valid_sequences[0] != expected_start:
            issues.append(V4HistoryIssue(
                "BASELINE_START_MISMATCH" if baseline_start_sequence is not None else "INITIAL_SEQUENCE_NOT_ONE",
                "error",
                f"First admitted sequence is {valid_sequences[0]}, expected {expected_start}.",
                valid_sequences[0],
            ))
        for expected in range(expected_start, valid_sequences[-1] + 1):
            if expected not in seen_sequences:
                issues.append(V4HistoryIssue(
                    "SEQUENCE_GAP", "warning",
                    f"Sequence {expected} is absent from admitted history.", expected,
                ))

    return V4ApplicationHistory(
        application_id=application_id,
        snapshots=ordered,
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
            "source_verified_admitted_imported_baseline"
            if baseline_start_sequence is not None
            else "source_verified_admitted_from_sequence_one"
        ),
        authority_completeness_verified=False,
    )


def _admission_payload(record: dict) -> str:
    return json.dumps(record, sort_keys=True, separators=(",", ":"), ensure_ascii=False)


class V4HistoryAdmissionStore:
    """Append-only hash-chained JSONL ledger for verification/admission evidence.

    This is tamper-evident bookkeeping, not a digital signature, trusted
    timestamp service, or concurrency-safe transactional database.
    """

    def __init__(self, path: str | Path):
        self.path = Path(path)

    def read_all(self) -> tuple[dict, ...]:
        if not self.path.exists():
            return ()
        records: list[dict] = []
        previous_hash = None
        seen_ids: set[str] = set()
        with self.path.open("r", encoding="utf-8") as stream:
            for line_number, line in enumerate(stream, start=1):
                if not line.strip():
                    continue
                try:
                    record = json.loads(line)
                    supplied_hash = record.pop("record_sha256")
                    if record.get("previous_record_sha256") != previous_hash:
                        raise ValueError("Admission ledger chain is broken.")
                    record_id = record.get("record_id")
                    if not record_id or record_id in seen_ids:
                        raise ValueError("Missing or duplicate admission record ID.")
                    expected_hash = sha256(_admission_payload(record).encode("utf-8")).hexdigest()
                    if supplied_hash != expected_hash:
                        raise ValueError("Admission ledger record digest does not match.")
                    record["record_sha256"] = supplied_hash
                    records.append(record)
                    seen_ids.add(record_id)
                    previous_hash = supplied_hash
                except (TypeError, ValueError, KeyError, json.JSONDecodeError) as exc:
                    raise ValueError(f"Invalid admission ledger at line {line_number}: {exc}") from exc
        return tuple(records)

    def append(self, admission: V4HistoryAdmission) -> dict:
        existing = self.read_all()
        record = {
            "record_id": __import__("uuid").uuid4().hex,
            "recorded_at": datetime.now(timezone.utc).isoformat(),
            "previous_record_sha256": existing[-1]["record_sha256"] if existing else None,
            "admission": asdict(admission),
        }
        digest = sha256(_admission_payload(record).encode("utf-8")).hexdigest()
        record["record_sha256"] = digest
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with self.path.open("a", encoding="utf-8", newline="\n") as stream:
            stream.write(_admission_payload(record) + "\n")
        return record
