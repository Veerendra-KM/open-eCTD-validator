"""Searchable desktop explorer for the offline validation error database."""
from __future__ import annotations

from PySide6.QtWidgets import (
    QComboBox,
    QDialog,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QLineEdit,
    QPlainTextEdit,
    QPushButton,
    QTableWidget,
    QTableWidgetItem,
    QTabWidget,
    QVBoxLayout,
    QWidget,
)

from .diagnostic_coverage import build_diagnostic_coverage_report
from .validation_error_database import (
    RegulatoryRuleReference,
    ValidationDiagnostic,
    load_validation_error_database,
)


class ValidationErrorExplorerDialog(QDialog):
    """Browse diagnostic guidance and regulatory rule boundaries offline."""

    def __init__(self, parent: QWidget | None = None, issue_records: list[dict] | None = None) -> None:
        super().__init__(parent)
        self.setWindowTitle("Validation Error Knowledge Base")
        self.resize(1120, 760)
        self.database = load_validation_error_database()
        self.issue_records = list(issue_records or [])
        self._visible_diagnostics: list[ValidationDiagnostic] = []
        self._visible_rules: list[RegulatoryRuleReference] = []

        root = QVBoxLayout(self)
        root.addWidget(QLabel(
            f"Offline knowledge base v{self.database.database_version} | "
            f"{len(self.database.diagnostics)} diagnostics | "
            f"{len(self.database.regulatory_rules)} regulatory references"
        ))
        self.tabs = QTabWidget()
        root.addWidget(self.tabs)

        diagnostic_tab = QWidget()
        diagnostic_layout = QVBoxLayout(diagnostic_tab)
        filters = QHBoxLayout()
        self.search_input = QLineEdit()
        self.search_input.setPlaceholderText("Search code, title, description or remediation")
        self.authority_filter = QComboBox()
        authorities = sorted({value for item in self.database.diagnostics for value in item.authorities})
        self.authority_filter.addItems(["All authorities", *authorities])
        self.version_filter = QComboBox()
        versions = sorted({value for item in self.database.diagnostics for value in item.ectd_versions})
        self.version_filter.addItems(["All versions", *versions])
        self.category_filter = QComboBox()
        categories = sorted({item.category for item in self.database.diagnostics})
        self.category_filter.addItems(["All categories", *categories])
        self.severity_filter = QComboBox()
        severities = sorted({item.severity for item in self.database.diagnostics})
        self.severity_filter.addItems(["All severities", *severities])
        self.search_button = QPushButton("Search")
        filters.addWidget(self.search_input, 3)
        filters.addWidget(self.authority_filter)
        filters.addWidget(self.version_filter)
        filters.addWidget(self.category_filter)
        filters.addWidget(self.severity_filter)
        filters.addWidget(self.search_button)
        diagnostic_layout.addLayout(filters)

        self.diagnostic_table = QTableWidget(0, 5)
        self.diagnostic_table.setHorizontalHeaderLabels(
            ["Code", "Title", "Severity", "Category", "Scope"]
        )
        self.diagnostic_table.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        self.diagnostic_table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        self.diagnostic_table.horizontalHeader().setStretchLastSection(True)
        self.diagnostic_table.horizontalHeader().setSectionResizeMode(
            1, QHeaderView.ResizeMode.Stretch
        )
        diagnostic_layout.addWidget(self.diagnostic_table)
        diagnostic_layout.addWidget(QLabel("Diagnostic details and remediation"))
        self.diagnostic_details = QPlainTextEdit()
        self.diagnostic_details.setReadOnly(True)
        diagnostic_layout.addWidget(self.diagnostic_details)
        self.tabs.addTab(diagnostic_tab, "Diagnostic catalogue")

        rules_tab = QWidget()
        rules_layout = QVBoxLayout(rules_tab)
        rules_layout.addWidget(QLabel(
            "Regulatory references are traceability records, not proof that a rule is executable."
        ))
        self.rule_table = QTableWidget(0, 5)
        self.rule_table.setHorizontalHeaderLabels(
            ["Rule ID", "Authority", "eCTD", "Severity", "Implementation status"]
        )
        self.rule_table.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        self.rule_table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        self.rule_table.horizontalHeader().setStretchLastSection(True)
        self.rule_table.horizontalHeader().setSectionResizeMode(
            0, QHeaderView.ResizeMode.Stretch
        )
        rules_layout.addWidget(self.rule_table)
        rules_layout.addWidget(QLabel("Source and interpretation boundary"))
        self.rule_details = QPlainTextEdit()
        self.rule_details.setReadOnly(True)
        rules_layout.addWidget(self.rule_details)
        self.tabs.addTab(rules_tab, "Regulatory rule references")

        coverage_tab = QWidget()
        coverage_layout = QVBoxLayout(coverage_tab)
        self.coverage_summary = QLabel()
        self.coverage_summary.setWordWrap(True)
        coverage_layout.addWidget(self.coverage_summary)
        coverage_layout.addWidget(QLabel(
            "Catalogue dimensions and implementation-state references. "
            "These counts are not criterion pass rates or compliance scores."
        ))
        self.coverage_table = QTableWidget(0, 3)
        self.coverage_table.setHorizontalHeaderLabels(
            ["Coverage group", "Dimension", "Count"]
        )
        self.coverage_table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        self.coverage_table.horizontalHeader().setStretchLastSection(True)
        self.coverage_table.horizontalHeader().setSectionResizeMode(
            1, QHeaderView.ResizeMode.Stretch
        )
        coverage_layout.addWidget(self.coverage_table)
        self.coverage_observed_note = QLabel()
        self.coverage_observed_note.setWordWrap(True)
        coverage_layout.addWidget(self.coverage_observed_note)
        self.tabs.addTab(coverage_tab, "Coverage summary")

        self.search_button.clicked.connect(self.refresh_diagnostics)
        self.search_input.returnPressed.connect(self.refresh_diagnostics)
        self.authority_filter.currentTextChanged.connect(self.refresh_diagnostics)
        self.version_filter.currentTextChanged.connect(self.refresh_diagnostics)
        self.category_filter.currentTextChanged.connect(self.refresh_diagnostics)
        self.severity_filter.currentTextChanged.connect(self.refresh_diagnostics)
        self.diagnostic_table.itemSelectionChanged.connect(self.show_selected_diagnostic)
        self.rule_table.itemSelectionChanged.connect(self.show_selected_rule)

        close_button = QPushButton("Close")
        close_button.clicked.connect(self.accept)
        root.addWidget(close_button)
        self.refresh_diagnostics()
        self.refresh_rules()
        self.refresh_coverage()


    def refresh_coverage(self) -> None:
        """Render catalogue and rule-reference dimensions without implying compliance."""
        report = build_diagnostic_coverage_report(self.issue_records, database=self.database)
        catalogue = report["catalogue"]
        observed = report["observed_issue_records"]
        self.coverage_summary.setText(
            f"Database v{report['database_version']} | "
            f"{catalogue['diagnostic_count']} curated diagnostics | "
            f"{catalogue['regulatory_rule_count']} regulatory references"
        )
        dimensions = (
            ("Diagnostics", "By authority", catalogue["diagnostics_by_authority"], "authority"),
            ("Diagnostics", "By eCTD version", catalogue["diagnostics_by_ectd_version"], "ectd_version"),
            ("Diagnostics", "By status", catalogue["diagnostics_by_status"], "status"),
            ("Diagnostics", "By severity", catalogue["diagnostics_by_severity"], "severity"),
            ("Diagnostics", "By category", catalogue["diagnostics_by_category"], "category"),
            ("Regulatory references", "By authority", catalogue["regulatory_rules_by_authority"], "authority"),
            ("Regulatory references", "By eCTD version", catalogue["regulatory_rules_by_ectd_version"], "ectd_version"),
            ("Regulatory references", "By implementation status", catalogue["regulatory_rules_by_implementation_status"], "implementation_status"),
            ("Observed findings", "By enrichment status", observed["enrichment_by_status"], "status"),
            ("Observed findings", "By diagnostic code", observed["records_by_code"], "code"),
            ("Observed findings", "By authority", observed["records_by_authority"], "authority"),
            ("Observed findings", "By eCTD version", observed["records_by_ectd_version"], "ectd_version"),
            ("Observed findings", "Unmapped diagnostic code", observed["unmapped_codes"], "code"),
        )
        rows = [
            (group, f"{dimension}: {item[key]}", str(item["count"]))
            for group, dimension, items, key in dimensions
            for item in items
        ]
        self.coverage_table.setRowCount(len(rows))
        for row, values in enumerate(rows):
            for column, value in enumerate(values):
                self.coverage_table.setItem(row, column, QTableWidgetItem(value))
        self.coverage_observed_note.setText(
            f"Validation-session findings loaded: {observed['record_count']} | "
            f"Unmapped records: {observed['unmapped_record_count']}. "
            "Unmapped means no exact curated diagnostic entry was found. It does not "
            "mean a regulatory criterion failed. Reopen this view after running validation "
            "to inspect the latest findings."
        )

    def refresh_diagnostics(self) -> None:
        authority = self.authority_filter.currentText()
        version = self.version_filter.currentText()
        severity = self.severity_filter.currentText()
        self._visible_diagnostics = list(self.database.search_diagnostics(
            authority=None if authority == "All authorities" else authority,
            ectd_version=None if version == "All versions" else version,
            severity=None if severity == "All severities" else severity,
            category=None if self.category_filter.currentText() == "All categories" else self.category_filter.currentText(),
            text=self.search_input.text().strip() or None,
        ))
        self.diagnostic_table.setRowCount(len(self._visible_diagnostics))
        for row, item in enumerate(self._visible_diagnostics):
            scope = ", ".join(item.authorities) + " | " + ", ".join(item.ectd_versions)
            values = (item.code, item.title, item.severity.upper(), item.category, scope)
            for column, value in enumerate(values):
                self.diagnostic_table.setItem(row, column, QTableWidgetItem(value))
        self.diagnostic_details.clear()
        if self._visible_diagnostics:
            self.diagnostic_table.selectRow(0)
        else:
            self.diagnostic_details.setPlainText("No diagnostics match the selected filters.")

    def show_selected_diagnostic(self) -> None:
        row = self.diagnostic_table.currentRow()
        if row < 0 or row >= len(self._visible_diagnostics):
            return
        item = self._visible_diagnostics[row]
        self.diagnostic_details.setPlainText(
            f"{item.code} | {item.title}\n"
            f"Severity: {item.severity.upper()} | Status: {item.status}\n"
            f"Category: {item.category}\n"
            f"Authority scope: {', '.join(item.authorities)}\n"
            f"eCTD versions: {', '.join(item.ectd_versions)}\n"
            f"Detection stage: {item.detection_stage}\n\n"
            f"Description\n{item.description}\n\n"
            f"Recommended operator actions\n"
            + "\n".join(f"• {step}" for step in item.remediation)
            + "\n\nSource references\n"
            + "\n".join(item.source_references)
            + "\n\nImplementation references\n"
            + "\n".join(item.implementation_refs)
        )

    def refresh_rules(self) -> None:
        self._visible_rules = list(self.database.regulatory_rules)
        self.rule_table.setRowCount(len(self._visible_rules))
        for row, item in enumerate(self._visible_rules):
            values = (
                item.rule_id, item.authority, item.ectd_version,
                item.severity.upper(), item.implementation_status,
            )
            for column, value in enumerate(values):
                self.rule_table.setItem(row, column, QTableWidgetItem(value))
        if self._visible_rules:
            self.rule_table.selectRow(0)

    def show_selected_rule(self) -> None:
        row = self.rule_table.currentRow()
        if row < 0 or row >= len(self._visible_rules):
            return
        item = self._visible_rules[row]
        effective = item.effective_date or "Not specified"
        self.rule_details.setPlainText(
            f"{item.rule_id} | {item.title}\n"
            f"Authority: {item.authority} | eCTD: {item.ectd_version}\n"
            f"Severity: {item.severity.upper()} | Effective date: {effective}\n"
            f"Implementation status: {item.implementation_status}\n\n"
            f"Interpretation boundary\n{item.interpretation_boundary}\n\n"
            f"Source references\n" + "\n".join(item.source_references)
        )
