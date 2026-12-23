"""Application-level FDA Submission declaration ledger.

The ledger deliberately preserves declarations before activity grouping. It
does not decide whether a Submission Unit Type starts a new regulatory
activity. That classification remains not_evaluable until an authoritative
FDA source mapping is implemented and versioned.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Iterable

from .models import V4Identifier, V4Message


@dataclass(frozen=True, slots=True)
class FDA562Declaration:
    application_id: str
    sequence_number: int | None
    message_id: str
    source_xml: str | None
    declaration_index: int
    submission_unit_type_code: str | None
    submission_unit_type_code_system: str | None
    submission_type_code: str | None
    submission_type_code_system: str | None
    identifiers: tuple[V4Identifier, ...]
    activity_start_classification: str = "not_evaluable"
    classification_source: str | None = None
    classification_reason: str = (
        "Authoritative FDA Submission Unit Type activity-start mapping "
        "has not yet been established."
    )


@dataclass(frozen=True, slots=True)
class FDA562LedgerIssue:
    code: str
    message: str
    sequence_number: int | None = None
    message_id: str | None = None


@dataclass(frozen=True, slots=True)
class FDA562DeclarationLedger:
    application_id: str
    declarations: tuple[FDA562Declaration, ...]
    issues: tuple[FDA562LedgerIssue, ...]
    history_attested: bool

    @property
    def evaluable_for_562(self) -> bool:
        """False until both history and source-derived start classification exist."""
        return (
            self.history_attested
            and not self.issues
            and bool(self.declarations)
            and all(
                item.activity_start_classification in {"new_activity", "continuation"}
                and bool(item.classification_source)
                for item in self.declarations
            )
        )


def build_fda_562_declaration_ledger(
    messages: Iterable[V4Message],
    *,
    admitted_history_complete: bool = False,
) -> FDA562DeclarationLedger:
    """Create a lossless per-declaration ledger without merging repeated IDs.

    Every Submission element becomes a separate row in source order within its
    message. UUID and legacy OID/sequence values are retained exactly as parsed.
    Duplicate UUIDs remain visible as separate declarations for a future 562
    evaluator. No Submission Unit Type is interpreted by this function.
    """
    supplied = tuple(messages)
    if not supplied:
        raise ValueError("At least one v4.0 message is required for the FDA 562 ledger.")

    application_ids = {item.application_id for item in supplied}
    if len(application_ids) != 1 or not next(iter(application_ids), "").strip():
        raise ValueError("All messages must belong to one non-empty application identity.")
    application_id = next(iter(application_ids))

    issues: list[FDA562LedgerIssue] = []
    declarations: list[FDA562Declaration] = []
    ordered_messages = sorted(
        supplied,
        key=lambda item: (
            item.submission_unit.sequence_number
            if item.submission_unit.sequence_number is not None else -1,
            item.message_id,
        ),
    )

    seen_sequences: dict[int, str] = {}
    for message in ordered_messages:
        sequence = message.submission_unit.sequence_number
        previous_message = seen_sequences.get(sequence) if sequence is not None else None
        if previous_message is not None and previous_message != message.message_id:
            issues.append(FDA562LedgerIssue(
                "DUPLICATE_SEQUENCE_NUMBER",
                "Multiple messages share one sequence number; declaration order across those messages is ambiguous.",
                sequence,
                message.message_id,
            ))
        elif sequence is not None:
            seen_sequences[sequence] = message.message_id

        submissions = message.submission_unit.submissions
        if not submissions:
            issues.append(FDA562LedgerIssue(
                "SUBMISSION_ELEMENT_MISSING",
                "The Submission Unit contains no Submission declaration.",
                sequence,
                message.message_id,
            ))
            continue

        for declaration_index, submission in enumerate(submissions):
            declarations.append(FDA562Declaration(
                application_id=application_id,
                sequence_number=sequence,
                message_id=message.message_id,
                source_xml=str(message.source_xml) if message.source_xml is not None else None,
                declaration_index=declaration_index,
                submission_unit_type_code=message.submission_unit.submission_unit_type,
                submission_unit_type_code_system=(
                    message.submission_unit.submission_unit_type_code_system
                ),
                submission_type_code=submission.code,
                submission_type_code_system=submission.code_system,
                identifiers=tuple(submission.identifiers),
            ))

    if not admitted_history_complete:
        issues.append(FDA562LedgerIssue(
            "ADMITTED_HISTORY_NOT_ATTESTED",
            "The declaration ledger is not eligible for application-wide criterion evaluation without admitted-history attestation.",
        ))

    return FDA562DeclarationLedger(
        application_id=application_id,
        declarations=tuple(declarations),
        issues=tuple(issues),
        history_attested=admitted_history_complete,
    )
