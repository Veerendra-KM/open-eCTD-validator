"""ICH eCTD v4.0 Context of Use relationship and lifecycle intelligence.

Lifecycle is applied to Context of Use identities. Document entities have no
New/Replace/Append/Delete lifecycle state in this model.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Iterable, Mapping

from .models import V4ContextOfUse, V4Message


@dataclass(frozen=True, slots=True)
class V4Finding:
    rule_id: str
    severity: str
    message: str
    context_of_use_id: str | None = None
    document_id: str | None = None


@dataclass(frozen=True, slots=True)
class V4RelationshipResult:
    findings: tuple[V4Finding, ...]
    document_usage: Mapping[str, tuple[str, ...]]
    known_document_ids: tuple[str, ...]


@dataclass(frozen=True, slots=True)
class V4LifecycleEvent:
    message_id: str
    sequence_number: int | None
    context_of_use_id: str
    event: str
    related_context_ids: tuple[str, ...] = ()
    document_id: str | None = None


@dataclass(frozen=True, slots=True)
class V4LifecycleResult:
    events: tuple[V4LifecycleEvent, ...]
    findings: tuple[V4Finding, ...]
    final_context_status: Mapping[str, str]
    document_reuse: Mapping[str, tuple[str, ...]]


def _context_signature(context: V4ContextOfUse) -> tuple[str | None, str | None, tuple[tuple[str, str], ...]]:
    return (
        context.code,
        context.code_system,
        tuple(sorted((str(key), str(value)) for key, value in context.keywords.items())),
    )


def _status(context: V4ContextOfUse) -> str:
    return (context.status_code or "").strip().lower()


_LEGACY_LEAF_OID = "2.16.840.1.113883.3.989.2.2.1.13.1"


def _is_legacy_leaf_reference(identifier: str | None) -> bool:
    return bool(identifier and identifier.startswith(_LEGACY_LEAF_OID + "#"))


def analyze_v4_relationships(messages: Iterable[V4Message]) -> V4RelationshipResult:
    """Resolve CoU-to-document links across an ordered set of submission units."""
    findings: list[V4Finding] = []
    known_documents: dict[str, object] = {}
    usage: dict[str, list[str]] = {}

    for message in messages:
        unit = message.submission_unit
        unit_context_ids: set[str] = set()
        for document in unit.document_references:
            if not document.document_id:
                findings.append(V4Finding(
                    "ICH4-DOC-001", "error", "Document element has no usable identifier."
                ))
                continue
            if document.document_id in unit_context_ids:
                findings.append(V4Finding(
                    "ICH4-DOC-002", "error",
                    f"Duplicate Document identifier in submission unit: {document.document_id}",
                    document_id=document.document_id,
                ))
            known_documents[document.document_id] = document
            unit_context_ids.add(document.document_id)

        context_ids: set[str] = set()
        referenced_in_unit: set[str] = set()
        for context in unit.context_of_use:
            context_id = context.context_of_use_id or None
            if not context_id:
                findings.append(V4Finding(
                    "ICH4-COU-001", "error", "Context of Use has no usable identifier."
                ))
            elif context_id in context_ids:
                findings.append(V4Finding(
                    "ICH4-COU-002", "error",
                    f"Duplicate Context of Use identifier in submission unit: {context_id}",
                    context_of_use_id=context_id,
                ))
            else:
                context_ids.add(context_id)

            status = _status(context)
            document_id = context.document_reference_id
            if status == "active" and not document_id:
                findings.append(V4Finding(
                    "ICH4-COU-003", "error",
                    "An active Context of Use must reference a Document.",
                    context_of_use_id=context_id,
                ))
            if status == "suspended" and document_id:
                findings.append(V4Finding(
                    "ICH4-COU-004", "error",
                    "A suspended Context of Use should not include a Document Reference.",
                    context_of_use_id=context_id,
                    document_id=document_id,
                ))
            if status not in {"active", "suspended"}:
                severity = "error" if not status else "warning"
                message_text = (
                    "Context of Use is missing its statusCode."
                    if not status else f"Unrecognized Context of Use status code: {status}"
                )
                findings.append(V4Finding(
                    "ICH4-COU-005", severity, message_text,
                    context_of_use_id=context_id,
                ))
            if status == "active" and (not context.code or not context.code_system):
                findings.append(V4Finding(
                    "ICH4-COU-006", "warning",
                    "Active Context of Use is missing code or codeSystem metadata.",
                    context_of_use_id=context_id,
                ))

            if document_id:
                referenced_in_unit.add(document_id)
                usage.setdefault(document_id, []).append(
                    f"{message.message_id}:{context_id or 'unidentified'}"
                )
                if document_id not in known_documents and not _is_legacy_leaf_reference(document_id):
                    findings.append(V4Finding(
                        "ICH4-COU-007", "error",
                        "Context of Use references a Document identifier not present "
                        "in this or an earlier message in the supplied history.",
                        context_of_use_id=context_id,
                        document_id=document_id,
                    ))

            related = context.related_context_of_use_ids
            if len(set(related)) != len(related):
                findings.append(V4Finding(
                    "ICH4-COU-008", "error",
                    "Context of Use contains duplicate Related Context of Use references.",
                    context_of_use_id=context_id,
                ))
            if context_id and context_id in related:
                findings.append(V4Finding(
                    "ICH4-COU-009", "error",
                    "Context of Use cannot relate to itself.",
                    context_of_use_id=context_id,
                ))

        for document in unit.document_references:
            if document.document_id not in referenced_in_unit:
                findings.append(V4Finding(
                    "ICH4-DOC-003", "warning",
                    "Document is declared in this submission unit but is not referenced "
                    "by an active Context of Use in that unit.",
                    document_id=document.document_id,
                ))

    return V4RelationshipResult(
        findings=tuple(findings),
        document_usage={key: tuple(values) for key, values in usage.items()},
        known_document_ids=tuple(sorted(known_documents)),
    )


def analyze_v4_lifecycle(messages: Iterable[V4Message]) -> V4LifecycleResult:
    """Reconstruct Context of Use lifecycle across messages in chronological order.

    Lifecycle is attached to Context of Use, never to Document entities.
    A replacement may link one or more prior Contexts of Use, and multiple
    replacement Contexts in the same submission unit may reference one prior
    Context. All links in a submission unit are evaluated against the state
    at the beginning of that unit before obsolete states are applied.
    """
    history: dict[str, V4ContextOfUse] = {}
    statuses: dict[str, str] = {}
    events: list[V4LifecycleEvent] = []
    findings: list[V4Finding] = []
    reuse: dict[str, list[str]] = {}

    for message in messages:
        unit = message.submission_unit
        beginning_statuses = dict(statuses)
        pending_replacements: list[tuple[V4ContextOfUse, tuple[str, ...]]] = []
        targets_to_obsolete: set[str] = set()
        seen_ids: set[str] = set()

        for context in unit.context_of_use:
            context_id = context.context_of_use_id
            if not context_id:
                continue
            if context_id in seen_ids:
                findings.append(V4Finding(
                    "ICH4-LC-008", "error",
                    "Duplicate Context of Use identifier in one submission unit.",
                    context_of_use_id=context_id,
                ))
                continue
            seen_ids.add(context_id)
            status = _status(context)
            related_ids = tuple(context.related_context_of_use_ids)
            doc_id = context.document_reference_id
            if doc_id:
                reuse.setdefault(doc_id, []).append(f"{message.message_id}:{context_id}")

            if status == "suspended":
                if _is_legacy_leaf_reference(context_id) and context_id not in history:
                    findings.append(V4Finding(
                        "ICH4-LC-011", "warning",
                        "Suspension targets a v3.2.2 forward-compatibility Leaf Reference. "
                        "The originating v3.2.2 history has not been source-verified and "
                        "admitted, so eCTD4-080 prior-active state cannot be confirmed.",
                        context_of_use_id=context_id,
                    ))
                    events.append(V4LifecycleEvent(
                        message.message_id, unit.sequence_number, context_id,
                        "suspended_external_legacy_reference", (), None,
                    ))
                    continue
                prior = history.get(context_id)
                prior_status = beginning_statuses.get(context_id)
                if prior is None:
                    findings.append(V4Finding(
                        "ICH4-LC-001", "error",
                        "Suspension references a Context of Use identifier not found "
                        "in earlier messages.",
                        context_of_use_id=context_id,
                    ))
                elif prior_status != "active":
                    findings.append(V4Finding(
                        "ICH4-LC-002", "error",
                        "A suspended or obsolete Context of Use cannot be reactivated "
                        "or suspended again.",
                        context_of_use_id=context_id,
                    ))
                else:
                    if context.priority_number and prior.priority_number and (
                        context.priority_number != prior.priority_number
                    ):
                        findings.append(V4Finding(
                            "ICH4-LC-003", "warning",
                            "Suspension priorityNumber differs from the prior value; "
                            "the prior priority is retained.",
                            context_of_use_id=context_id,
                        ))
                    statuses[context_id] = "suspended"
                    events.append(V4LifecycleEvent(
                        message.message_id, unit.sequence_number, context_id,
                        "suspended", (), None,
                    ))
                continue

            if status != "active":
                continue

            if context_id in history:
                findings.append(V4Finding(
                    "ICH4-LC-004", "error",
                    "Context of Use identifier was reused; a suspended or replaced "
                    "identifier cannot be reactivated.",
                    context_of_use_id=context_id,
                ))
                continue

            if related_ids:
                invalid_link = False
                targets: list[V4ContextOfUse] = []
                if len(set(related_ids)) != len(related_ids):
                    findings.append(V4Finding(
                        "ICH4-LC-009", "error",
                        "Replacement contains duplicate Related Context of Use identifiers.",
                        context_of_use_id=context_id,
                    ))
                    invalid_link = True
                for related_id in related_ids:
                    target = history.get(related_id)
                    if target is None and _is_legacy_leaf_reference(related_id):
                        findings.append(V4Finding(
                            "ICH4-LC-010", "warning",
                            "Replacement references a v3.2.2 forward-compatibility Leaf "
                            "Reference. The external context group cannot be verified "
                            "without the originating v3.2.2 dossier history.",
                            context_of_use_id=context_id,
                        ))
                        continue
                    if target is None:
                        findings.append(V4Finding(
                            "ICH4-LC-005", "error",
                            f"Related Context of Use does not resolve in prior history: {related_id}",
                            context_of_use_id=context_id,
                        ))
                        invalid_link = True
                        continue
                    if beginning_statuses.get(related_id) != "active":
                        findings.append(V4Finding(
                            "ICH4-LC-006", "error",
                            f"Related Context of Use must have been previously submitted with active status; current status is {beginning_statuses.get(related_id)!r}: {related_id}",
                            context_of_use_id=context_id,
                        ))
                        invalid_link = True
                        continue
                    targets.append(target)

                if targets and any(
                    _context_signature(target) != _context_signature(context)
                    for target in targets
                ):
                    findings.append(V4Finding(
                        "ICH4-LC-007", "error",
                        "Context of Use replacement changes the CoU code/codeSystem "
                        "or keyword combination. Suspend the prior CoU and create a "
                        "new context instead.",
                        context_of_use_id=context_id,
                    ))
                    invalid_link = True

                if invalid_link:
                    continue
                if not targets and not all(_is_legacy_leaf_reference(value) for value in related_ids):
                    continue
                pending_replacements.append((context, related_ids))
                targets_to_obsolete.update(
                    value for value in related_ids if value in history
                )
            else:
                history[context_id] = context
                statuses[context_id] = "active"
                events.append(V4LifecycleEvent(
                    message.message_id, unit.sequence_number, context_id,
                    "created", (), doc_id,
                ))

        for context, related_ids in pending_replacements:
            context_id = context.context_of_use_id
            history[context_id] = context
            statuses[context_id] = "active"
            events.append(V4LifecycleEvent(
                message.message_id, unit.sequence_number, context_id,
                "replaced", related_ids, context.document_reference_id,
            ))
        for related_id in targets_to_obsolete:
            statuses[related_id] = "obsolete"

    return V4LifecycleResult(
        events=tuple(events),
        findings=tuple(findings),
        final_context_status=dict(statuses),
        document_reuse={key: tuple(values) for key, values in reuse.items()},
    )


def validate_v4_history_rules(messages: Iterable[V4Message]) -> tuple[V4Finding, ...]:
    """Execute Appendix 2 history-dependent checks over ordered submission units.

    Messages must be supplied in chronological order for each application.
    This adapter translates the independent Context of Use lifecycle engine
    findings into the ICH Appendix 2 identifiers.
    """
    ordered = tuple(messages)
    findings: list[V4Finding] = []
    applications: dict[str, list[V4Message]] = {}
    for message in ordered:
        if message.application_id:
            applications.setdefault(message.application_id, []).append(message)

    ordered_applications: dict[str, tuple[V4Message, ...]] = {}
    for application_id, history in applications.items():
        # The shared contract is the authority for ordering and completeness.
        # Lifecycle checks must never infer a prior state from a partial
        # application timeline. Import locally to avoid a module-level cycle.
        from .application_history import build_application_history
        from .sequence_identity import validate_v4_sequence_identity_history

        history_contract = build_application_history(history)
        ordered_history = tuple(sorted(
            history,
            key=lambda message: (
                message.submission_unit.sequence_number is None,
                message.submission_unit.sequence_number
                if message.submission_unit.sequence_number is not None else 0,
                message.message_id,
            ),
        ))
        ordered_applications[application_id] = ordered_history
        findings.extend(validate_v4_sequence_identity_history(ordered_history))

        if not history_contract.complete:
            has_related_contexts = any(
                context.related_context_of_use_ids
                for message in ordered_history
                for context in message.submission_unit.context_of_use
            )
            has_suspensions = any(
                _status(context) == "suspended"
                for message in ordered_history
                for context in message.submission_unit.context_of_use
            )
            if has_related_contexts:
                findings.extend((
                    V4Finding(
                        "eCTD4-025", "warning",
                        "Context-group comparison was not evaluated because the supplied "
                        "application history is incomplete or ambiguous.",
                    ),
                    V4Finding(
                        "eCTD4-026", "warning",
                        "Prior-active Context of Use resolution was not evaluated because "
                        "the supplied application history is incomplete or ambiguous.",
                    ),
                ))
            if has_suspensions:
                findings.append(V4Finding(
                    "eCTD4-080", "warning",
                    "Suspended Context of Use history was not evaluated because the "
                    "supplied application history is incomplete or ambiguous.",
                ))
            has_keyword_definitions = any(
                message.keyword_definitions for message in ordered_history
            )
            if has_keyword_definitions:
                findings.append(V4Finding(
                    "eCTD4-068", "warning",
                    "Keyword Definition displayName history was not evaluated because the "
                    "supplied application history is incomplete or ambiguous.",
                ))
            continue

        prior_keyword_display_names: dict[tuple[str | None, str | None, str | None, str | None], str | None] = {}
        for message in ordered_history:
            for definition in message.keyword_definitions:
                for value in definition.values:
                    key = (
                        definition.code_system, definition.code,
                        value.code_system, value.code,
                    )
                    if key in prior_keyword_display_names:
                        previous_display = prior_keyword_display_names[key]
                        if value.display_name != previous_display:
                            findings.append(V4Finding(
                                "eCTD4-068", "error",
                                "Keyword Definition displayName differs from the value previously submitted "
                                f"for keyword type {definition.code!r} and value {value.code!r}.",
                            ))
                    else:
                        prior_keyword_display_names[key] = value.display_name

    mapping = {
        "ICH4-LC-007": "eCTD4-025",
        "ICH4-LC-005": "eCTD4-026",
        "ICH4-LC-006": "eCTD4-026",
        "ICH4-LC-010": "eCTD4-026",
        "ICH4-LC-011": "eCTD4-080",
        "ICH4-LC-001": "eCTD4-080",
        "ICH4-LC-002": "eCTD4-080",
    }
    for history in ordered_applications.values():
        relationships = analyze_v4_relationships(history)
        for finding in relationships.findings:
            if finding.rule_id == "ICH4-COU-007":
                findings.append(V4Finding(
                    "eCTD4-076", finding.severity, finding.message,
                    context_of_use_id=finding.context_of_use_id,
                    document_id=finding.document_id,
                ))
        lifecycle = analyze_v4_lifecycle(history)
        for finding in lifecycle.findings:
            rule_id = mapping.get(finding.rule_id)
            if rule_id:
                findings.append(V4Finding(
                    rule_id, finding.severity, finding.message,
                    context_of_use_id=finding.context_of_use_id,
                    document_id=finding.document_id,
                ))
    return tuple(findings)
