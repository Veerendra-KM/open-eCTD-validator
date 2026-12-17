import os
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PySide6.QtWidgets import QApplication

from open_ectd_validator.v4_message_ui import V4MessageIntelligenceDialog


def _app():
    return QApplication.instance() or QApplication([])


def test_v4_message_intelligence_dialog_builds_and_starts_without_package():
    _app()
    dialog = V4MessageIntelligenceDialog()
    assert dialog.package_root is None
    assert dialog.message_paths == []
    assert dialog.vocabulary_registry.versions() == {}
    assert dialog.version_input.text() == "1.7"
    assert dialog.schema_picker.count() == 0
    dialog.close()


def test_history_review_panel_shows_sequence_issues_and_scope_limitation():
    _app()
    dialog = V4MessageIntelligenceDialog()
    records = [{
        "application_id": "app-1",
        "contract_version": "1.0",
        "complete": False,
        "sequence_numbers": [1, 3],
        "snapshots": [{"message_id": "m1"}, {"message_id": "m3"}],
        "issues": [{
            "code": "SEQUENCE_GAP",
            "severity": "warning",
            "message": "Sequence 2 is absent from supplied history.",
            "sequence_number": 2,
        }],
    }, {
        "application_id": "app-2",
        "contract_version": "1.0",
        "complete": True,
        "sequence_numbers": [1],
        "snapshots": [{"message_id": "m1"}],
        "issues": [],
    }]

    dialog._populate_history_review(records)

    assert dialog.history_table.rowCount() == 2
    assert dialog.history_table.item(0, 0).text() == "app-1"
    assert dialog.history_table.item(0, 1).text() == "Issues detected"
    assert dialog.history_table.item(0, 2).text() == "1, 3"
    assert dialog.history_table.item(0, 3).text() == "2"
    assert dialog.history_table.item(0, 4).text() == "1"
    details = dialog.history_issue_details.toPlainText()
    assert "SEQUENCE_GAP" in details
    assert "sequence 2" in details
    assert "does not prove that every historical submission" in details

    dialog.history_table.selectRow(1)
    assert "Application: app-2" in dialog.history_issue_details.toPlainText()
    assert "No history-contract issues" in dialog.history_issue_details.toPlainText()
    dialog.close()


def test_history_review_panel_clears_stale_rows_when_no_histories_are_available():
    _app()
    dialog = V4MessageIntelligenceDialog()
    dialog._populate_history_review([{
        "application_id": "app-1",
        "contract_version": "1.0",
        "complete": True,
        "sequence_numbers": [1],
        "snapshots": [{"message_id": "m1"}],
        "issues": [],
    }])

    dialog._populate_history_review([])

    assert dialog.history_table.rowCount() == 0
    assert "Run the v4.0 analysis first" in dialog.history_issue_details.toPlainText()
    dialog.close()
