import os
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PySide6.QtWidgets import QApplication
from PySide6.QtCharts import QChart

from open_ectd_validator.visual_analytics import (
    VisualAnalyticsDialog, _line_chart, _module_chart, _reviewer_chart, _rule_chart,
    _lifecycle_timeline_chart, _application_comparison_chart,
    _authority_hotspot_chart,
)
from open_ectd_validator.dashboard import build_dashboard_metrics


def _app():
    return QApplication.instance() or QApplication([])


def _metrics():
    reports = [
        {"generated_at": "2026-12-09", "findings": [
            {"finding_id": "a", "severity": "ERROR", "rule_id": "R1", "path": "0001/m1/a.xml"}
        ]},
        {"generated_at": "2026-12-10", "findings": [
            {"finding_id": "a", "severity": "ERROR", "rule_id": "R1", "path": "0001/m1/a.xml"},
            {"finding_id": "b", "severity": "WARNING", "rule_id": "R2", "path": "0002/m3/b.xml"}
        ]},
    ]
    store = {"resolutions": {
        "a": {"status": "Resolved", "reviewer": "Reviewer A"},
        "b": {"status": "Open", "reviewer": "Reviewer B"},
    }}
    return reports, store, build_dashboard_metrics(reports, store)


def test_chart_builders_return_qcharts():
    _app()
    reports, store, metrics = _metrics()
    for chart in (_line_chart(metrics), _module_chart(metrics), _reviewer_chart(metrics), _rule_chart(metrics)):
        assert isinstance(chart, QChart)
        assert chart.series()


def test_visual_analytics_dialog_builds_tabs_offscreen():
    _app()
    reports, store, _ = _metrics()
    dialog = VisualAnalyticsDialog(reports, store)
    assert dialog.tabs.count() == 6
    assert dialog.tabs.tabText(1) == "Module heatmap"
    assert dialog.tabs.tabText(2) == "Reviewer performance"
    dialog.close()



def _portfolio_metrics():
    return {
        "sequence_lifecycle": [
            {"application": "NDA 100", "project": "P1", "run": 1,
             "generated_at": "2026-12-01", "total_findings": 3,
             "sequence_counts": [{"sequence": "0001", "count": 3}]},
            {"application": "NDA 100", "project": "P1", "run": 2,
             "generated_at": "2026-12-02", "total_findings": 1,
             "sequence_counts": [{"sequence": "0002", "count": 1}]},
            {"application": "NDA 100", "project": "P3", "run": 1,
             "generated_at": "2026-12-03", "total_findings": 4,
             "sequence_counts": [{"sequence": "0001", "count": 4}]},
            {"application": "BLA 200", "project": "P2", "run": 1,
             "generated_at": "2026-12-02", "total_findings": 2,
             "sequence_counts": [{"sequence": "0001", "count": 2}]},
        ],
        "finding_lifecycle": [
            {"application": "NDA 100", "project": "P1", "rule_id": "REF-1",
             "canonical_path": "m3/a.pdf", "observed_sequences": ["0001", "0002"],
             "snapshot_count": 2, "occurrence_count": 2,
             "state": "Recurring across sequences", "first_seen": "2026-12-01",
             "last_seen": "2026-12-02"},
            {"application": "NDA 100", "project": "P1", "rule_id": "PDF-1",
             "canonical_path": "m5/b.pdf", "observed_sequences": ["0001"],
             "snapshot_count": 1, "occurrence_count": 1,
             "state": "Not reproduced in latest snapshot", "first_seen": "2026-12-01",
             "last_seen": "2026-12-01"},
            {"application": "BLA 200", "project": "P2", "rule_id": "XML-1",
             "canonical_path": "m1/index.xml", "observed_sequences": ["0001"],
             "snapshot_count": 1, "occurrence_count": 1,
             "state": "Observed once", "first_seen": "2026-12-02",
             "last_seen": "2026-12-02"},
        ],
        "lifecycle_summary": {
            "tracked_findings": 3, "recurring_across_sequences": 1,
            "persistent_in_latest_snapshot": 0,
            "not_reproduced_in_latest_snapshot": 1, "observed_once": 1,
        },
        "authority_rule_hotspots": [{
            "authority": "FDA", "rule_id": "FDA-CRIT-1306",
            "occurrences": 4, "affected_projects": 2, "projects": ["P1", "P2"],
        }],
        "remediation_effectiveness": {
            "plans": 1, "approved": 1, "verified": 1,
            "reproduced_after_action": 0, "not_reproduced_after_action": 1,
            "awaiting_post_action_snapshot": 0,
            "observed_non_recurrence_rate_percent": 50.0,
            "verification_pass_rate_percent": 80.0,
        },
        "remediation_plans": [{
            "project": "P1", "application": "NDA 100", "authority": "FDA",
            "rule_id": "FDA-CRIT-1306", "plan_status": "Verified",
            "owner": "Publishing", "evidence_count": 1,
            "verification_passed": 2, "verification_total": 2,
            "approved": True, "outcome": "Not reproduced after action",
            "latest_post_action_snapshot": "2026-12-03",
        }],
        "remediation_interpretation": "Not reproduced does not prove remediation or acceptance.",
    }


def test_lifecycle_chart_builders_return_qcharts():
    _app()
    portfolio = _portfolio_metrics()
    assert isinstance(_lifecycle_timeline_chart(portfolio["sequence_lifecycle"]), QChart)
    assert isinstance(_application_comparison_chart(portfolio), QChart)
    assert isinstance(_authority_hotspot_chart(portfolio), QChart)
    assert len(_authority_hotspot_chart(portfolio).series()) == 1
    assert len(_lifecycle_timeline_chart(portfolio["sequence_lifecycle"]).series()) == 3
    comparison = _application_comparison_chart(portfolio)
    assert comparison.series()[0].barSets()[0].at(1) == 5


def test_portfolio_lifecycle_tab_filters_by_application_and_state():
    _app()
    reports, store, _ = _metrics()
    dialog = VisualAnalyticsDialog(reports, store, portfolio_metrics=_portfolio_metrics())
    assert dialog.tabs.count() == 9
    assert dialog.tabs.tabText(6) == "Application lifecycle"
    assert dialog.tabs.tabText(7) == "Authority hotspots"
    assert dialog.tabs.tabText(8) == "Remediation effectiveness"
    assert dialog.authority_hotspot_table.rowCount() == 1
    assert dialog.authority_hotspot_table.item(0, 1).text() == "FDA-CRIT-1306"
    assert dialog.remediation_table.rowCount() == 1
    assert any(
        "Observed non-recurrence: 50.0%" in label.text()
        for label in dialog.findChildren(__import__("PySide6.QtWidgets", fromlist=["QLabel"]).QLabel)
    )
    assert dialog.remediation_table.item(0, 10).text() == "Not reproduced after action"
    assert dialog.lifecycle_table.rowCount() == 3
    assert dialog.lifecycle_table.columnCount() == 11
    assert dialog.lifecycle_table.isColumnHidden(10)
    assert dialog.lifecycle_table.item(0, 10) is not None

    dialog.lifecycle_application_filter.setCurrentText("NDA 100")
    assert dialog.lifecycle_table.rowCount() == 2

    dialog.lifecycle_state_filter.setCurrentText("Recurring across sequences")
    assert dialog.lifecycle_table.rowCount() == 1
    assert dialog.lifecycle_table.item(0, 2).text() == "REF-1"
    dialog.close()


def _sequence_history_result():
    return {
        "events": [
            {"sequence": "0001", "ordinal": 1, "document_id": "doc-1",
             "operation": "new", "href": "m3/original.pdf", "status": "added"},
            {"sequence": "0002", "ordinal": 1, "document_id": "doc-1",
             "operation": "replace", "href": "m3/revised.pdf",
             "resolved_target": "m3/original.pdf", "status": "replaced"},
            {"sequence": "0003", "ordinal": 1, "document_id": "doc-2",
             "operation": "new", "href": "m1/form.pdf", "status": "added"},
        ]
    }


def test_document_history_visual_analytics_tab_renders_timelines_and_state_comparisons():
    _app()
    reports, store, _ = _metrics()
    dialog = VisualAnalyticsDialog(
        reports, store, sequence_history_result=_sequence_history_result()
    )
    assert dialog.tabs.count() == 7
    assert dialog.tabs.tabText(6) == "Document history"
    assert dialog.replacement_chain_table.rowCount() == 1
    assert dialog.document_state_table.rowCount() == 3
    assert dialog.document_history_filter.count() == 3

    dialog.document_history_filter.setCurrentText("doc-1")
    assert dialog.replacement_chain_table.rowCount() == 1
    assert dialog.document_state_table.rowCount() == 2
    dialog.close()



def test_history_insights_tab_separates_findings_knowledge_and_execution():
    _app()
    reports = [
        {
            "generated_at": "2026-12-23T10:00:00+00:00",
            "findings": [
                {"finding_id": "F-1", "rule_id": "R1", "path": "0001/m1/a.xml",
                 "diagnostic_knowledge": {"status": "unmapped", "code": "D-1"}}
            ],
            "profile_execution": {"rules": [
                {"rule_id": "P-1", "status": "executed"}
            ]},
        },
        {
            "generated_at": "2026-12-24T10:00:00+00:00",
            "findings": [
                {"finding_id": "F-1", "rule_id": "R1", "path": "0001/m1/a.xml",
                 "diagnostic_knowledge": {"status": "matched", "code": "D-1"}},
                {"finding_id": "F-2", "rule_id": "R2", "path": "0002/m3/b.xml",
                 "diagnostic_knowledge": {"status": "unmapped", "code": "D-2"}},
            ],
            "profile_execution": {"rules": [
                {"rule_id": "P-1", "status": "not_evaluable"}
            ]},
        },
    ]
    dialog = VisualAnalyticsDialog(reports, {"resolutions": {}})
    assert dialog.tabs.count() == 6
    assert dialog.tabs.tabText(5) == "Run history insights"
    assert dialog.history_comparison_table.rowCount() == 1
    assert dialog.history_comparison_table.item(0, 2).text() == "1"
    assert dialog.history_comparison_table.item(0, 5).text() == "1"
    assert dialog.diagnostic_coverage_table.rowCount() == 2
    assert dialog.diagnostic_coverage_table.item(0, 3).text() == "1"
    assert dialog.diagnostic_coverage_table.item(1, 2).text() == "1"
    assert dialog.profile_execution_table.rowCount() == 2
    assert dialog.profile_execution_table.item(0, 2).text() == "1"
    assert dialog.profile_execution_table.item(1, 3).text() == "1"
    dialog.close()


def test_history_insights_displays_recurring_and_unmapped_diagnostic_codes():
    _app()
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
                    "status": "unmapped", "requested_code": "UNKNOWN_ARCHIVE_CODE",
                }},
            ],
        },
    ]
    dialog = VisualAnalyticsDialog(reports, {"resolutions": {}})
    assert dialog.diagnostic_recurrence_table.rowCount() == 1
    assert dialog.diagnostic_recurrence_table.item(0, 0).text() == "ARCHIVE_UNREADABLE"
    assert dialog.diagnostic_recurrence_table.item(0, 4).text() == "2"
    assert dialog.diagnostic_recurrence_table.item(0, 5).text() == "2"
    assert dialog.unmapped_diagnostic_table.rowCount() == 1
    assert dialog.unmapped_diagnostic_table.item(0, 0).text() == "UNKNOWN_ARCHIVE_CODE"
    assert dialog.unmapped_diagnostic_table.item(0, 1).text() == "2"
    dialog.close()
