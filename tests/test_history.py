from pathlib import Path
import json

import pytest

from open_ectd_validator.history import (
    COMPARISON_SCHEMA, SNAPSHOT_SCHEMA, compare_report_history,
    compare_report_snapshots, history_directory, load_report_history,
    save_report_snapshot,
)


def _report(timestamp, findings, rules=None):
    return {
        "generated_at": timestamp, "submission_root": "/local/submission",
        "findings": findings, "profile_execution": {"rules": rules or []},
    }


def _finding(fid, *, status="matched", code="ARCHIVE_UNREADABLE", message="Issue"):
    return {
        "finding_id": fid, "rule_id": "ARCHIVE_UNREADABLE",
        "path": "submission.zip", "message": message,
        "diagnostic_knowledge": {"status": status, "code": code},
    }


def test_save_load_snapshots_are_versioned_and_stored_outside_submission(tmp_path):
    submission = tmp_path / "submission"
    submission.mkdir()
    report = _report("2026-12-24T10:00:00+00:00", [_finding("F-1")])
    path = save_report_snapshot(submission, report)
    loaded = load_report_history(submission)
    stored = json.loads(path.read_text(encoding="utf-8"))
    assert path.parent == history_directory(submission)
    assert path.parent != submission
    assert stored["snapshot_schema"] == SNAPSHOT_SCHEMA
    assert stored["snapshot_id"]
    assert loaded == [report]
    assert report.get("snapshot_id") is None


def test_load_history_keeps_legacy_reports_and_skips_malformed_files(tmp_path):
    directory = history_directory(tmp_path / "submission")
    directory.mkdir(parents=True)
    (directory / "legacy.json").write_text(
        json.dumps(_report("2026-12-23T10:00:00+00:00", [])), encoding="utf-8"
    )
    (directory / "broken.json").write_text("{", encoding="utf-8")
    reports = load_report_history(tmp_path / "submission")
    assert len(reports) == 1
    assert reports[0]["generated_at"].startswith("2026-12-23")


def test_comparison_separates_finding_changes_from_enrichment_changes():
    before = _report("2026-12-23T10:00:00+00:00", [
        _finding("F-1", status="unmapped"), _finding("F-2"),
    ], [{"rule_id": "R-1", "status": "executed", "finding_count": 2}])
    after = _report("2026-12-24T10:00:00+00:00", [
        _finding("F-1", status="matched"), _finding("F-3"),
    ], [{"rule_id": "R-1", "status": "not_evaluable", "finding_count": 0}])
    result = compare_report_snapshots(before, after)
    assert result["schema"] == COMPARISON_SCHEMA
    assert [x["finding_id"] for x in result["finding_comparison"]["new_findings"]] == ["F-3"]
    assert [x["finding_id"] for x in result["finding_comparison"]["resolved_or_not_reproduced"]] == ["F-2"]
    assert len(result["diagnostic_enrichment_changes"]) == 1
    assert result["diagnostic_enrichment_changes"][0]["before"]["status"] == "unmapped"
    assert result["diagnostic_enrichment_changes"][0]["after"]["status"] == "matched"
    assert result["profile_execution_changes"][0]["before"]["status"] == "executed"
    assert "does not prove remediation" in result["interpretation"]["finding_absence"]


def test_comparison_uses_deterministic_fallback_for_imported_findings_without_ids():
    old = _report("2026-12-23", [{"rule_id": "R", "path": "a.xml", "message": "bad"}])
    new = _report("2026-12-24", [{"rule_id": "R", "path": "a.xml", "message": "bad"}])
    result = compare_report_snapshots(old, new)
    assert result["finding_comparison"]["before_total"] == 1
    assert result["finding_comparison"]["after_total"] == 1
    assert result["finding_comparison"]["persistent_findings"]


def test_compare_history_compares_adjacent_reports_chronologically():
    reports = [
        _report("2026-12-24", [_finding("F-2")]),
        _report("2026-12-22", [_finding("F-1")]),
        _report("2026-12-23", [_finding("F-1"), _finding("F-2")]),
    ]
    comparisons = compare_report_history(reports)
    assert len(comparisons) == 2
    assert comparisons[0]["before_generated_at"] == "2026-12-22"
    assert comparisons[1]["after_generated_at"] == "2026-12-24"


def test_snapshot_rejects_invalid_report(tmp_path):
    with pytest.raises(ValueError, match="findings list"):
        save_report_snapshot(tmp_path, {"summary": {}})
