from PySide6.QtWidgets import QApplication

from open_ectd_validator.validation_error_explorer import ValidationErrorExplorerDialog


def test_validation_error_explorer_loads_offline_catalogue_and_rule_boundaries():
    app = QApplication.instance() or QApplication([])
    dialog = ValidationErrorExplorerDialog()
    assert dialog.diagnostic_table.rowCount() == 10
    assert dialog.rule_table.rowCount() == 2
    assert "UNSAFE_ARCHIVE_PATH" in dialog.diagnostic_details.toPlainText()
    assert "not_implemented_not_evaluable" in dialog.rule_details.toPlainText()
    dialog.close()
    assert app is not None


def test_validation_error_explorer_filters_diagnostics():
    app = QApplication.instance() or QApplication([])
    dialog = ValidationErrorExplorerDialog()
    dialog.search_input.setText("submission unit")
    dialog.refresh_diagnostics()
    assert dialog.diagnostic_table.rowCount() == 1
    assert dialog.diagnostic_table.item(0, 0).text() == "MESSAGE_PARSE_FAILED"
    dialog.close()
    assert app is not None
