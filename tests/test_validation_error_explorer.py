from PySide6.QtCore import Qt
from PySide6.QtWidgets import QApplication

from open_ectd_validator.validation_error_explorer import ValidationErrorExplorerDialog


def test_validation_error_explorer_loads_offline_catalogue_and_rule_boundaries():
    app = QApplication.instance() or QApplication([])
    dialog = ValidationErrorExplorerDialog()
    assert dialog.diagnostic_table.rowCount() == 38
    assert dialog.rule_table.rowCount() == 2

    # The initial selection follows catalogue order. Verify that its detail
    # pane matches the selected row, then exercise selection of a known code.
    first_code = dialog.diagnostic_table.item(0, 0).text()
    assert first_code in dialog.diagnostic_details.toPlainText()
    matches = dialog.diagnostic_table.findItems(
        "UNSAFE_ARCHIVE_PATH", Qt.MatchFlag.MatchExactly
    )
    assert matches
    dialog.diagnostic_table.selectRow(matches[0].row())
    assert "UNSAFE_ARCHIVE_PATH" in dialog.diagnostic_details.toPlainText()

    assert "not_implemented_not_evaluable" in dialog.rule_details.toPlainText()
    dialog.close()
    assert app is not None


def test_validation_error_explorer_filters_diagnostics():
    app = QApplication.instance() or QApplication([])
    dialog = ValidationErrorExplorerDialog()
    dialog.search_input.setText("contains no Submission element")
    dialog.refresh_diagnostics()
    assert dialog.diagnostic_table.rowCount() == 1
    assert dialog.diagnostic_table.item(0, 0).text() == "SUBMISSION_ELEMENT_MISSING"
    dialog.close()
    assert app is not None



def test_validation_error_explorer_shows_catalogue_coverage_dimensions():
    app = QApplication.instance() or QApplication([])
    dialog = ValidationErrorExplorerDialog()
    assert "38 curated diagnostics" in dialog.coverage_summary.text()
    assert "2 regulatory references" in dialog.coverage_summary.text()
    rows = [
        tuple(dialog.coverage_table.item(row, column).text() for column in range(3))
        for row in range(dialog.coverage_table.rowCount())
    ]
    assert any(row[0] == "Diagnostics" and "By authority:" in row[1] for row in rows)
    assert any(row[0] == "Diagnostics" and "By category:" in row[1] for row in rows)
    assert any(
        row[0] == "Regulatory references" and "By implementation status:" in row[1]
        for row in rows
    )
    assert "Validation-session findings loaded: 0" in dialog.coverage_observed_note.text()
    dialog.close()
    assert app is not None



def test_validation_error_explorer_displays_observed_finding_enrichment():
    app = QApplication.instance() or QApplication([])
    records = [
        {
            "rule_id": "UNSAFE_ARCHIVE_PATH",
            "authority": "FDA",
            "ectd_version": "4.0",
            "diagnostic_knowledge": {
                "status": "matched",
                "code": "UNSAFE_ARCHIVE_PATH",
            },
        },
        {
            "rule_id": "UNKNOWN-LOCAL-CHECK",
            "authority": "FDA",
            "ectd_version": "4.0",
            "diagnostic_knowledge": {
                "status": "unmapped",
                "requested_code": "UNKNOWN-LOCAL-CHECK",
            },
        },
    ]
    dialog = ValidationErrorExplorerDialog(issue_records=records)
    assert "Validation-session findings loaded: 2" in dialog.coverage_observed_note.text()
    assert "Unmapped records: 1" in dialog.coverage_observed_note.text()
    rows = [
        tuple(dialog.coverage_table.item(row, column).text() for column in range(3))
        for row in range(dialog.coverage_table.rowCount())
    ]
    assert ("Observed findings", "By enrichment status: matched", "1") in rows
    assert ("Observed findings", "By enrichment status: unmapped", "1") in rows
    assert ("Observed findings", "By diagnostic code: UNSAFE_ARCHIVE_PATH", "1") in rows
    assert ("Observed findings", "Unmapped diagnostic code: UNKNOWN-LOCAL-CHECK", "1") in rows
    assert ("Observed findings", "By authority: FDA", "2") in rows
    assert ("Observed findings", "By eCTD version: 4.0", "2") in rows
    dialog.close()
    assert app is not None
