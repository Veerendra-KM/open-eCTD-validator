"""Appendix 2 sequence-identity checks backed by the v4 application-history contract.

This adapter deliberately reports only eCTD4-014 and eCTD4-015. Other
history-quality issues (for example gaps or missing sequence numbers) remain
visible in V4ApplicationHistory and are not mislabelled as these rules.
"""
from __future__ import annotations

from typing import Iterable

from .application_history import build_application_history
from .lifecycle import V4Finding
from .models import V4Message


def validate_v4_sequence_identity_history(
    messages: Iterable[V4Message],
) -> tuple[V4Finding, ...]:
    """Evaluate initial-sequence and application-level sequence uniqueness.

    Messages are grouped by application and passed through the versioned
    history builder. The builder sorts numerically, so input/XML enumeration
    order cannot change the initial-sequence result.
    """
    grouped: dict[str, list[V4Message]] = {}
    for message in messages:
        if message.application_id:
            grouped.setdefault(message.application_id, []).append(message)

    findings: list[V4Finding] = []
    for application_id, application_messages in grouped.items():
        history = build_application_history(application_messages)
        for issue in history.issues:
            if issue.code == "INITIAL_SEQUENCE_NOT_ONE":
                findings.append(V4Finding(
                    "eCTD4-014",
                    "error",
                    f"Application {application_id}: {issue.message}",
                ))
            elif issue.code == "DUPLICATE_SEQUENCE_NUMBER":
                findings.append(V4Finding(
                    "eCTD4-015",
                    "error",
                    f"Application {application_id}: {issue.message}",
                ))
    return tuple(findings)
