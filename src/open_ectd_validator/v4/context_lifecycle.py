"""Evidence-preserving projection of current eCTD v4.0 Contexts of Use.

The projection models Context of Use lifecycle events and is consumed by
selected FDA and PMDA evaluation paths. It validates the local history graph
and preserves unresolved cases as not-evaluable. The caller remains
responsible for establishing complete application history and regional scope.
The implementation is not, by itself, a claim of complete ICH v1.7 conformance.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Iterable

from .application_history import V4ApplicationHistory, snapshot_message
from .models import V4ContextOfUse, V4Message


@dataclass(frozen=True, slots=True)
class V4ContextEvent:
    """A Context of Use occurrence tied to its source message and sequence."""

    message: V4Message
    context: V4ContextOfUse
    sequence_number: int


@dataclass(frozen=True, slots=True)
class V4ContextLifecycleProjection:
    """Resolved current view plus explicit lifecycle evidence."""

    status: str
    application_id: str
    current_contexts: tuple[V4ContextEvent, ...] = ()
    suspended_context_ids: tuple[str, ...] = ()
    replaced_context_ids: tuple[str, ...] = ()
    errors: tuple[str, ...] = ()




def project_admitted_application_history(
    history: V4ApplicationHistory,
    messages: Iterable[V4Message],
) -> V4ContextLifecycleProjection:
    """Project lifecycle state only from messages matching a complete admitted history.

    The history must have been assembled by the source-verification/admission
    workflow. Every parsed message is re-snapshotted and compared to the
    admitted inventory, preventing a caller from projecting a different or
    partial message set against an unrelated history record.
    """
    supplied = tuple(messages)
    if not history.complete:
        return V4ContextLifecycleProjection(
            status="not_evaluable",
            application_id=history.application_id,
            errors=("Admitted application history is structurally incomplete.",),
        )
    if history.completeness_basis not in {
        "source_verified_admitted_from_sequence_one",
        "source_verified_admitted_imported_baseline",
    }:
        return V4ContextLifecycleProjection(
            status="not_evaluable",
            application_id=history.application_id,
            errors=("Application history was not assembled from source-verified reviewer admissions.",),
        )
    if not supplied:
        return V4ContextLifecycleProjection(
            status="not_evaluable",
            application_id=history.application_id,
            errors=("No parsed messages were supplied for admitted-history projection.",),
        )
    if any(message.application_id != history.application_id for message in supplied):
        return V4ContextLifecycleProjection(
            status="not_evaluable",
            application_id=history.application_id,
            errors=("Parsed messages do not match the admitted history application identity.",),
        )
    try:
        discovered = tuple(sorted(
            (snapshot_message(message) for message in supplied),
            key=lambda item: (
                item.sequence_number is None,
                item.sequence_number if item.sequence_number is not None else 0,
                item.message_id,
            ),
        ))
    except (TypeError, ValueError) as exc:
        return V4ContextLifecycleProjection(
            status="not_evaluable",
            application_id=history.application_id,
            errors=(f"Parsed message snapshot could not be verified: {exc}",),
        )
    expected = tuple(sorted(
        history.snapshots,
        key=lambda item: (
            item.sequence_number is None,
            item.sequence_number if item.sequence_number is not None else 0,
            item.message_id,
        ),
    ))
    if discovered != expected:
        return V4ContextLifecycleProjection(
            status="not_evaluable",
            application_id=history.application_id,
            errors=("Parsed messages do not exactly match the source-verified admitted snapshot inventory.",),
        )
    return project_current_contexts(supplied, history_complete=True)

def _context_group_identity(context: V4ContextOfUse) -> tuple[str, str, tuple[tuple[str, str], ...]] | None:
    """Return exact coded context-group identity without collapsing keywords."""
    code = (context.code or "").strip()
    code_system = (context.code_system or "").strip()
    if not code or not code_system:
        return None
    pairs = context.keyword_pairs
    if not pairs and context.keywords:
        legacy_pairs = []
        for key, value in context.keywords.items():
            if "|" not in key:
                return None
            keyword_system, _legacy_code = key.split("|", 1)
            keyword_code = str(value).strip()
            if not keyword_system.strip() or not keyword_code:
                return None
            legacy_pairs.append((keyword_code, keyword_system.strip()))
        pairs = tuple(legacy_pairs)
    normalized = []
    for keyword_code, keyword_system in pairs:
        keyword_code = (keyword_code or "").strip()
        keyword_system = (keyword_system or "").strip()
        if not keyword_code or not keyword_system:
            return None
        normalized.append((keyword_code, keyword_system))
    return code, code_system, tuple(sorted(normalized))


def project_current_contexts(
    messages: Iterable[V4Message],
    *,
    history_complete: bool = False,
) -> V4ContextLifecycleProjection:
    """Resolve active, unreplaced CoUs only after explicit completeness attestation.

    history_complete is a caller-owned attestation that the supplied messages
    cover the intended application-history boundary. The projection independently
    checks sequence uniqueness and gaps within the supplied range, then validates
    the local lifecycle graph. A true value does not authenticate the attester or
    prove that the selected local dossier contains every authority-transmitted
    sequence. Imported baselines beginning above sequence 1 require an explicit
    upstream scope decision; the projection does not infer that boundary.
    """
    supplied = tuple(messages)
    application_ids = {message.application_id for message in supplied}
    application_id = next(iter(application_ids)) if len(application_ids) == 1 else ""
    errors: list[str] = []

    if not supplied:
        return V4ContextLifecycleProjection(
            status="not_evaluable",
            application_id="",
            errors=("No messages were supplied.",),
        )
    if len(application_ids) != 1 or not application_id:
        return V4ContextLifecycleProjection(
            status="not_evaluable",
            application_id="",
            errors=("Messages do not belong to one identified application.",),
        )

    by_sequence: dict[int, V4Message] = {}
    for message in supplied:
        sequence = message.submission_unit.sequence_number
        if sequence is None or sequence < 1:
            errors.append(f"Message {message.message_id!r} has no valid positive sequence number.")
            continue
        if sequence in by_sequence:
            errors.append(f"Application history contains more than one message for sequence {sequence}.")
            continue
        by_sequence[sequence] = message

    if errors:
        return V4ContextLifecycleProjection(
            status="not_evaluable",
            application_id=application_id,
            errors=tuple(errors),
        )

    if not history_complete:
        return V4ContextLifecycleProjection(
            status="not_evaluable",
            application_id=application_id,
            errors=("Application-history completeness was not explicitly attested by the caller.",),
        )

    # Preserve sequence order independently of the order supplied by the caller.
    ordered_messages = tuple(by_sequence[number] for number in sorted(by_sequence))
    latest_by_id: dict[str, V4ContextEvent] = {}
    seen_sequence_by_id: dict[str, int] = {}
    history_by_id: dict[str, list[V4ContextEvent]] = {}
    replaced_ids: set[str] = set()
    replacement_sequence_by_id: dict[str, int] = {}
    replacement_edges: list[tuple[str, str, int]] = []

    for message in ordered_messages:
        sequence = message.submission_unit.sequence_number
        assert sequence is not None
        seen_in_message: set[str] = set()

        for context in message.submission_unit.context_of_use:
            context_id = context.context_of_use_id.strip()
            if not context_id:
                errors.append(f"Sequence {sequence} contains a Context of Use without an identifier.")
                continue
            if context_id in seen_in_message:
                errors.append(
                    f"Sequence {sequence} contains duplicate Context of Use identifier {context_id!r}."
                )
                continue
            seen_in_message.add(context_id)

            status = (context.status_code or "").strip().lower()
            if status not in {"active", "suspended"}:
                errors.append(
                    f"Context of Use {context_id!r} in sequence {sequence} has unknown or missing status {status!r}."
                )
                continue

            previous_sequence = seen_sequence_by_id.get(context_id)
            if previous_sequence is not None:
                if sequence <= previous_sequence:
                    errors.append(
                        f"Context of Use {context_id!r} does not have strictly increasing sequence history."
                    )
                    continue
                previous = latest_by_id[context_id].context
                previous_status = (previous.status_code or "").strip().lower()
                if previous_status == "suspended":
                    errors.append(
                        f"Suspended Context of Use {context_id!r} reappears in a later sequence."
                    )
                    continue
                if status == "active":
                    errors.append(
                        f"Context of Use {context_id!r} is resubmitted as active without a lifecycle operation."
                    )
                    continue

            if status == "active" and not context.document_reference_id:
                errors.append(
                    f"Active Context of Use {context_id!r} in sequence {sequence} has no Document Reference."
                )
                continue

            related_ids = tuple(item.strip() for item in context.related_context_of_use_ids)
            if len(set(related_ids)) != len(related_ids):
                errors.append(
                    f"Context of Use {context_id!r} contains duplicate replacement references."
                )
                continue
            if related_ids and status != "active":
                errors.append(
                    f"Non-active Context of Use {context_id!r} carries replacement references."
                )
                continue

            for related_id in related_ids:
                if not related_id:
                    errors.append(
                        f"Context of Use {context_id!r} contains an empty replacement reference."
                    )
                    continue
                replacement_edges.append((context_id, related_id, sequence))

            event = V4ContextEvent(message=message, context=context, sequence_number=sequence)
            latest_by_id[context_id] = event
            history_by_id.setdefault(context_id, []).append(event)
            seen_sequence_by_id[context_id] = sequence

    # Resolve each edge against the latest prior occurrence of the referenced
    # CoU. It must have been active and share the exact coded group identity.
    for replacing_id, replaced_id, sequence in sorted(
        replacement_edges, key=lambda edge: (edge[2], edge[0], edge[1])
    ):
        prior_events = [
            event for event in history_by_id.get(replaced_id, ())
            if event.sequence_number < sequence
        ]
        if not prior_events:
            errors.append(
                f"Replacement from Context of Use {replacing_id!r} references unknown or non-prior CoU {replaced_id!r}."
            )
            continue
        target_event = max(prior_events, key=lambda event: event.sequence_number)
        target_status = (target_event.context.status_code or "").strip().lower()
        if target_status != "active":
            errors.append(
                f"Replacement from Context of Use {replacing_id!r} references CoU {replaced_id!r} that was not active."
            )
            continue
        previous_replacement_sequence = replacement_sequence_by_id.get(replaced_id)
        if previous_replacement_sequence is not None and previous_replacement_sequence < sequence:
            errors.append(
                f"Replacement from Context of Use {replacing_id!r} references CoU {replaced_id!r} that was already replaced in an earlier sequence."
            )
            continue
        replacing_events = [
            event for event in history_by_id.get(replacing_id, ())
            if event.sequence_number == sequence
        ]
        if not replacing_events:
            errors.append(
                f"Replacement source Context of Use {replacing_id!r} has no event in sequence {sequence}."
            )
            continue
        source_identity = _context_group_identity(replacing_events[-1].context)
        target_identity = _context_group_identity(target_event.context)
        if source_identity is None or target_identity is None:
            errors.append(
                f"Replacement between Contexts of Use {replacing_id!r} and {replaced_id!r} cannot be evaluated because coded context-group identity is incomplete."
            )
            continue
        if source_identity != target_identity:
            errors.append(
                f"Replacement between Contexts of Use {replacing_id!r} and {replaced_id!r} changes the coded context group."
            )
            continue
        replacement_sequence_by_id.setdefault(replaced_id, sequence)
        replaced_ids.add(replaced_id)

    if errors:
        return V4ContextLifecycleProjection(
            status="not_evaluable",
            application_id=application_id,
            replaced_context_ids=tuple(sorted(replaced_ids)),
            errors=tuple(errors),
        )

    suspended_ids = {
        context_id
        for context_id, event in latest_by_id.items()
        if (event.context.status_code or "").strip().lower() == "suspended"
    }
    current = tuple(
        event
        for context_id, event in latest_by_id.items()
        if (event.context.status_code or "").strip().lower() == "active"
        and context_id not in replaced_ids
    )
    current = tuple(sorted(
        current,
        key=lambda event: (
            event.sequence_number,
            event.context.context_of_use_id,
        ),
    ))

    return V4ContextLifecycleProjection(
        status="resolved",
        application_id=application_id,
        current_contexts=current,
        suspended_context_ids=tuple(sorted(suspended_ids)),
        replaced_context_ids=tuple(sorted(replaced_ids)),
    )
