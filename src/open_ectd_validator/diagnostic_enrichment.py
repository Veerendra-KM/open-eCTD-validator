"""Exact-code enrichment from the offline diagnostic knowledge base."""
from __future__ import annotations

from typing import Any

from .validation_error_database import ValidationErrorDatabase, load_validation_error_database


def enrich_finding_record_with_knowledge(
    record: dict[str, Any],
    *,
    database: ValidationErrorDatabase | None = None,
) -> dict[str, Any]:
    """Add exact-match guidance without changing the original record fields.

    An explicit diagnostic_code takes precedence. Otherwise, rule_id is used
    for ordinary findings and code is used for structured archive issues.
    No fuzzy or prefix matching is performed.
    """
    result = dict(record)
    knowledge_base = database or load_validation_error_database()
    code = result.get("diagnostic_code") or result.get("rule_id") or result.get("code")
    diagnostic = knowledge_base.get_diagnostic(code) if isinstance(code, str) and code else None
    if diagnostic is None:
        result["diagnostic_knowledge"] = {
            "status": "unmapped",
            "requested_code": code if isinstance(code, str) else None,
            "reason": "No exact diagnostic-code match exists in the bundled knowledge base.",
        }
        return result

    result["diagnostic_knowledge"] = {
        "status": "matched",
        "code": diagnostic.code,
        "title": diagnostic.title,
        "description": diagnostic.description,
        "category": diagnostic.category,
        "knowledge_severity": diagnostic.severity,
        "diagnostic_status": diagnostic.status,
        "detection_stage": diagnostic.detection_stage,
        "remediation": list(diagnostic.remediation),
        "source_references": list(diagnostic.source_references),
        "implementation_refs": list(diagnostic.implementation_refs),
        "authorities": list(diagnostic.authorities),
        "ectd_versions": list(diagnostic.ectd_versions),
        "severity_boundary": (
            "Knowledge-base severity is descriptive diagnostic metadata. It does not replace "
            "the finding severity or regulatory criterion severity."
        ),
    }
    return result
