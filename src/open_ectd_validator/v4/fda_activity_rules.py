"""Projection-driven evaluators for FDA eCTD v4 activity-history criteria 560/561.

These evaluators consume only the admitted, normalized activity projection.
They do not rediscover message files or infer activity identity from paths.
"""
from __future__ import annotations

from pathlib import Path
from uuid import UUID

from ..models import Finding
from ..rule_engine import RuleHandlerOutcome
from .submission_activity import V4SubmissionActivityProjection

_SUBMISSION_TYPE_OID = "2.16.840.1.113883.3.989.5.1.2.2.1.12.5"
_UNIT_TYPE_OID = "2.16.840.1.113883.3.989.5.1.2.2.1.13.2"
_ONE_TIME_TYPES = {
    "us_submission_unit_type_1": "Original",
    "us_submission_unit_type_3": "Application",
    "us_submission_unit_type_6": "Report",
    "us_submission_unit_type_7": "Correspondence",
}


def _activity_uuid(activity) -> str | None:
    values = set()
    for identifier in activity.identifiers:
        try:
            values.add(str(UUID(identifier.root)))
        except (ValueError, AttributeError, TypeError):
            continue
    return next(iter(values)) if len(values) == 1 else None


def _relative_source(source_xml: str | None, root: Path) -> str:
    if not source_xml:
        return "."
    path = Path(source_xml)
    try:
        return str(path.resolve().relative_to(root.resolve()))
    except (OSError, ValueError):
        return str(path)


def _require_evaluable(projection: V4SubmissionActivityProjection, criterion: str):
    if not projection.evaluable:
        details = "; ".join(f"{issue.code}: {issue.message}" for issue in projection.issues)
        return RuleHandlerOutcome(
            "not_evaluable",
            detail=f"US-eCTD4-{criterion} requires an unambiguous, complete admitted activity projection. {details}",
        )
    return None


def evaluate_fda_v4_criterion_561(
    root: str | Path,
    projection: V4SubmissionActivityProjection,
) -> list[Finding] | RuleHandlerOutcome:
    """Require one FDA Submission Type across all sequences of each activity."""
    blocked = _require_evaluable(projection, "561")
    if blocked:
        return blocked

    package_root = Path(root).expanduser().resolve()
    findings: list[Finding] = []
    unevaluable: list[str] = []

    for activity in projection.activities:
        activity_id = _activity_uuid(activity)
        if activity_id is None:
            unevaluable.append(
                f"application {activity.application_id!r}: activity does not resolve to exactly one UUID."
            )
            continue
        declarations = sorted(
            activity.declarations,
            key=lambda item: (
                item.sequence_number if item.sequence_number is not None else -1,
                item.message_id,
                item.submission_type_code or "",
            ),
        )
        first_by_sequence: dict[int, tuple[str, str, str]] = {}
        for declaration in declarations:
            relative = _relative_source(declaration.source_xml, package_root)
            if declaration.sequence_number is None:
                unevaluable.append(f"{relative}: missing sequence number.")
                continue
            code = (declaration.submission_type_code or "").strip()
            code_system = (declaration.submission_type_code_system or "").strip()
            if not code or code_system != _SUBMISSION_TYPE_OID:
                unevaluable.append(
                    f"{relative}: Submission Type code and FDA code-system OID are required."
                )
                continue
            prior = first_by_sequence.get(declaration.sequence_number)
            if prior is None:
                first_by_sequence[declaration.sequence_number] = (
                    code, code_system, declaration.message_id
                )
                continue
            # Multiple declarations in one sequence are grouped-submission
            # context. Criterion 507 governs same-sequence consistency.
            if (code, code_system) != prior[:2]:
                continue

        ordered = sorted(first_by_sequence.items())
        if not ordered:
            continue
        first_sequence, first_value = ordered[0]
        for sequence, value in ordered[1:]:
            if value[:2] == first_value[:2]:
                continue
            declaration = next(
                item for item in declarations
                if item.sequence_number == sequence
                and item.submission_type_code == value[0]
            )
            relative = _relative_source(declaration.source_xml, package_root)
            findings.append(Finding(
                rule_id="US-eCTD4-561",
                severity="ERROR",
                message=(
                    "FDA validation criterion US-eCTD4-561 (High Error): "
                    f"regulatory activity {activity_id!r} changed Submission Type "
                    f"from {first_value[0]!r} to {value[0]!r} in sequence {sequence}."
                ),
                path=relative,
                recommendation=(
                    "Use the same FDA Submission Type code and code system for every "
                    "sequence in this regulatory activity. If this is a different "
                    "regulatory activity, verify that it has its own Submission UUID."
                ),
                category="FDA eCTD v4.0 validation criterion",
                source=(
                    "FDA Specifications for eCTD v4.0 Validation Criteria v1.7 "
                    "(US-eCTD4-561); FDA Regional eCTD v4.0 Module 1 IG v1.9"
                ),
                technical_detail=(
                    f"application_id={activity.application_id}; activity_uuid={activity_id}; "
                    f"original_type={first_value[0]}; new_type={value[0]}; "
                    f"original_sequence={first_sequence}; new_sequence={sequence}"
                ),
            ))

    if unevaluable:
        return RuleHandlerOutcome(
            "not_evaluable",
            findings=tuple(findings),
            detail="US-eCTD4-561 was not fully evaluable for: " + " | ".join(unevaluable),
        )
    return findings


def evaluate_fda_v4_criterion_560(
    root: str | Path,
    projection: V4SubmissionActivityProjection,
) -> list[Finding] | RuleHandlerOutcome:
    """Warn when a one-time Submission Unit Type recurs in one activity."""
    blocked = _require_evaluable(projection, "560")
    if blocked:
        return blocked

    package_root = Path(root).expanduser().resolve()
    findings: list[Finding] = []
    unevaluable: list[str] = []

    for activity in projection.activities:
        activity_id = _activity_uuid(activity)
        if activity_id is None:
            unevaluable.append(
                f"application {activity.application_id!r}: activity does not resolve to exactly one UUID."
            )
            continue

        declarations = sorted(
            activity.declarations,
            key=lambda item: (
                item.sequence_number if item.sequence_number is not None else -1,
                item.message_id,
            ),
        )
        # A grouped message contains multiple Submission declarations. The
        # current normalized model retains each declaration but does not yet
        # retain its enclosing componentOf1 identity, so do not guess whether
        # a one-time unit type represents one or several regulatory activities.
        message_counts: dict[str, int] = {}
        for item in declarations:
            message_counts[item.message_id] = message_counts.get(item.message_id, 0) + 1

        first_seen: dict[str, tuple[int, str]] = {}
        reported_sequences: set[tuple[str, int]] = set()
        for declaration in declarations:
            relative = _relative_source(declaration.source_xml, package_root)
            if declaration.sequence_number is None:
                unevaluable.append(f"{relative}: missing sequence number.")
                continue
            if declaration.submission_unit_type_code_system != _UNIT_TYPE_OID:
                continue
            unit_code = (declaration.submission_unit_type_code or "").strip()
            if unit_code not in _ONE_TIME_TYPES:
                continue
            if (
                not declaration.submission_type_code
                or declaration.submission_type_code_system != _SUBMISSION_TYPE_OID
            ):
                unevaluable.append(
                    f"{relative}: one-time Submission Unit Type has no valid FDA Submission Type declaration."
                )
                continue
            if message_counts[declaration.message_id] > 1:
                unevaluable.append(
                    f"{relative}: grouped Submission declarations cannot yet be evaluated for criterion 560 "
                    "because their enclosing componentOf1 identity is not retained."
                )
                continue
            prior = first_seen.get(unit_code)
            if prior is None:
                first_seen[unit_code] = (declaration.sequence_number, relative)
                continue
            first_sequence, first_path = prior
            report_key = (unit_code, declaration.sequence_number)
            if declaration.sequence_number <= first_sequence or report_key in reported_sequences:
                continue
            reported_sequences.add(report_key)
            label = _ONE_TIME_TYPES[unit_code]
            findings.append(Finding(
                rule_id="US-eCTD4-560",
                severity="WARNING",
                message=(
                    "FDA validation criterion US-eCTD4-560 (Warning): "
                    f"Submission Unit Type {label!r} was already provided for "
                    f"this regulatory activity in sequence {first_sequence}."
                ),
                path=relative,
                recommendation=(
                    "Confirm that this Application, Original, Report or Correspondence "
                    "Submission Unit Type is not being submitted again for the same "
                    "regulatory activity. Verify the Submission UUID and application identity."
                ),
                category="FDA eCTD v4.0 validation criterion",
                source=(
                    "FDA Specifications for eCTD v4.0 Validation Criteria v1.7 "
                    "(US-eCTD4-560), effective 2027-01-16"
                ),
                technical_detail=(
                    f"application_id={activity.application_id}; activity_uuid={activity_id}; "
                    f"submission_unit_type={unit_code}; original_sequence={first_sequence}; "
                    f"new_sequence={declaration.sequence_number}; original_path={first_path}"
                ),
            ))

    if unevaluable:
        return RuleHandlerOutcome(
            "not_evaluable",
            findings=tuple(findings),
            detail="US-eCTD4-560 was not fully evaluable for: " + " | ".join(unevaluable),
        )
    return findings
