from datetime import datetime, timezone

from open_ectd_validator.dashboard import build_dashboard_metrics, calculate_quality_score
from open_ectd_validator.history import load_report_history, save_report_snapshot
from open_ectd_validator.resolution import update_resolution


def test_quality_score_uses_transparent_configurable_weights():
    findings = [
        {"severity": "ERROR", "review": {"status": "Open"}},
        {"severity": "WARNING", "review": {"status": "Resolved"}},
    ]
    score = calculate_quality_score(findings)
    assert score["penalty"] == 5.5
    assert score["score"] == 94.5
    custom = calculate_quality_score(findings, {
        "severity_weights": {"ERROR": 10, "WARNING": 4},
        "status_multipliers": {"Open": 1, "Resolved": 0.5},
    })
    assert custom["penalty"] == 12
    assert "not a regulatory compliance" in custom["disclaimer"].lower()


def test_score_is_clamped_and_empty_report_is_not_implicitly_compliant():
    result = calculate_quality_score([{"severity": "ERROR"}] * 30)
    assert result["score"] == 0
    assert calculate_quality_score([])["score"] == 100


def test_dashboard_counts_review_status_and_top_rules():
    findings = [
        {"finding_id": "a", "rule_id": "R1", "severity": "ERROR", "path": "0001/m1/a.xml"},
        {"finding_id": "b", "rule_id": "R1", "severity": "WARNING", "path": "0002/m3/b.xml"},
        {"finding_id": "c", "rule_id": "R2", "severity": "ERROR", "path": "0002/m3/c.xml"},
    ]
    store = {"resolutions": {
        "a": {"status": "Open", "reviewer": "Alex"},
        "b": {"status": "Resolved", "reviewer": "Sam"},
        "c": {"status": "In Review", "reviewer": "Alex"},
    }}
    report = {
        "generated_at": "2026-12-10T10:00:00+00:00",
        "summary": {"total_findings": 3, "errors": 2, "warnings": 1, "information": 0},
        "findings": findings,
    }
    result = build_dashboard_metrics([report], store)
    assert result["review_status"] == {"Open": 1, "In Review": 1, "Resolved": 1, "Accepted": 0}
    assert result["top_rules"][0] == {"rule_id": "R1", "count": 2}
    assert result["by_module"] == [{"module": "M1", "count": 1}, {"module": "M3", "count": 2}]
    assert result["reviewer_workload"][0]["reviewer"] == "Alex"


def test_dashboard_sequence_trend_compares_multiple_snapshots():
    before = {"generated_at": "2026-12-09", "findings": [
        {"path": "0001/m1/a.xml", "severity": "ERROR"}
    ]}
    after = {"generated_at": "2026-12-10", "findings": [
        {"path": "0001/m1/a.xml", "severity": "ERROR"},
        {"path": "0002/m3/b.xml", "severity": "WARNING"},
    ]}
    result = build_dashboard_metrics([before, after])
    assert result["run_count"] == 2
    assert any(row["run"] == 1 and row["sequence"] == "0001" and row["count"] == 1 for row in result["sequence_trend"])
    assert any(row["run"] == 2 and row["sequence"] == "0002" and row["count"] == 1 for row in result["sequence_trend"])


def test_snapshot_history_is_stored_outside_submission(tmp_path):
    submission = tmp_path / "submission"
    submission.mkdir()
    report = {"generated_at": "2026-12-10T10:00:00+00:00", "findings": []}
    saved = save_report_snapshot(submission, report)
    assert submission not in saved.parents
    assert load_report_history(submission) == [report]


def test_resolution_timestamp_is_recorded_and_cleared_on_reopen():
    stamp = datetime(2026, 12, 10, tzinfo=timezone.utc)
    store = update_resolution({"resolutions": {}}, "f1", status="In Review", updated_at=stamp)
    resolved = update_resolution(store, "f1", status="Resolved", updated_at=stamp)
    assert resolved["resolutions"]["f1"]["resolved_at"] == stamp.isoformat()
    reopened = update_resolution(resolved, "f1", status="Open", updated_at=stamp)
    assert reopened["resolutions"]["f1"]["resolved_at"] is None


def test_dashboard_separates_finding_deltas_knowledge_coverage_and_profile_execution():
    before = {
        "generated_at": "2026-12-23T10:00:00+00:00",
        "findings": [
            {"finding_id": "F-1", "rule_id": "R1", "path": "0001/m1/a.xml",
             "diagnostic_knowledge": {"status": "unmapped", "code": "D-1"}},
            {"finding_id": "F-2", "rule_id": "R2", "path": "0001/m3/b.xml"},
        ],
        "profile_execution": {"rules": [
            {"rule_id": "P-1", "status": "executed"},
            {"rule_id": "P-2", "status": "not_evaluable"},
        ]},
    }
    after = {
        "generated_at": "2026-12-24T10:00:00+00:00",
        "findings": [
            {"finding_id": "F-1", "rule_id": "R1", "path": "0001/m1/a.xml",
             "diagnostic_knowledge": {"status": "matched", "code": "D-1"}},
            {"finding_id": "F-3", "rule_id": "R3", "path": "0002/m5/c.xml",
             "diagnostic_knowledge": {"status": "unmapped", "code": "D-3"}},
        ],
        "profile_execution": {"rules": [
            {"rule_id": "P-1", "status": "not_evaluable"},
            {"rule_id": "P-3", "status": "not_implemented"},
        ]},
    }

    result = build_dashboard_metrics([after, before])

    assert result["history_trend"] == [{
        "run": 2,
        "generated_at": "2026-12-24T10:00:00+00:00",
        "new_findings": 1,
        "persistent_findings": 1,
        "not_reproduced": 1,
        "diagnostic_enrichment_changes": 1,
        "profile_execution_changes": 3,
    }]
    assert result["diagnostic_coverage_trend"] == [
        {"run": 1, "generated_at": "2026-12-23T10:00:00+00:00",
         "matched": 0, "unmapped": 1, "not_recorded": 1, "other": 0},
        {"run": 2, "generated_at": "2026-12-24T10:00:00+00:00",
         "matched": 1, "unmapped": 1, "not_recorded": 0, "other": 0},
    ]
    assert result["profile_execution_trend"] == [
        {"run": 1, "generated_at": "2026-12-23T10:00:00+00:00",
         "executed": 1, "not_evaluable": 1, "not_implemented": 0,
         "not_recorded": 0, "other": 0},
        {"run": 2, "generated_at": "2026-12-24T10:00:00+00:00",
         "executed": 0, "not_evaluable": 1, "not_implemented": 1,
         "not_recorded": 0, "other": 0},
    ]


def test_dashboard_tracks_recurring_matched_and_unmapped_diagnostic_codes():
    reports = [
        {
            "generated_at": "2026-12-22T10:00:00+00:00",
            "findings": [
                {"finding_id": "F-1", "diagnostic_knowledge": {
                    "status": "matched", "code": "ARCHIVE_UNREADABLE",
                    "title": "Archive unreadable", "category": "archive",
                    "knowledge_severity": "error",
                }},
                {"finding_id": "F-2", "diagnostic_knowledge": {
                    "status": "unmapped", "requested_code": "UNKNOWN_ARCHIVE_CODE",
                }},
            ],
        },
        {
            "generated_at": "2026-12-23T10:00:00+00:00",
            "findings": [
                {"finding_id": "F-3", "diagnostic_knowledge": {
                    "status": "matched", "code": "ARCHIVE_UNREADABLE",
                    "title": "Archive unreadable", "category": "archive",
                    "knowledge_severity": "error",
                }},
                {"finding_id": "F-4", "diagnostic_knowledge": {
                    "status": "matched", "code": "MESSAGE_PARSE_FAILED",
                    "title": "Message parse failed", "category": "xml_structure",
                    "knowledge_severity": "error",
                }},
                {"finding_id": "F-5", "diagnostic_knowledge": {
                    "status": "unmapped", "requested_code": "UNKNOWN_ARCHIVE_CODE",
                }},
            ],
        },
    ]

    result = build_dashboard_metrics(reports)

    assert result["diagnostic_code_recurrence"] == [
        {
            "code": "ARCHIVE_UNREADABLE", "title": "Archive unreadable",
            "category": "archive", "knowledge_severity": "error",
            "occurrence_count": 2, "runs": [1, 2], "first_seen": "2026-12-22T10:00:00+00:00",
            "last_seen": "2026-12-23T10:00:00+00:00", "run_count": 2,
        },
        {
            "code": "MESSAGE_PARSE_FAILED", "title": "Message parse failed",
            "category": "xml_structure", "knowledge_severity": "error",
            "occurrence_count": 1, "runs": [2], "first_seen": "2026-12-23T10:00:00+00:00",
            "last_seen": "2026-12-23T10:00:00+00:00", "run_count": 1,
        },
    ]
    assert result["unmapped_code_recurrence"] == [{
        "requested_code": "UNKNOWN_ARCHIVE_CODE", "occurrence_count": 2,
        "runs": [1, 2], "first_seen": "2026-12-22T10:00:00+00:00",
        "last_seen": "2026-12-23T10:00:00+00:00", "run_count": 2,
    }]
