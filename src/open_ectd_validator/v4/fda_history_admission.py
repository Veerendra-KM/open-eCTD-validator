"""Fail-closed admission of an operator-attested FDA v4 application history.

The manifest proves the integrity and exact membership of the local message set
against an explicit operator declaration. It does not independently prove that
the declaration contains every message transmitted to FDA; that remains a
controlled sponsor-side provenance responsibility.
"""
from __future__ import annotations

from dataclasses import dataclass
import hashlib
import json
from pathlib import Path
from typing import Any


@dataclass(frozen=True, slots=True)
class FDAHistoryAdmissionIssue:
    code: str
    message: str


@dataclass(frozen=True, slots=True)
class FDAHistoryAdmission:
    application_id: str | None
    message_files: tuple[Path, ...]
    sequence_numbers: tuple[int, ...]
    attested_by: str | None
    attested_at: str | None
    evidence_reference: str | None
    issues: tuple[FDAHistoryAdmissionIssue, ...]

    @property
    def admitted(self) -> bool:
        return bool(self.message_files) and not self.issues


def admit_fda_v4_history(
    submission_root: str | Path,
    manifest_path: str | Path,
) -> FDAHistoryAdmission:
    """Verify a completeness-attested manifest against every local message.

    Manifest format:
      {
        "schema_version": 1,
        "application_id": "FDA application identity",
        "history_complete": true,
        "attested_by": "reviewer or controlled process",
        "attested_at": "ISO-8601 timestamp",
        "evidence_reference": "archive/export or controlled record reference",
        "messages": [
          {"path": "0000/submissionunit.xml", "sequence_number": 0,
           "sha256": "<64 lowercase hex characters>"}
        ]
      }

    A local folder scan is never treated as proof of completeness. A positive
    result means only that the supplied attestation is explicit and that its
    declared file inventory exactly matches the current local message files.
    """
    root = Path(submission_root).expanduser().resolve()
    manifest_input = Path(manifest_path).expanduser()
    issues: list[FDAHistoryAdmissionIssue] = []

    if not root.is_dir():
        return FDAHistoryAdmission(None, (), (), None, None, None, (
            FDAHistoryAdmissionIssue("SUBMISSION_ROOT_INVALID", "Submission root is not a readable directory."),
        ))
    if manifest_input.is_symlink():
        return FDAHistoryAdmission(None, (), (), None, None, None, (
            FDAHistoryAdmissionIssue("MANIFEST_UNAVAILABLE", "History manifest is a symbolic link."),
        ))
    manifest_file = manifest_input.resolve()
    try:
        manifest_file.relative_to(root)
    except ValueError:
        return FDAHistoryAdmission(None, (), (), None, None, None, (
            FDAHistoryAdmissionIssue("MANIFEST_OUTSIDE_ROOT", "History manifest must be stored inside the selected submission root."),
        ))
    if manifest_file.is_symlink() or not manifest_file.is_file():
        return FDAHistoryAdmission(None, (), (), None, None, None, (
            FDAHistoryAdmissionIssue("MANIFEST_UNAVAILABLE", "History manifest is missing or is a symbolic link."),
        ))

    try:
        payload: Any = json.loads(manifest_file.read_text(encoding="utf-8"))
    except (OSError, UnicodeError, json.JSONDecodeError) as exc:
        return FDAHistoryAdmission(None, (), (), None, None, None, (
            FDAHistoryAdmissionIssue("MANIFEST_UNREADABLE", f"History manifest could not be read as UTF-8 JSON: {exc}"),
        ))
    if not isinstance(payload, dict):
        return FDAHistoryAdmission(None, (), (), None, None, None, (
            FDAHistoryAdmissionIssue("MANIFEST_SHAPE_INVALID", "History manifest must be a JSON object."),
        ))

    application_id = payload.get("application_id")
    attested_by = payload.get("attested_by")
    attested_at = payload.get("attested_at")
    evidence_reference = payload.get("evidence_reference")
    if payload.get("schema_version") != 1:
        issues.append(FDAHistoryAdmissionIssue("MANIFEST_VERSION_UNSUPPORTED", "History manifest schema_version must be 1."))
    if payload.get("history_complete") is not True:
        issues.append(FDAHistoryAdmissionIssue("COMPLETENESS_NOT_ATTESTED", "history_complete must be explicitly true."))
    for field_name, value in (
        ("application_id", application_id),
        ("attested_by", attested_by),
        ("attested_at", attested_at),
        ("evidence_reference", evidence_reference),
    ):
        if not isinstance(value, str) or not value.strip():
            issues.append(FDAHistoryAdmissionIssue("MANIFEST_FIELD_MISSING", f"Manifest field {field_name!r} must be a non-empty string."))

    entries = payload.get("messages")
    if not isinstance(entries, list) or not entries:
        issues.append(FDAHistoryAdmissionIssue("MESSAGE_INVENTORY_MISSING", "Manifest messages must be a non-empty list."))
        entries = []

    declared: dict[str, tuple[int, str]] = {}
    for index, entry in enumerate(entries):
        if not isinstance(entry, dict):
            issues.append(FDAHistoryAdmissionIssue("MESSAGE_ENTRY_INVALID", f"Manifest message entry {index} must be an object."))
            continue
        relative = entry.get("path")
        sequence = entry.get("sequence_number")
        digest = entry.get("sha256")
        if not isinstance(relative, str) or not relative.strip():
            issues.append(FDAHistoryAdmissionIssue("MESSAGE_PATH_INVALID", f"Manifest message entry {index} has no valid path."))
            continue
        lexical_candidate = root / relative
        if lexical_candidate.is_symlink():
            issues.append(FDAHistoryAdmissionIssue("MESSAGE_FILE_UNAVAILABLE", f"Declared message is a symbolic link: {relative}"))
            continue
        candidate = lexical_candidate.resolve()
        try:
            candidate.relative_to(root)
        except ValueError:
            issues.append(FDAHistoryAdmissionIssue("MESSAGE_PATH_ESCAPE", f"Manifest path escapes submission root: {relative}"))
            continue
        if candidate.is_symlink() or not candidate.is_file():
            issues.append(FDAHistoryAdmissionIssue("MESSAGE_FILE_UNAVAILABLE", f"Declared message is missing or a symbolic link: {relative}"))
            continue
        normalized = candidate.relative_to(root).as_posix()
        if normalized in declared:
            issues.append(FDAHistoryAdmissionIssue("MESSAGE_PATH_DUPLICATE", f"Manifest declares the same message more than once: {normalized}"))
            continue
        if not isinstance(sequence, int) or isinstance(sequence, bool) or sequence < 0:
            issues.append(FDAHistoryAdmissionIssue("SEQUENCE_INVALID", f"Invalid sequence_number for {normalized}."))
            continue
        if candidate.parent.name.isdigit() and int(candidate.parent.name) != sequence:
            issues.append(FDAHistoryAdmissionIssue("SEQUENCE_PATH_MISMATCH", f"Declared sequence does not match parent folder for {normalized}."))
        if not isinstance(digest, str) or len(digest) != 64 or any(c not in "0123456789abcdef" for c in digest.lower()):
            issues.append(FDAHistoryAdmissionIssue("MESSAGE_HASH_INVALID", f"Invalid SHA-256 value for {normalized}."))
            continue
        actual = hashlib.sha256(candidate.read_bytes()).hexdigest()
        if actual != digest.lower():
            issues.append(FDAHistoryAdmissionIssue("MESSAGE_HASH_MISMATCH", f"SHA-256 mismatch for {normalized}."))
        declared[normalized] = (sequence, digest.lower())

    discovered: set[str] = set()
    try:
        for candidate in root.rglob("*"):
            if candidate.name.casefold() != "submissionunit.xml":
                continue
            if candidate.is_symlink() or not candidate.is_file():
                issues.append(FDAHistoryAdmissionIssue("DISCOVERED_MESSAGE_UNSAFE", f"Discovered message is not a regular file: {candidate}"))
                continue
            discovered.add(candidate.resolve().relative_to(root).as_posix())
    except OSError as exc:
        issues.append(FDAHistoryAdmissionIssue("MESSAGE_DISCOVERY_FAILED", f"Could not inventory local Submission Unit messages: {exc}"))

    for missing in sorted(discovered - set(declared)):
        issues.append(FDAHistoryAdmissionIssue("UNDECLARED_LOCAL_MESSAGE", f"Local Submission Unit message is absent from manifest: {missing}"))
    for extra in sorted(set(declared) - discovered):
        issues.append(FDAHistoryAdmissionIssue("DECLARED_MESSAGE_NOT_DISCOVERED", f"Manifest message is not in the discovered message inventory: {extra}"))

    sequences = tuple(sorted({value[0] for value in declared.values()}))
    return FDAHistoryAdmission(
        application_id=application_id if isinstance(application_id, str) else None,
        message_files=tuple(root / path for path in sorted(declared)),
        sequence_numbers=sequences,
        attested_by=attested_by if isinstance(attested_by, str) else None,
        attested_at=attested_at if isinstance(attested_at, str) else None,
        evidence_reference=evidence_reference if isinstance(evidence_reference, str) else None,
        issues=tuple(issues),
    )
