"""Versioned, provenance-aware validation diagnostic knowledge base.

The bundled database documents diagnostics emitted by the application and
separately indexes regulatory criteria whose implementation state must not be
confused with diagnostic availability. It does not execute regulatory rules.
"""
from __future__ import annotations

from dataclasses import dataclass
import json
from pathlib import Path
from importlib.resources import files
from typing import Any


_ALLOWED_SEVERITIES = {"critical", "high", "medium", "low", "info"}
_ALLOWED_DIAGNOSTIC_STATUSES = {"active", "draft", "deprecated"}
_ALLOWED_RULE_STATUSES = {
    "implemented", "partial", "not_implemented_not_evaluable",
    "blocked_on_source_evidence", "verification_required",
}


@dataclass(frozen=True, slots=True)
class ValidationDiagnostic:
    code: str
    title: str
    description: str
    category: str
    severity: str
    status: str
    authorities: tuple[str, ...]
    ectd_versions: tuple[str, ...]
    detection_stage: str
    remediation: tuple[str, ...]
    source_references: tuple[str, ...]
    implementation_refs: tuple[str, ...]


@dataclass(frozen=True, slots=True)
class RegulatoryRuleReference:
    rule_id: str
    authority: str
    ectd_version: str
    title: str
    severity: str
    effective_date: str | None
    implementation_status: str
    source_references: tuple[str, ...]
    interpretation_boundary: str


@dataclass(frozen=True, slots=True)
class ValidationErrorDatabase:
    schema_version: str
    database_version: str
    diagnostics: tuple[ValidationDiagnostic, ...]
    regulatory_rules: tuple[RegulatoryRuleReference, ...]

    def get_diagnostic(self, code: str) -> ValidationDiagnostic | None:
        """Return an exact diagnostic-code match; no fuzzy matching is used."""
        return next((item for item in self.diagnostics if item.code == code), None)

    def search_diagnostics(
        self,
        *,
        authority: str | None = None,
        ectd_version: str | None = None,
        severity: str | None = None,
        category: str | None = None,
        text: str | None = None,
        status: str | None = None,
    ) -> tuple[ValidationDiagnostic, ...]:
        """Filter diagnostics using exact scope values and case-insensitive text."""
        needle = text.casefold() if text else None
        results = []
        for item in self.diagnostics:
            if authority and authority not in item.authorities:
                continue
            if ectd_version and ectd_version not in item.ectd_versions:
                continue
            if severity and item.severity != severity.casefold():
                continue
            if category and item.category != category:
                continue
            if status and item.status != status:
                continue
            searchable = " ".join((item.code, item.title, item.description,
                                   item.category, *item.remediation)).casefold()
            if needle and needle not in searchable:
                continue
            results.append(item)
        return tuple(results)

    def get_regulatory_rule(self, rule_id: str) -> RegulatoryRuleReference | None:
        """Return an exact regulatory rule reference, including its implementation boundary."""
        return next((item for item in self.regulatory_rules if item.rule_id == rule_id), None)


def _require_string(record: dict[str, Any], field: str, location: str) -> str:
    value = record.get(field)
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{location}.{field} must be a non-empty string")
    return value


def _string_tuple(record: dict[str, Any], field: str, location: str) -> tuple[str, ...]:
    value = record.get(field)
    if not isinstance(value, list) or any(not isinstance(item, str) or not item.strip() for item in value):
        raise ValueError(f"{location}.{field} must be a list of non-empty strings")
    return tuple(value)


def _validate_payload(payload: Any) -> ValidationErrorDatabase:
    if not isinstance(payload, dict):
        raise ValueError("Validation error database root must be an object")
    schema_version = _require_string(payload, "schema_version", "database")
    database_version = _require_string(payload, "database_version", "database")
    raw_diagnostics = payload.get("diagnostics")
    raw_rules = payload.get("regulatory_rules")
    if not isinstance(raw_diagnostics, list) or not isinstance(raw_rules, list):
        raise ValueError("database.diagnostics and database.regulatory_rules must be lists")

    diagnostics = []
    seen_codes: set[str] = set()
    for index, record in enumerate(raw_diagnostics):
        location = f"diagnostics[{index}]"
        if not isinstance(record, dict):
            raise ValueError(f"{location} must be an object")
        code = _require_string(record, "code", location)
        if code in seen_codes:
            raise ValueError(f"Duplicate diagnostic code: {code}")
        seen_codes.add(code)
        severity = _require_string(record, "severity", location).casefold()
        status = _require_string(record, "status", location)
        if severity not in _ALLOWED_SEVERITIES:
            raise ValueError(f"{location}.severity is not supported: {severity}")
        if status not in _ALLOWED_DIAGNOSTIC_STATUSES:
            raise ValueError(f"{location}.status is not supported: {status}")
        diagnostics.append(ValidationDiagnostic(
            code=code,
            title=_require_string(record, "title", location),
            description=_require_string(record, "description", location),
            category=_require_string(record, "category", location),
            severity=severity,
            status=status,
            authorities=_string_tuple(record, "authorities", location),
            ectd_versions=_string_tuple(record, "ectd_versions", location),
            detection_stage=_require_string(record, "detection_stage", location),
            remediation=_string_tuple(record, "remediation", location),
            source_references=_string_tuple(record, "source_references", location),
            implementation_refs=_string_tuple(record, "implementation_refs", location),
        ))

    rules = []
    seen_rule_ids: set[str] = set()
    for index, record in enumerate(raw_rules):
        location = f"regulatory_rules[{index}]"
        if not isinstance(record, dict):
            raise ValueError(f"{location} must be an object")
        rule_id = _require_string(record, "rule_id", location)
        if rule_id in seen_rule_ids:
            raise ValueError(f"Duplicate regulatory rule ID: {rule_id}")
        seen_rule_ids.add(rule_id)
        severity = _require_string(record, "severity", location).casefold()
        implementation_status = _require_string(record, "implementation_status", location)
        if severity not in _ALLOWED_SEVERITIES:
            raise ValueError(f"{location}.severity is not supported: {severity}")
        if implementation_status not in _ALLOWED_RULE_STATUSES:
            raise ValueError(f"{location}.implementation_status is not supported")
        effective_date = record.get("effective_date")
        if effective_date is not None and not isinstance(effective_date, str):
            raise ValueError(f"{location}.effective_date must be a string or null")
        rules.append(RegulatoryRuleReference(
            rule_id=rule_id,
            authority=_require_string(record, "authority", location),
            ectd_version=_require_string(record, "ectd_version", location),
            title=_require_string(record, "title", location),
            severity=severity,
            effective_date=effective_date,
            implementation_status=implementation_status,
            source_references=_string_tuple(record, "source_references", location),
            interpretation_boundary=_require_string(record, "interpretation_boundary", location),
        ))

    return ValidationErrorDatabase(
        schema_version=schema_version,
        database_version=database_version,
        diagnostics=tuple(diagnostics),
        regulatory_rules=tuple(rules),
    )


def load_validation_error_database(
    path: str | Path | None = None,
) -> ValidationErrorDatabase:
    """Load and validate the bundled database or an operator-supplied JSON file."""
    if path is None:
        raw = files("open_ectd_validator").joinpath(
            "data", "validation_error_database.json"
        ).read_text(encoding="utf-8")
    else:
        raw = Path(path).read_text(encoding="utf-8")
    try:
        payload = json.loads(raw)
    except json.JSONDecodeError as exc:
        raise ValueError(f"Invalid validation error database JSON: {exc}") from exc
    return _validate_payload(payload)
