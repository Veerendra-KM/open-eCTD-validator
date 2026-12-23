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
_FDA_LEGACY_CENTER_OIDS = {"2.16.840.1.113883.3.989.5.1.2.2.1.15.1", "2.16.840.1.113883.3.989.5.1.2.2.1.16.1"}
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


def evaluate_fda_v4_criterion_563(
    root: str | Path,
    projection: V4SubmissionActivityProjection,
) -> list[Finding] | RuleHandlerOutcome:
    """Require every Submission declaration to reference its activity UUID.

    The aggregate activity identity is not sufficient evidence: each
    declaration in every admitted sequence must carry exactly one UUID and
    that UUID must equal the activity's unique UUID. FDA legacy OID/sequence
    aliases are not treated as substitutes for the v4 UUID.
    """
    blocked = _require_evaluable(projection, "563")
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
        for declaration in activity.declarations:
            relative = _relative_source(declaration.source_xml, package_root)
            uuid_values: set[str] = set()
            for identifier in declaration.submission_identifiers:
                try:
                    uuid_values.add(str(UUID(identifier.root)))
                except (ValueError, AttributeError, TypeError):
                    continue
            if len(uuid_values) > 1:
                unevaluable.append(
                    f"{relative}: Submission declaration contains more than one UUID."
                )
                continue
            if not uuid_values:
                findings.append(Finding(
                    rule_id="US-eCTD4-563",
                    severity="ERROR",
                    message=(
                        "FDA validation criterion US-eCTD4-563 (High Error): "
                        f"Submission declaration in sequence {declaration.sequence_number} "
                        "does not reference the regulatory activity's unique Submission UUID."
                    ),
                    path=relative,
                    recommendation=(
                        "Reference the same unique Submission UUID in every Submission "
                        "declaration for this regulatory activity. A legacy v3.2.2 "
                        "OID/sequence alias is not a substitute for the v4.0 UUID."
                    ),
                    category="FDA eCTD v4.0 validation criterion",
                    source=(
                        "FDA Specifications for eCTD v4.0 Validation Criteria v1.7 "
                        "(US-eCTD4-563); FDA Regional eCTD v4.0 Module 1 IG v1.9"
                    ),
                    technical_detail=(
                        f"application_id={activity.application_id}; activity_uuid={activity_id}; "
                        f"sequence={declaration.sequence_number}; declaration_index={declaration.declaration_index}; "
                        "declaration_uuid=missing"
                    ),
                ))
                continue
            declaration_uuid = next(iter(uuid_values))
            if declaration_uuid != activity_id:
                findings.append(Finding(
                    rule_id="US-eCTD4-563",
                    severity="ERROR",
                    message=(
                        "FDA validation criterion US-eCTD4-563 (High Error): "
                        f"Submission declaration in sequence {declaration.sequence_number} "
                        f"references UUID {declaration_uuid!r}, not the activity UUID {activity_id!r}."
                    ),
                    path=relative,
                    recommendation=(
                        "Use the same unique Submission UUID in every sequence and "
                        "Submission declaration belonging to this regulatory activity."
                    ),
                    category="FDA eCTD v4.0 validation criterion",
                    source=(
                        "FDA Specifications for eCTD v4.0 Validation Criteria v1.7 "
                        "(US-eCTD4-563); FDA Regional eCTD v4.0 Module 1 IG v1.9"
                    ),
                    technical_detail=(
                        f"application_id={activity.application_id}; activity_uuid={activity_id}; "
                        f"sequence={declaration.sequence_number}; declaration_index={declaration.declaration_index}; "
                        f"declaration_uuid={declaration_uuid}"
                    ),
                ))

    if unevaluable:
        return RuleHandlerOutcome(
            "not_evaluable",
            findings=tuple(findings),
            detail="US-eCTD4-563 was not fully evaluable for: " + " | ".join(unevaluable),
        )
    return findings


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


def evaluate_fda_forward_compatibility_legacy_alias(root, projection):
    """Warn if a legacy v3.2.2 alias is repeated after the first v4 message.

    FDA Regional IG v1.9 sections 8.2.8.2 and 8.2.8.6 specify the FDA
    Center OID/sequence item only in the first v4.0 message continuing an
    open v3.2.2 activity. This supporting precheck is not full criterion 563.
    """
    blocked = _require_evaluable(projection, "563 forward-compatibility")
    if blocked:
        return blocked
    package_root = Path(root).expanduser().resolve()
    findings = []
    unevaluable = []
    for activity in projection.activities:
        activity_id = _activity_uuid(activity)
        if activity_id is None:
            unevaluable.append(f"application {activity.application_id!r}: activity has no unique UUID.")
            continue
        declarations = sorted(activity.declarations, key=lambda item: (item.sequence_number if item.sequence_number is not None else -1, item.declaration_index, item.message_id))
        aliases_by_declaration = []
        for declaration in declarations:
            aliases = tuple(item for item in declaration.submission_identifiers if item.root in _FDA_LEGACY_CENTER_OIDS and item.extension is not None)
            if aliases:
                aliases_by_declaration.append((declaration, aliases))
        if not aliases_by_declaration:
            continue
        first = declarations[0] if declarations else None
        if first is None:
            unevaluable.append(f"activity {activity_id!r}: no declaration available.")
            continue
        first_aliases = tuple(item for item in first.submission_identifiers if item.root in _FDA_LEGACY_CENTER_OIDS and item.extension is not None)
        first_uuids = set()
        for identifier in first.submission_identifiers:
            try:
                first_uuids.add(str(UUID(identifier.root)))
            except (ValueError, AttributeError, TypeError):
                pass
        if len(first_aliases) != 1 or len(first_uuids) != 1:
            unevaluable.append(_relative_source(first.source_xml, package_root) + ": first v4 declaration for a legacy-linked activity must carry one UUID and one FDA Center OID/sequence alias.")
            continue
        for declaration, aliases in aliases_by_declaration:
            if declaration is first:
                continue
            relative = _relative_source(declaration.source_xml, package_root)
            findings.append(Finding(
                rule_id="FDA-FC-ALIAS-001", severity="WARNING",
                message=f"FDA forward-compatibility guidance: legacy v3.2.2 alias repeated after the first v4.0 message for activity {activity_id!r}.",
                path=relative,
                recommendation="Include the UUID and FDA Center OID/sequence alias in the first v4.0 message continuing an open v3.2.2 activity. Subsequent v4.0 messages should reference the established UUID without repeating the legacy alias.",
                category="FDA eCTD v4.0 forward-compatibility precheck",
                source="FDA Regional eCTD v4.0 Module 1 Implementation Guide v1.9, sections 8.2.8.2 and 8.2.8.6",
                technical_detail=f"application_id={activity.application_id}; activity_uuid={activity_id}; sequence={declaration.sequence_number}; aliases={[(item.root, item.extension) for item in aliases]}",
            ))
    if unevaluable:
        return RuleHandlerOutcome("not_evaluable", findings=tuple(findings), detail="FDA forward-compatibility alias review was not fully evaluable: " + " | ".join(unevaluable))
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
