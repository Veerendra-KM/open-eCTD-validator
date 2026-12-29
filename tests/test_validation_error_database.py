from __future__ import annotations

import json

import pytest

from open_ectd_validator.validation_error_database import (
    load_validation_error_database,
)


def test_bundled_database_loads_with_unique_diagnostics_and_rule_references():
    database = load_validation_error_database()
    assert database.schema_version == "open-ectd-validation-error-database/1.0"
    assert database.database_version == "2026.12.29.1"
    assert len(database.diagnostics) == 54
    assert database.get_diagnostic("PDF_LINK_MULTIPLE_ACTIONS") is not None
    assert database.get_diagnostic("PDF_EXTERNAL_HYPERLINK") is not None
    assert database.get_diagnostic("PDF_INACTIVE_HYPERLINK") is not None
    assert database.get_diagnostic("PDF_NON_RELATIVE_HYPERLINK") is not None
    assert database.get_diagnostic("PDF_LINK_ZOOM_NOT_INHERITED") is not None
    assert database.get_diagnostic("FDA_STUDY_ID_MISMATCH_TS") is not None
    assert database.get_diagnostic("FDA_DUPLICATE_STUDY_ID_HEADING") is not None
    assert database.get_diagnostic("FDA_GROUPED_PRIMARY_APPLICATION_FILE_MISSING") is not None
    assert database.get_diagnostic("FDA_DUPLICATE_ACTIVE_STUDY_DATASET") is not None
    assert database.get_diagnostic("FDA_STUDY_START_DATE_TS_MISSING") is not None
    assert database.get_diagnostic("FDA_STUDY_DATA_DOCUMENT_TYPE_INVALID") is not None
    assert database.get_diagnostic("FDA_REQUIRED_STUDY_DATA_FILE_MISSING") is not None
    assert database.get_diagnostic("PDF_LINK_DESTINATION_UNRESOLVED") is not None
    assert database.get_diagnostic("PDF_LINK_TARGET_MISSING") is not None
    assert database.get_diagnostic("PDF_LINK_TARGET_UNREADABLE") is not None
    assert len({item.code for item in database.diagnostics}) == len(database.diagnostics)
    assert len({item.rule_id for item in database.regulatory_rules}) == len(database.regulatory_rules)


def test_exact_diagnostic_lookup_and_scope_filtering():
    database = load_validation_error_database()
    item = database.get_diagnostic("UNSAFE_ARCHIVE_PATH")
    assert item is not None
    assert item.severity == "critical"
    assert database.get_diagnostic("unsafe_archive_path") is None
    results = database.search_diagnostics(
        authority="FDA", ectd_version="4.0", category="xml_structure"
    )
    assert [item.code for item in results] == ["MESSAGE_PARSE_FAILED"]


def test_regulatory_rule_reference_preserves_not_evaluable_boundary():
    database = load_validation_error_database()
    rule = database.get_regulatory_rule("US-eCTD4-562")
    assert rule is not None
    assert rule.implementation_status == "not_implemented_not_evaluable"
    assert "cannot be inferred" in rule.interpretation_boundary


def test_duplicate_diagnostic_codes_are_rejected(tmp_path):
    source = load_validation_error_database()
    payload = {
        "schema_version": source.schema_version,
        "database_version": source.database_version,
        "diagnostics": [
            {
                "code": item.code, "title": item.title, "description": item.description,
                "category": item.category, "severity": item.severity, "status": item.status,
                "authorities": list(item.authorities), "ectd_versions": list(item.ectd_versions),
                "detection_stage": item.detection_stage, "remediation": list(item.remediation),
                "source_references": list(item.source_references),
                "implementation_refs": list(item.implementation_refs),
            }
            for item in source.diagnostics
        ],
        "regulatory_rules": [],
    }
    payload["diagnostics"].append(dict(payload["diagnostics"][0]))
    path = tmp_path / "duplicates.json"
    path.write_text(json.dumps(payload), encoding="utf-8")
    with pytest.raises(ValueError, match="Duplicate diagnostic code"):
        load_validation_error_database(path)


def test_invalid_severity_is_rejected(tmp_path):
    payload = {
        "schema_version": "test/1.0",
        "database_version": "test",
        "diagnostics": [{
            "code": "X", "title": "X", "description": "X", "category": "x",
            "severity": "catastrophic", "status": "active", "authorities": ["GENERIC"],
            "ectd_versions": ["4.0"], "detection_stage": "test", "remediation": ["Fix it"],
            "source_references": ["Internal test"], "implementation_refs": ["test.py"]
        }],
        "regulatory_rules": [],
    }
    path = tmp_path / "invalid.json"
    path.write_text(json.dumps(payload), encoding="utf-8")
    with pytest.raises(ValueError, match="severity is not supported"):
        load_validation_error_database(path)
