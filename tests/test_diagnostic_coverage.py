from __future__ import annotations

import json

from open_ectd_validator.diagnostic_coverage import (
    build_diagnostic_coverage_report,
    write_diagnostic_coverage_report,
)
from open_ectd_validator.validation_error_database import load_validation_error_database


def test_coverage_report_separates_catalogue_and_regulatory_rule_statuses():
    database = load_validation_error_database()
    report = build_diagnostic_coverage_report(database=database)

    assert report["schema_version"] == "open-ectd-diagnostic-coverage/1.0"
    assert report["catalogue"]["diagnostic_count"] == len(database.diagnostics)
    assert report["catalogue"]["regulatory_rule_count"] == len(database.regulatory_rules)
    statuses = {
        row["implementation_status"]: row["count"]
        for row in report["catalogue"]["regulatory_rules_by_implementation_status"]
    }
    assert statuses["not_implemented_not_evaluable"] == 2
    assert "compliance" in report["scope_notice"]


def test_observed_records_count_unmapped_without_treating_as_failure():
    records = [
        {
            "rule_id": "eCTD4-063",
            "authority": "PMDA",
            "ectd_version": "4.0",
            "diagnostic_knowledge": {"status": "unmapped", "requested_code": "eCTD4-063"},
        },
        {
            "rule_id": "ARCHIVE_UNREADABLE",
            "authority": "FDA",
            "ectd_version": "4.0",
            "diagnostic_knowledge": {"status": "matched", "code": "ARCHIVE_UNREADABLE"},
        },
    ]
    report = build_diagnostic_coverage_report(records)
    observed = report["observed_issue_records"]

    assert observed["record_count"] == 2
    assert observed["unmapped_record_count"] == 1
    assert observed["unmapped_codes"] == [{"code": "eCTD4-063", "count": 1}]
    assert {row["status"]: row["count"] for row in observed["enrichment_by_status"]} == {
        "matched": 1, "unmapped": 1
    }
    assert {row["authority"]: row["count"] for row in observed["records_by_authority"]} == {
        "FDA": 1, "PMDA": 1
    }


def test_unenriched_records_are_visible_not_silently_dropped():
    report = build_diagnostic_coverage_report([{"rule_id": "RULE-X"}])
    assert report["observed_issue_records"]["enrichment_by_status"] == [
        {"status": "not_enriched", "count": 1}
    ]


def test_coverage_json_export_is_deterministic(tmp_path):
    records = [{"rule_id": "RULE-X", "diagnostic_knowledge": {"status": "unmapped"}}]
    first = write_diagnostic_coverage_report(tmp_path / "nested" / "coverage.json", records)
    first_text = first.read_text(encoding="utf-8")
    second = write_diagnostic_coverage_report(tmp_path / "nested" / "coverage.json", records)

    assert second.read_text(encoding="utf-8") == first_text
    assert json.loads(first_text)["observed_issue_records"]["record_count"] == 1
