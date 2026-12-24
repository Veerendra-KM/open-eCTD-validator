"""Deterministic coverage analytics for the offline diagnostic knowledge base.

These metrics describe catalogue coverage and observed issue-record enrichment.
They are not regulatory compliance scores or validation pass rates.
"""
from __future__ import annotations

import json
from collections import Counter
from pathlib import Path
from typing import Any, Iterable

from .validation_error_database import (
    ValidationErrorDatabase,
    load_validation_error_database,
)


def _count_rows(counter: Counter, key_name: str) -> list[dict[str, Any]]:
    return [
        {key_name: key, "count": count}
        for key, count in sorted(counter.items(), key=lambda item: str(item[0]))
    ]


def build_diagnostic_coverage_report(
    issue_records: Iterable[dict[str, Any]] = (),
    *,
    database: ValidationErrorDatabase | None = None,
) -> dict[str, Any]:
    """Summarize catalogue scope and exact-code enrichment of supplied records.

    An unmapped issue record is counted as missing a curated diagnostic entry,
    not as a failed regulatory criterion. Regulatory-rule implementation states
    are reported independently from diagnostic-code coverage.
    """
    kb = database or load_validation_error_database()
    diagnostics = kb.diagnostics
    rules = kb.regulatory_rules
    records = list(issue_records)

    diag_by_authority: Counter = Counter()
    diag_by_version: Counter = Counter()
    diag_by_status: Counter = Counter()
    diag_by_severity: Counter = Counter()
    diag_by_category: Counter = Counter()
    for item in diagnostics:
        diag_by_status[item.status] += 1
        diag_by_severity[item.severity] += 1
        diag_by_category[item.category] += 1
        for authority in item.authorities:
            diag_by_authority[authority] += 1
        for version in item.ectd_versions:
            diag_by_version[version] += 1

    rule_by_authority: Counter = Counter()
    rule_by_version: Counter = Counter()
    rule_by_status: Counter = Counter()
    for item in rules:
        rule_by_authority[item.authority] += 1
        rule_by_version[item.ectd_version] += 1
        rule_by_status[item.implementation_status] += 1

    observed_status: Counter = Counter()
    observed_code: Counter = Counter()
    observed_authority: Counter = Counter()
    observed_version: Counter = Counter()
    unmapped_codes: Counter = Counter()
    for record in records:
        knowledge = record.get("diagnostic_knowledge")
        knowledge = knowledge if isinstance(knowledge, dict) else {}
        status = knowledge.get("status", "not_enriched")
        observed_status[str(status)] += 1
        code = (
            knowledge.get("code")
            or knowledge.get("requested_code")
            or record.get("diagnostic_code")
            or record.get("rule_id")
            or record.get("code")
        )
        if code:
            observed_code[str(code)] += 1
            if status == "unmapped":
                unmapped_codes[str(code)] += 1
        authority = record.get("authority")
        version = record.get("ectd_version")
        context = record.get("regulatory_context")
        if isinstance(context, dict):
            authority = authority or context.get("authority")
            version = version or context.get("ectd_version")
        if authority:
            observed_authority[str(authority)] += 1
        if version:
            observed_version[str(version)] += 1

    return {
        "schema_version": "open-ectd-diagnostic-coverage/1.0",
        "database_version": kb.database_version,
        "scope_notice": (
            "Catalogue and observed record coverage only. These counts are not "
            "regulatory compliance scores, criterion pass rates, or evidence that "
            "unmapped criteria failed validation."
        ),
        "catalogue": {
            "diagnostic_count": len(diagnostics),
            "diagnostics_by_authority": _count_rows(diag_by_authority, "authority"),
            "diagnostics_by_ectd_version": _count_rows(diag_by_version, "ectd_version"),
            "diagnostics_by_status": _count_rows(diag_by_status, "status"),
            "diagnostics_by_severity": _count_rows(diag_by_severity, "severity"),
            "diagnostics_by_category": _count_rows(diag_by_category, "category"),
            "regulatory_rule_count": len(rules),
            "regulatory_rules_by_authority": _count_rows(rule_by_authority, "authority"),
            "regulatory_rules_by_ectd_version": _count_rows(rule_by_version, "ectd_version"),
            "regulatory_rules_by_implementation_status": _count_rows(
                rule_by_status, "implementation_status"
            ),
        },
        "observed_issue_records": {
            "record_count": len(records),
            "enrichment_by_status": _count_rows(observed_status, "status"),
            "records_by_code": _count_rows(observed_code, "code"),
            "records_by_authority": _count_rows(observed_authority, "authority"),
            "records_by_ectd_version": _count_rows(observed_version, "ectd_version"),
            "unmapped_record_count": sum(unmapped_codes.values()),
            "unmapped_codes": _count_rows(unmapped_codes, "code"),
        },
    }


def write_diagnostic_coverage_report(
    destination: str | Path,
    issue_records: Iterable[dict[str, Any]] = (),
    *,
    database: ValidationErrorDatabase | None = None,
) -> Path:
    """Write a deterministic, UTF-8 JSON coverage report and return its path."""
    path = Path(destination)
    report = build_diagnostic_coverage_report(issue_records, database=database)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        json.dumps(report, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )
    return path
