"""Conservative discovery of complete local eCTD v4.0 application history.

Discovery is read-only. It does not prove that a supplied dossier root contains
every submission ever transmitted to an authority; it only establishes a
contiguous, internally consistent history within the selected local root.
"""
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from .application_history import build_application_history
from .history_discovery import discover_v4_message_paths
from .message_parser import parse_v4_message


@dataclass(frozen=True, slots=True)
class V4LocalHistoryInventory:
    application_id: str
    current_message: Path
    prior_message_files: tuple[Path, ...]
    sequence_numbers: tuple[int, ...]
    inspected_message_files: int


def discover_complete_local_application_history(
    dossier_root: str | Path,
    current_message: str | Path,
    *,
    max_xml_files: int = 25000,
) -> V4LocalHistoryInventory:
    """Discover contiguous history from numbered sequence folders.

    Only files named submissionunit.xml directly inside numeric sequence
    folders are admitted. Any scan issue, missing current message, malformed
    candidate, identity ambiguity, sequence-folder mismatch, duplicate, or gap
    causes a hard failure rather than partial history being passed downstream.
    The caller remains responsible for selecting and running the official schema
    package and establishing that the chosen dossier root is authoritative.
    """
    root = Path(dossier_root).expanduser().resolve()
    current = Path(current_message).expanduser().resolve()
    try:
        current.relative_to(root)
    except ValueError as exc:
        raise ValueError("Current Submission Unit XML must be inside the selected dossier root.") from exc

    discovery = discover_v4_message_paths(root, max_xml_files=max_xml_files)
    if discovery.scan_limit_reached:
        raise ValueError("Application history discovery stopped at its XML scan limit; history is incomplete.")
    if discovery.issues:
        codes = ", ".join(sorted({item.code for item in discovery.issues}))
        raise ValueError(f"Application history discovery encountered dossier issues: {codes}.")

    candidates = tuple(
        path for path in discovery.candidate_paths
        if path.name.casefold() == "submissionunit.xml"
        and path.parent.name.isdigit()
    )
    if current not in candidates:
        raise ValueError("Current message was not discovered as submissionunit.xml in a numeric sequence folder.")

    parsed = []
    for path in candidates:
        message = parse_v4_message(path, implementation_guide_version="1.7")
        if not message.application_id.strip():
            raise ValueError(f"Discovered message has no application identity: {path}.")
        folder_sequence = int(path.parent.name)
        if message.submission_unit.sequence_number != folder_sequence:
            raise ValueError(
                f"Sequence folder {folder_sequence} does not match message sequence "
                f"{message.submission_unit.sequence_number!r}: {path}."
            )
        parsed.append((path, message))

    current_message_model = next(message for path, message in parsed if path == current)
    application_messages = [
        (path, message) for path, message in parsed
        if message.application_id == current_message_model.application_id
    ]
    ordered = sorted(
        application_messages,
        key=lambda item: item[1].submission_unit.sequence_number or 0,
    )
    current_sequence = current_message_model.submission_unit.sequence_number
    latest_sequence = ordered[-1][1].submission_unit.sequence_number
    if current_sequence != latest_sequence:
        raise ValueError(
            f"Current message is sequence {current_sequence}, but discovered application history "
            f"continues through sequence {latest_sequence}; future sequences cannot be used as prior history."
        )

    history = build_application_history(message for _, message in application_messages)
    if not history.complete:
        details = "; ".join(issue.message for issue in history.issues)
        raise ValueError(f"Discovered application history is incomplete or inconsistent: {details}")

    prior = tuple(path for path, _ in ordered if path != current)
    return V4LocalHistoryInventory(
        application_id=current_message_model.application_id,
        current_message=current,
        prior_message_files=prior,
        sequence_numbers=tuple(
            message.submission_unit.sequence_number for _, message in ordered
            if message.submission_unit.sequence_number is not None
        ),
        inspected_message_files=len(candidates),
    )
