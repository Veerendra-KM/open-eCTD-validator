"""FDA v4 activity-history loading from an explicitly admitted message inventory.

This adapter verifies the manifest inventory, parses every admitted message,
reconciles the manifest application identity with parsed XML, and only then
constructs the normalized Submission-activity projection.
"""
from __future__ import annotations

from pathlib import Path

from .fda_history_admission import admit_fda_v4_history
from .message_parser import parse_v4_message
from .submission_activity import (
    V4SubmissionActivityProjection,
    project_submission_activities,
)


def load_admitted_fda_activity_projection(
    submission_root: str | Path,
    manifest_path: str | Path,
) -> V4SubmissionActivityProjection:
    """Return an evaluable activity projection or raise ValueError.

    The manifest application_id must exactly match the parsed application
    identity in every admitted XML message. This adapter does not authenticate
    the attester or independently prove that the declared inventory includes
    every FDA-transmitted message. It fails closed when the normalized activity
    model cannot represent the supplied history without ambiguity.
    """
    root = Path(submission_root).expanduser().resolve()
    admission = admit_fda_v4_history(root, manifest_path)
    if not admission.admitted:
        details = "; ".join(
            f"{issue.code}: {issue.message}" for issue in admission.issues
        )
        raise ValueError("FDA application history admission failed: " + details)

    messages = []
    declared_sequences = set(admission.sequence_numbers)
    for message_path in admission.message_files:
        message = parse_v4_message(
            message_path, implementation_guide_version="1.7"
        )
        if not message.application_id.strip():
            raise ValueError(
                f"Admitted message has no parsed application identity: "
                f"{message_path.relative_to(root)}."
            )
        if message.application_id != admission.application_id:
            raise ValueError(
                "FDA history manifest application_id does not match parsed "
                f"XML application identity in {message_path.relative_to(root)}: "
                f"manifest={admission.application_id!r}, "
                f"xml={message.application_id!r}."
            )
        sequence = message.submission_unit.sequence_number
        if sequence is None or sequence not in declared_sequences:
            raise ValueError(
                "Parsed sequence number is absent from the admitted manifest "
                f"inventory: {message_path.relative_to(root)}."
            )
        if message_path.parent.name.isdigit() and int(
            message_path.parent.name
        ) != sequence:
            raise ValueError(
                "Parsed sequence number does not match the numeric sequence "
                f"folder: {message_path.relative_to(root)}."
            )
        messages.append(message)

    projection = project_submission_activities(
        messages, admitted_history_complete=True
    )
    if not projection.evaluable:
        details = "; ".join(
            f"{issue.code}: {issue.message}" for issue in projection.issues
        )
        raise ValueError(
            "Admitted FDA activity history could not be projected safely: "
            + details
        )
    return projection


def project_source_verified_fda_activity_history(
    history,
    messages,
) -> V4SubmissionActivityProjection:
    """Project FDA Submission activities from an exactly admitted history.

    This entry point requires the upstream source-verification and reviewer-
    admission builder's history object. It does not treat a folder scan or a
    caller-provided boolean as proof of admission. The existing activity
    projection still applies its own contiguous-history and identity checks.
    """
    from .context_lifecycle import project_admitted_application_history

    supplied = tuple(messages)
    lifecycle = project_admitted_application_history(history, supplied)
    if lifecycle.status != "resolved":
        raise ValueError(
            "Source-verified FDA application history could not be projected: "
            + "; ".join(lifecycle.errors)
        )
    baseline = history.baseline
    projection = project_submission_activities(
        supplied,
        admitted_history_complete=True,
        baseline_start_sequence=(baseline.start_sequence if baseline is not None else None),
        baseline_evidence=(baseline.evidence_reference if baseline is not None else None),
    )
    if not projection.evaluable:
        details = "; ".join(
            f"{issue.code}: {issue.message}" for issue in projection.issues
        )
        raise ValueError(
            "Source-verified FDA Submission activity projection is not evaluable: "
            + details
        )
    return projection
