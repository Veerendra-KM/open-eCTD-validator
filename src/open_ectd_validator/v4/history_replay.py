"""Verified reconstruction of application history from the local JSONL archive.

Archived snapshots are integrity checked before reconstruction. Source paths are
not reopened or trusted during replay; the immutable normalized payload and its
fingerprint are the replay source.
"""
from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path

from .application_history import (
    V4ApplicationSnapshot,
    V4JsonlSnapshotStore,
    build_application_history,
    validate_snapshot_integrity,
)
from .models import (
    V4ContextOfUse,
    V4DocumentReference,
    V4Identifier,
    V4KeywordDefinition,
    V4KeywordValue,
    V4Message,
    V4Submission,
    V4SubmissionUnit,
)


@dataclass(frozen=True, slots=True)
class V4ArchivedApplicationHistory:
    """A verified, contiguous application history reconstructed from snapshots."""

    application_id: str
    snapshots: tuple[V4ApplicationSnapshot, ...]
    messages: tuple[V4Message, ...]
    sequence_numbers: tuple[int, ...]


def _identifier(value: dict | None) -> V4Identifier | None:
    if value is None:
        return None
    if not isinstance(value, dict):
        raise ValueError("Archived identifier must be an object.")
    return V4Identifier(root=value["root"], extension=value.get("extension"))


def _message_from_snapshot(snapshot: V4ApplicationSnapshot) -> V4Message:
    validate_snapshot_integrity(snapshot)
    try:
        payload = json.loads(snapshot.normalized_payload)
        unit_data = payload["submission_unit"]
        contexts = tuple(
            V4ContextOfUse(
                context_of_use_id=item["context_of_use_id"],
                document_reference_id=item.get("document_reference_id"),
                code=item.get("code"),
                code_system=item.get("code_system"),
                keywords=item.get("keywords") or {},
                status_code=item.get("status_code", "active"),
                priority_number=item.get("priority_number"),
                related_context_of_use_ids=tuple(item.get("related_context_of_use_ids") or ()),
                identifier=_identifier(item.get("identifier")),
            )
            for item in unit_data.get("context_of_use", ())
        )
        documents = tuple(
            V4DocumentReference(
                document_id=item["document_id"],
                file_path=Path(item["file_path"]) if item.get("file_path") else None,
                checksum=item.get("checksum"),
                checksum_algorithm=item.get("checksum_algorithm"),
                identifier=_identifier(item.get("identifier")),
                title=item.get("title"),
                media_type=item.get("media_type"),
                language=item.get("language"),
                source_submission_unit=item.get("source_submission_unit"),
            )
            for item in unit_data.get("document_references", ())
        )
        definitions = tuple(
            V4KeywordDefinition(
                code=item.get("code"),
                code_system=item.get("code_system"),
                status_code=item.get("status_code"),
                values=tuple(
                    V4KeywordValue(
                        code=value.get("code"),
                        code_system=value.get("code_system"),
                        display_name=value.get("display_name"),
                    )
                    for value in item.get("values", ())
                ),
            )
            for item in payload.get("keyword_definitions", ())
        )
        submissions = tuple(
            V4Submission(
                identifiers=tuple(
                    V4Identifier(root=value["root"], extension=value.get("extension"))
                    for value in item.get("identifiers", ())
                ),
                code=item.get("code"),
                code_system=item.get("code_system"),
            )
            for item in unit_data.get("submissions", ())
        )
        unit = V4SubmissionUnit(
            submission_unit_id=unit_data["submission_unit_id"],
            submission_unit_type=unit_data.get("submission_unit_type"),
            sequence_number=unit_data.get("sequence_number"),
            context_of_use=contexts,
            document_references=documents,
            submission_unit_type_code_system=unit_data.get("submission_unit_type_code_system"),
            submissions=submissions,
        )
        return V4Message(
            message_id=payload["message_id"],
            application_id=payload["application_id"],
            submission_unit=unit,
            # Do not restore an untrusted/stale source path as an active source.
            source_xml=None,
            metadata=payload.get("metadata") or {},
            implementation_guide_version=payload.get("implementation_guide_version"),
            keyword_definitions=definitions,
        )
    except (KeyError, TypeError, ValueError) as exc:
        raise ValueError(
            f"Archived snapshot {snapshot.message_id} cannot be reconstructed: {exc}"
        ) from exc


def load_archived_application_history(
    store_path: str | Path,
    application_id: str,
) -> V4ArchivedApplicationHistory:
    """Load, verify, reconstruct and completeness-check one application archive.

    No partial history is returned. Missing sequence numbers, duplicate
    identities, unsupported contracts or integrity failures raise ValueError.
    The archive's completeness is limited to records actually persisted in it;
    it cannot prove that every authority-transmitted sequence was archived.
    """
    if not isinstance(application_id, str) or not application_id.strip():
        raise ValueError("A non-empty application_id is required.")
    records = V4JsonlSnapshotStore(store_path).read_all()
    selected = tuple(item for item in records if item.application_id == application_id)
    if not selected:
        raise ValueError(f"No archived history exists for application {application_id!r}.")
    for snapshot in selected:
        validate_snapshot_integrity(snapshot)
    ordered = tuple(sorted(
        selected,
        key=lambda item: (
            item.sequence_number is None,
            item.sequence_number if item.sequence_number is not None else 0,
            item.message_id,
        ),
    ))
    messages = tuple(_message_from_snapshot(item) for item in ordered)
    history = build_application_history(messages)
    if not history.complete:
        details = "; ".join(f"{item.code}: {item.message}" for item in history.issues)
        raise ValueError(f"Archived application history is incomplete or inconsistent: {details}")
    return V4ArchivedApplicationHistory(
        application_id=application_id,
        snapshots=ordered,
        messages=messages,
        sequence_numbers=history.sequence_numbers,
    )
