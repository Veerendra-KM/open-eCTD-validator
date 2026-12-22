"""Application-wide audit of eCTD v4.0 Keyword Definition identity and values.

This is history intelligence, not an Appendix 2 criterion implementation. It
reports conflicting sender-defined mappings without choosing a winner.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Iterable

from .application_history import build_application_history
from .models import V4Message


@dataclass(frozen=True, slots=True)
class V4KeywordDefinitionHistoryEvent:
    kind: str
    sequence_number: int
    keyword_type: tuple[str | None, str | None] | None
    value: tuple[str | None, str | None]
    previous_keyword_types: tuple[tuple[str | None, str | None], ...] = ()
    previous_display_name: str | None = None
    current_display_name: str | None = None


@dataclass(frozen=True, slots=True)
class V4KeywordDefinitionHistoryReport:
    application_id: str
    sequence_numbers: tuple[int, ...]
    history_complete: bool
    events: tuple[V4KeywordDefinitionHistoryEvent, ...]

    @property
    def conflict_count(self) -> int:
        return sum(event.kind == "conflicting_sender_definition" for event in self.events)

    @property
    def display_name_change_count(self) -> int:
        return sum(event.kind == "display_name_changed" for event in self.events)


def audit_keyword_definition_history(
    messages: Iterable[V4Message],
) -> V4KeywordDefinitionHistoryReport:
    """Audit keyword type/value identity across one application's messages.

    A sender-defined value is identified by the exact (code, codeSystem) pair.
    If that pair is assigned to multiple Keyword Definition types anywhere in
    the supplied history, the report emits a conflict and never picks a type
    based on XML or message order. Display-name changes are reported separately.
    """
    supplied = tuple(messages)
    if not supplied:
        raise ValueError("At least one application message is required.")
    application_ids = {message.application_id for message in supplied}
    if len(application_ids) != 1 or not next(iter(application_ids)):
        raise ValueError("All messages must belong to one identified application.")

    sequences = [message.submission_unit.sequence_number for message in supplied]
    if any(isinstance(value, bool) or not isinstance(value, int) or value < 1 for value in sequences):
        raise ValueError("Every message must have a positive integer sequence number.")
    if len(set(sequences)) != len(sequences):
        raise ValueError("Duplicate sequence numbers are not allowed.")

    ordered = tuple(sorted(supplied, key=lambda item: item.submission_unit.sequence_number))
    contract = build_application_history(ordered)
    # Pair-to-type mapping is accumulated over the whole supplied history.
    pair_types: dict[tuple[str | None, str | None], dict[tuple[str | None, str | None], int]] = {}
    for message in ordered:
        sequence = message.submission_unit.sequence_number
        for definition in message.keyword_definitions:
            keyword_type = (definition.code, definition.code_system)
            if not all(keyword_type):
                continue
            for value in definition.values:
                pair = (value.code, value.code_system)
                if not all(pair):
                    continue
                pair_types.setdefault(pair, {}).setdefault(keyword_type, sequence)

    events: list[V4KeywordDefinitionHistoryEvent] = []
    for pair, type_first_seen in sorted(pair_types.items(), key=lambda item: (str(item[0]),)):
        if len(type_first_seen) > 1:
            # One event per conflict pair, independent of XML order.
            events.append(V4KeywordDefinitionHistoryEvent(
                kind="conflicting_sender_definition",
                sequence_number=max(type_first_seen.values()),
                keyword_type=None,
                value=pair,
                previous_keyword_types=tuple(sorted(type_first_seen, key=lambda item: (str(item[0]), str(item[1])))),
            ))

    seen_display: dict[
        tuple[tuple[str | None, str | None], tuple[str | None, str | None]],
        tuple[str | None, int],
    ] = {}
    for message in ordered:
        sequence = message.submission_unit.sequence_number
        for definition in message.keyword_definitions:
            keyword_type = (definition.code, definition.code_system)
            if not all(keyword_type):
                continue
            for value in definition.values:
                pair = (value.code, value.code_system)
                if not all(pair):
                    continue
                identity = (keyword_type, pair)
                prior = seen_display.get(identity)
                if prior is not None and prior[0] != value.display_name:
                    events.append(V4KeywordDefinitionHistoryEvent(
                        kind="display_name_changed",
                        sequence_number=sequence,
                        keyword_type=keyword_type,
                        value=pair,
                        previous_display_name=prior[0],
                        current_display_name=value.display_name,
                    ))
                elif prior is None:
                    seen_display[identity] = (value.display_name, sequence)

    return V4KeywordDefinitionHistoryReport(
        application_id=next(iter(application_ids)),
        sequence_numbers=tuple(sequences for sequences in sorted(sequences)),
        history_complete=contract.complete,
        events=tuple(events),
    )
