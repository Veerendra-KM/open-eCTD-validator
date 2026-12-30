"""Desktop workspace for parsing and analysing ICH eCTD v4.0 messages."""
from __future__ import annotations

import json
from dataclasses import asdict
from pathlib import Path

from PySide6.QtWidgets import (
    QAbstractItemView, QComboBox, QDialog, QFileDialog, QFormLayout,
    QHBoxLayout, QHeaderView, QLabel, QLineEdit, QMessageBox,
    QPlainTextEdit, QPushButton, QTableWidget, QTableWidgetItem, QVBoxLayout,
)

from .resources import default_profile_directory
from .v4.application_history import (
    HISTORY_CONTRACT_VERSION,
    V4JsonlSnapshotStore,
    build_application_history,
    compare_application_snapshots,
    snapshot_message,
)
from .v4.history_admission import (
    V4HistoryAdmissionStore, admit_verified_history_snapshot,
    verify_history_snapshot_source,
)
from .v4.history_admission import build_source_verified_application_history
from .validator import validate_fda_v4_criterion_559
from .v4.history_context import (
    V4AdmittedHistoryItem, build_admitted_history_context,
    evaluate_v4_scoped_admitted_history,
)
from .v4.history_review import (
    V4HistoryReviewDecisionStore,
    create_review_decision,
)
from .v4.controlled_vocabulary import V4VocabularyRegistry, import_genericode
from .v4.ich_cv_package import load_ich_cv_package
from .v4.lifecycle import (
    analyze_v4_lifecycle,
    analyze_v4_relationships,
)
from .v4.message_parser import parse_v4_message, validate_and_parse_v4_message
from .v4.regional_history_profiles import (
    BUILTIN_V4_REGIONAL_HISTORY_PROFILES,
    build_v4_registered_history_scope,
    resolve_v4_regional_history_profile,
)
from .v4.regional_history_scope import evaluate_v4_regional_history_scope
from .v4.history_discovery import V4DossierDiscovery, discover_v4_message_paths
from .v4.schema import inspect_schema_package
from .v4.vocabulary_mapping import (
    load_v4_vocabulary_field_mappings,
    validate_v4_message_vocabularies,
)


class V4MessageIntelligenceDialog(QDialog):
    """Schema-gated message parsing, relationship analysis and lifecycle review."""

    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self.setWindowTitle("eCTD v4.0 Message Intelligence")
        self.resize(980, 760)
        self.package_root: Path | None = None
        self.message_paths: list[Path] = []
        self.cv_path: Path | None = None
        self.cv_package_path: Path | None = None
        self.mapping_path = (
            default_profile_directory() / "ectd_v4_0_vocabulary_field_mappings.yaml"
        )
        self.vocabulary_registry = V4VocabularyRegistry()
        self._last_history_snapshots = ()
        self._last_validated_messages = ()
        self._explicit_history_messages: dict[tuple[str, int | None, str], object] = {}
        self._last_history_review_records = []
        self._loaded_history_store_path: Path | None = None
        self._loaded_history_store_snapshots = ()
        self._history_comparison_rows: list[dict] = []
        self._review_decision_log_path: Path | None = None
        self._loaded_review_decisions = ()
        self._admission_ledger_path: Path | None = None
        self._loaded_admission_records = ()
        self.discovery_result: V4DossierDiscovery | None = None

        layout = QVBoxLayout(self)
        form = QFormLayout()
        self.package_label = QLabel("ICH schema package: not selected")
        self.schema_picker = QComboBox()
        self.version_input = QLineEdit("1.7")
        self.message_label = QLabel("No message XML files selected")
        self.mapping_label = QLabel(str(self.mapping_path) if self.mapping_path.is_file() else "Mapping YAML: not selected")
        self.cv_label = QLabel("Genericode file: not selected")
        self.cv_package_label = QLabel("ICH CV package ZIP: not selected")
        self.cv_id = QLineEdit("ich-context-of-use")
        self.cv_version = QLineEdit("6")
        self.cv_code_column = QLineEdit("code")
        self.cv_label_column = QLineEdit("description")
        self.cv_code_column.setPlaceholderText("Exact code ColumnRef from Genericode")
        self.cv_label_column.setPlaceholderText("Optional label ColumnRef")
        form.addRow("Official ICH package version", self.version_input)
        form.addRow("Schema package", self.package_label)
        form.addRow("Entry-point XSD", self.schema_picker)
        form.addRow("Message XML files", self.message_label)
        form.addRow("Vocabulary field mapping", self.mapping_label)
        form.addRow("ICH CV package ZIP (recommended)", self.cv_package_label)
        form.addRow("Genericode source (manual import)", self.cv_label)
        form.addRow("Vocabulary ID / version", self._pair(self.cv_id, self.cv_version))
        form.addRow("Code ColumnRef", self.cv_code_column)
        form.addRow("Label ColumnRef", self.cv_label_column)
        layout.addLayout(form)

        regional_form = QFormLayout()
        self.regional_profile_picker = QComboBox()
        self.regional_profile_picker.addItem("Select a reviewed regional profile…", None)
        for regional_profile in BUILTIN_V4_REGIONAL_HISTORY_PROFILES.all_profiles():
            self.regional_profile_picker.addItem(
                f"{regional_profile.authority} | {regional_profile.profile_id}",
                regional_profile.profile_id,
            )
        self.regional_population_attestation = QLineEdit()
        self.regional_population_attestation.setPlaceholderText(
            "Attest that every supplied message belongs to this exact profile population"
        )
        self.regional_profile_summary = QLabel(
            "No regional profile selected. History-dependent evaluation remains unavailable."
        )
        self.regional_profile_summary.setWordWrap(True)
        regional_form.addRow("Regional history profile", self.regional_profile_picker)
        regional_form.addRow("Population attestation", self.regional_population_attestation)
        self.history_completeness_attestation = QLineEdit()
        self.history_completeness_attestation.setPlaceholderText(
            "Separately attest that the selected admitted set is complete for this application"
        )
        regional_form.addRow("History completeness attestation", self.history_completeness_attestation)
        regional_form.addRow("Profile scope and gate", self.regional_profile_summary)
        layout.addLayout(regional_form)
        self.regional_profile_picker.currentIndexChanged.connect(
            self._update_regional_profile_summary
        )
        self.regional_population_attestation.textChanged.connect(
            self._update_regional_profile_summary
        )
        self._update_regional_profile_summary()

        actions = QHBoxLayout()
        choose_package = QPushButton("Choose schema package")
        choose_package.clicked.connect(self._choose_package)
        choose_messages = QPushButton("Choose message XML files")
        choose_messages.clicked.connect(self._choose_messages)
        choose_mapping = QPushButton("Choose field mapping YAML")
        choose_mapping.clicked.connect(self._choose_mapping)
        choose_cv_package = QPushButton("Choose ICH CV package ZIP")
        choose_cv_package.clicked.connect(self._choose_cv_package)
        choose_cv = QPushButton("Choose single Genericode")
        choose_cv.clicked.connect(self._choose_cv)
        import_cv = QPushButton("Import single vocabulary")
        import_cv.clicked.connect(self._import_cv)
        for button in (choose_package, choose_messages, choose_mapping, choose_cv_package, choose_cv, import_cv):
            actions.addWidget(button)
        layout.addLayout(actions)

        history_actions = QHBoxLayout()
        discover_button = QPushButton("Discover messages in dossier folder…")
        discover_button.clicked.connect(self._discover_dossier)
        load_store_button = QPushButton("Load saved JSONL history store…")
        load_store_button.clicked.connect(self._load_history_store)
        history_actions.addWidget(discover_button)
        history_actions.addWidget(load_store_button)
        layout.addLayout(history_actions)

        run_button = QPushButton("Validate, parse and analyse selected messages")
        run_button.clicked.connect(self._run_analysis)
        layout.addWidget(run_button)
        evaluate_history_button = QPushButton("Evaluate admitted history…")
        evaluate_history_button.clicked.connect(self._evaluate_admitted_history)
        layout.addWidget(evaluate_history_button)
        save_history_button = QPushButton("Save application-history snapshots to JSONL…")
        save_history_button.clicked.connect(self._save_history_snapshots)
        layout.addWidget(save_history_button)

        layout.addWidget(QLabel("Application history review"))
        self.history_table = QTableWidget(0, 6)
        self.history_table.setHorizontalHeaderLabels([
            "Application ID", "Sequence review", "Sequences", "Snapshots", "Issues", "Store comparison",
        ])
        self.history_table.setSelectionBehavior(QAbstractItemView.SelectRows)
        self.history_table.setSelectionMode(QAbstractItemView.SingleSelection)
        self.history_table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeToContents)
        self.history_table.horizontalHeader().setStretchLastSection(True)
        self.history_table.setMaximumHeight(150)
        self.history_table.itemSelectionChanged.connect(self._show_selected_history_details)
        layout.addWidget(self.history_table)

        self.history_issue_details = QPlainTextEdit()
        self.history_issue_details.setReadOnly(True)
        self.history_issue_details.setMaximumHeight(120)
        self.history_issue_details.setPlaceholderText(
            "Select an application row to inspect sequence-history issues and limitations."
        )
        layout.addWidget(self.history_issue_details)

        layout.addWidget(QLabel("Snapshot-level comparison and reviewer decision log"))
        self.history_comparison_table = QTableWidget(0, 7)
        self.history_comparison_table.setHorizontalHeaderLabels([
            "Application", "Sequence", "Message ID", "Comparison",
            "Discovered SHA-256", "Stored SHA-256", "Evidence status",
        ])
        self.history_comparison_table.setSelectionBehavior(QAbstractItemView.SelectRows)
        self.history_comparison_table.setSelectionMode(QAbstractItemView.SingleSelection)
        self.history_comparison_table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeToContents)
        self.history_comparison_table.horizontalHeader().setStretchLastSection(True)
        self.history_comparison_table.setMaximumHeight(170)
        self.history_comparison_table.itemSelectionChanged.connect(self._show_selected_comparison_details)
        layout.addWidget(self.history_comparison_table)

        self.history_comparison_details = QPlainTextEdit()
        self.history_comparison_details.setReadOnly(True)
        self.history_comparison_details.setMaximumHeight(170)
        self.history_comparison_details.setPlaceholderText(
            "Select a comparison row to inspect both immutable snapshot versions."
        )
        layout.addWidget(self.history_comparison_details)

        review_form = QFormLayout()
        self.review_reviewer = QLineEdit()
        self.review_reviewer.setPlaceholderText("Reviewer name or controlled reviewer ID")
        self.review_decision = QComboBox()
        self.review_decision.addItem("Prefer discovered version (review record only)", "prefer_discovered")
        self.review_decision.addItem("Retain stored version (review record only)", "retain_stored")
        self.review_decision.addItem("Defer / unresolved", "defer_unresolved")
        self.review_rationale = QPlainTextEdit()
        self.review_rationale.setPlaceholderText(
            "Explain the evidence reviewed and why this decision was selected."
        )
        self.review_rationale.setMaximumHeight(65)
        review_form.addRow("Reviewer", self.review_reviewer)
        review_form.addRow("Decision", self.review_decision)
        review_form.addRow("Rationale (required)", self.review_rationale)
        layout.addLayout(review_form)

        review_actions = QHBoxLayout()
        load_decision_log = QPushButton("Load reviewer decision log…")
        load_decision_log.clicked.connect(self._load_review_decision_log)
        record_decision = QPushButton("Record reviewer decision…")
        record_decision.clicked.connect(self._record_history_review_decision)
        load_admission_ledger = QPushButton("Load admission evidence ledger…")
        load_admission_ledger.clicked.connect(self._load_history_admission_ledger)
        verify_admit = QPushButton("Revalidate and record admission…")
        verify_admit.clicked.connect(self._verify_and_admit_history_snapshot)
        review_actions.addWidget(load_decision_log)
        review_actions.addWidget(record_decision)
        review_actions.addWidget(load_admission_ledger)
        review_actions.addWidget(verify_admit)
        layout.addLayout(review_actions)

        self.output = QPlainTextEdit()
        self.output.setReadOnly(True)
        layout.addWidget(self.output)
        close_button = QPushButton("Close")
        close_button.clicked.connect(self.accept)
        layout.addWidget(close_button)

    def _regional_history_profile_payload(self) -> dict:
        """Return the selected registry record and conservative scope decision."""
        profile_id = self.regional_profile_picker.currentData()
        if not profile_id:
            return {
                "profile_selected": False,
                "profile_id": None,
                "scope_gate": {
                    "permitted": False,
                    "status": "blocked_profile_not_selected",
                    "reason": "Select an exact reviewed regional profile before history evaluation.",
                },
                "history_evaluation": "not_executed",
            }
        profile = resolve_v4_regional_history_profile(profile_id)
        scope = build_v4_registered_history_scope(
            profile_id,
            operator_attestation=self.regional_population_attestation.text(),
        )
        decision = evaluate_v4_regional_history_scope(scope)
        return {
            "profile_selected": profile is not None,
            "profile_id": profile_id,
            "authority": profile.authority if profile else None,
            "procedure_scope": profile.procedure_scope if profile else None,
            "population": profile.population.value if profile else "unknown",
            "source": ({
                "title": profile.source_title,
                "version": profile.source_version,
                "url": profile.source_url,
                "reviewed_on": profile.source_reviewed_on,
                "review_status": profile.review_status,
            } if profile else None),
            "scope_gate": {
                "permitted": decision.permitted,
                "status": decision.status,
                "reason": decision.reason,
            },
            "history_evaluation": (
                "not_executed: this panel records regional applicability only; "
                "admitted-history evidence and completeness gates remain separate"
            ),
        }

    def _update_regional_profile_summary(self, *_args) -> None:
        payload = self._regional_history_profile_payload()
        gate = payload["scope_gate"]
        if not payload["profile_selected"]:
            summary = gate["reason"]
        else:
            source = payload["source"]
            summary = (
                f"{payload['authority']} | {payload['procedure_scope']}\n"
                f"Source: {source['title']} {source['version']} "
                f"(reviewed {source['reviewed_on']})\n"
                f"Scope gate: {gate['status']}\n{gate['reason']}\n"
                "This is not proof of message origin or dossier completeness."
            )
        self.regional_profile_summary.setText(summary)

    @staticmethod
    def _pair(left: QLineEdit, right: QLineEdit):
        from PySide6.QtWidgets import QWidget, QHBoxLayout
        widget = QWidget()
        row = QHBoxLayout(widget)
        row.setContentsMargins(0, 0, 0, 0)
        row.addWidget(left)
        row.addWidget(right)
        return widget

    def _choose_package(self) -> None:
        folder = QFileDialog.getExistingDirectory(self, "Select extracted ICH v4.0 schema package")
        if not folder:
            return
        try:
            package = inspect_schema_package(folder)
        except (OSError, ValueError) as exc:
            QMessageBox.critical(self, "Invalid schema package", str(exc))
            return
        self.package_root = package.root
        self.package_label.setText(str(package.root))
        self.schema_picker.clear()
        for schema in package.xsd_files:
            self.schema_picker.addItem(str(schema.relative_to(package.root)), str(schema))
        self.output.setPlainText(
            f"Package inspected. XSD files: {len(package.xsd_files)}\n"
            f"Inventory SHA-256: {package.package_sha256}\n"
            "Choose the exact message entry-point XSD from the official package."
        )

    def _choose_messages(self) -> None:
        filenames, _ = QFileDialog.getOpenFileNames(
            self, "Select v4.0 submissionunit.xml message(s)", "",
            "XML files (*.xml);;All files (*)",
        )
        if filenames:
            self.discovery_result = None
            self.message_paths = [Path(value) for value in filenames]
            self.message_label.setText(f"{len(self.message_paths)} XML file(s) selected")

    def _discover_dossier(self) -> None:
        if self.package_root is None or not self.schema_picker.currentData():
            QMessageBox.information(
                self, "Schema package required",
                "Select the official ICH v4.0 schema package and message entry-point XSD before discovery.",
            )
            return
        folder = QFileDialog.getExistingDirectory(self, "Select the read-only eCTD v4.0 dossier root")
        if not folder:
            return
        try:
            self.discovery_result = discover_v4_message_paths(folder)
        except (OSError, ValueError) as exc:
            QMessageBox.critical(self, "Dossier discovery failed", str(exc))
            return

        self.message_paths = list(self.discovery_result.candidate_paths)
        self.message_label.setText(
            f"{len(self.message_paths)} candidate message(s) discovered under "
            f"{self.discovery_result.root}"
        )
        if not self.message_paths:
            self._last_history_snapshots = ()
            self._last_history_review_records = []
            self._refresh_history_store_comparison()
            discovery_summary = {
                "root": str(self.discovery_result.root),
                "inspected_xml_files": self.discovery_result.inspected_xml_files,
                "candidate_message_files": 0,
                "skipped_non_message_xml": self.discovery_result.skipped_non_message_xml,
                "scan_limit_reached": self.discovery_result.scan_limit_reached,
                "issues": [{
                    "path": issue.path,
                    "code": issue.code,
                    "message": issue.message,
                } for issue in self.discovery_result.issues],
            }
            self.output.setPlainText(json.dumps({
                "validated_message_count": 0,
                "dossier_discovery": discovery_summary,
                "history_store_loaded_snapshot_count": len(self._loaded_history_store_snapshots),
                "note": "No candidates were validated. The source dossier was not modified.",
            }, indent=2, ensure_ascii=False))
            QMessageBox.warning(
                self, "No v4.0 message candidates",
                f"No XML file containing exactly one Submission Unit was discovered. "
                f"Inspected {self.discovery_result.inspected_xml_files} XML file(s); "
                f"{len(self.discovery_result.issues)} scan issue(s) recorded. "
                "The source dossier was not modified.",
            )
            return
        self._run_analysis()

    def _load_history_store(self) -> None:
        filename, _ = QFileDialog.getOpenFileName(
            self, "Select an existing v4.0 JSONL history store", "",
            "JSON Lines (*.jsonl);;All files (*)",
        )
        if not filename:
            return
        path = Path(filename).expanduser().resolve()
        try:
            snapshots = V4JsonlSnapshotStore(path).read_all()
        except (OSError, ValueError) as exc:
            QMessageBox.critical(self, "History store rejected", str(exc))
            return
        self._loaded_history_store_path = path
        self._loaded_history_store_snapshots = snapshots
        self._refresh_history_store_comparison()
        QMessageBox.information(
            self, "History store loaded",
            f"Loaded and integrity-checked {len(snapshots)} snapshot(s). "
            "Stored-only snapshots are shown for review and are not added to evaluator input.",
        )

    def _refresh_history_store_comparison(self) -> None:
        records = [dict(record) for record in self._last_history_review_records]
        if self._loaded_history_store_path is None:
            self._populate_history_review(records)
            self._populate_history_comparison_rows()
            return

        comparisons = compare_application_snapshots(
            self._last_history_snapshots,
            self._loaded_history_store_snapshots,
        )
        comparison_by_application = {
            item.application_id: item for item in comparisons
        }
        known_applications = {record.get("application_id") for record in records}
        for comparison in comparisons:
            if comparison.application_id not in known_applications:
                records.append({
                    "application_id": comparison.application_id,
                    "contract_version": HISTORY_CONTRACT_VERSION,
                    "complete": False,
                    "sequence_numbers": [],
                    "snapshots": [],
                    "issues": [],
                    "stored_only_application": True,
                })

        for record in records:
            comparison = comparison_by_application.get(record.get("application_id"))
            if comparison is None:
                record["store_matched_count"] = 0
                record["store_issues"] = []
                record["store_status"] = "No stored records"
                continue
            store_issues = [{
                "code": issue.code,
                "severity": issue.severity,
                "message": issue.message,
                "sequence_number": issue.sequence_number,
            } for issue in comparison.issues]
            record["store_matched_count"] = comparison.matched_count
            record["store_issues"] = store_issues
            record["store_status"] = (
                f"{comparison.matched_count} matched; {len(store_issues)} difference(s)"
            )
        self._populate_history_review(records)
        self._populate_history_comparison_rows()

        # Keep the visible JSON report synchronized when a store is loaded
        # after the last analysis run.
        try:
            report = json.loads(self.output.toPlainText())
        except (TypeError, json.JSONDecodeError):
            return
        if not isinstance(report, dict) or "implementation_guide_version" not in report:
            return
        report["application_histories"] = self._history_review_records
        report["history_store_comparison"] = ({
            "path": str(self._loaded_history_store_path),
            "loaded_snapshot_count": len(self._loaded_history_store_snapshots),
            "note": "Stored-only snapshots are comparison evidence and are not added to evaluator input.",
            "applications": self._history_review_records,
        } if self._loaded_history_store_path is not None else None)
        self.output.setPlainText(json.dumps(report, indent=2, ensure_ascii=False))


    @staticmethod
    def _snapshot_review_payload(snapshot) -> dict | None:
        if snapshot is None:
            return None
        return {
            "application_id": snapshot.application_id,
            "sequence_number": snapshot.sequence_number,
            "submission_unit_id": snapshot.submission_unit_id,
            "message_id": snapshot.message_id,
            "source_name": snapshot.provenance.source_name,
            "source_sha256": snapshot.provenance.source_sha256,
            "normalized_sha256": snapshot.provenance.normalized_sha256,
            "implementation_guide_version": snapshot.provenance.implementation_guide_version,
            "contract_version": snapshot.provenance.contract_version,
            "normalized_payload": json.loads(snapshot.normalized_payload),
        }

    def _populate_history_comparison_rows(self) -> None:
        self._history_comparison_rows = []
        self.history_comparison_table.setRowCount(0)
        self.history_comparison_details.clear()
        if self._loaded_history_store_path is None:
            self.history_comparison_details.setPlainText(
                "Load a saved JSONL history store to compare discovered and stored snapshot versions."
            )
            return
        discovered = {
            (item.application_id, item.sequence_number, item.message_id): item
            for item in self._last_history_snapshots
        }
        stored = {
            (item.application_id, item.sequence_number, item.message_id): item
            for item in self._loaded_history_store_snapshots
        }
        rows = []
        for identity in sorted(set(discovered) | set(stored), key=lambda item: (
            item[0], item[1] is None, item[1] if item[1] is not None else 0, item[2],
        )):
            current = discovered.get(identity)
            prior = stored.get(identity)
            if current is None:
                status = "Stored only"
            elif prior is None:
                status = "Discovered only"
            elif current == prior:
                status = "Matched"
            else:
                status = "Conflict"
            rows.append({
                "application_id": identity[0],
                "sequence_number": identity[1],
                "message_id": identity[2],
                "submission_unit_id": (
                    current.submission_unit_id if current is not None
                    else prior.submission_unit_id
                ),
                "status": status,
                "discovered": current,
                "stored": prior,
            })
        self._history_comparison_rows = rows
        self.history_comparison_table.setRowCount(0)
        self.history_comparison_details.clear()
        for record in rows:
            row = self.history_comparison_table.rowCount()
            self.history_comparison_table.insertRow(row)
            values = (
                record["application_id"],
                str(record["sequence_number"]) if record["sequence_number"] is not None else "Unknown",
                record["message_id"],
                record["status"],
                record["discovered"].provenance.normalized_sha256[:16] if record["discovered"] else "—",
                record["stored"].provenance.normalized_sha256[:16] if record["stored"] else "—",
                self._admission_status_for_row(record),
            )
            for column, value in enumerate(values):
                self.history_comparison_table.setItem(row, column, QTableWidgetItem(value))
        self.history_comparison_table.resizeColumnsToContents()
        if rows:
            self.history_comparison_table.selectRow(0)
        else:
            self.history_comparison_details.setPlainText(
                "No discovered-versus-stored differences are available. Load a history store and run analysis."
            )

    def _show_selected_comparison_details(self) -> None:
        selected = self.history_comparison_table.selectionModel().selectedRows()
        if not selected:
            return
        row = selected[0].row()
        if row >= len(self._history_comparison_rows):
            return
        record = self._history_comparison_rows[row]
        discovered = self._snapshot_review_payload(record["discovered"])
        stored = self._snapshot_review_payload(record["stored"])
        self.history_comparison_details.setPlainText(json.dumps({
            "comparison": record["status"],
            "identity": {
                "application_id": record["application_id"],
                "sequence_number": record["sequence_number"],
                "submission_unit_id": record["submission_unit_id"],
                "message_id": record["message_id"],
            },
            "discovered_version": discovered,
            "stored_version": stored,
            "review_boundary": (
                "A reviewer decision records a preference for subsequent human review only. "
                "It does not edit either snapshot, overwrite the store, or authorize evaluator input."
            ),
        }, indent=2, ensure_ascii=False))

    def _load_review_decision_log(self) -> None:
        filename, _ = QFileDialog.getOpenFileName(
            self, "Load append-only reviewer decision log", "",
            "JSON Lines (*.jsonl);;All files (*)",
        )
        if not filename:
            return
        path = Path(filename).expanduser().resolve()
        try:
            decisions = V4HistoryReviewDecisionStore(path).read_all()
        except (OSError, ValueError) as exc:
            QMessageBox.critical(self, "Reviewer decision log rejected", str(exc))
            return
        self._review_decision_log_path = path
        self._loaded_review_decisions = decisions
        QMessageBox.information(
            self, "Reviewer decision log verified",
            f"Verified {len(decisions)} append-only decision record(s). "
            "The audit log is separate from the snapshot store and does not alter evaluator input.",
        )

    def _record_history_review_decision(self) -> None:
        selected = self.history_comparison_table.selectionModel().selectedRows()
        if not selected:
            QMessageBox.information(
                self, "Select a comparison first",
                "Select a discovered-versus-stored comparison row before recording a decision.",
            )
            return
        row = selected[0].row()
        if row >= len(self._history_comparison_rows):
            return
        record = self._history_comparison_rows[row]
        reviewer = self.review_reviewer.text().strip()
        rationale = self.review_rationale.toPlainText().strip()
        decision_kind = self.review_decision.currentData()
        if not reviewer or not rationale:
            QMessageBox.warning(
                self, "Reviewer and rationale required",
                "Enter the reviewer identity and a written rationale before recording the decision.",
            )
            return
        if decision_kind == "retain_stored" and record["stored"] is None:
            QMessageBox.warning(
                self, "No stored version",
                "This comparison has no stored snapshot to retain. Choose another decision.",
            )
            return
        if decision_kind == "prefer_discovered" and record["discovered"] is None:
            QMessageBox.warning(
                self, "No discovered version",
                "This comparison has no discovered snapshot to prefer. Choose another decision.",
            )
            return

        if self._review_decision_log_path is None:
            filename, _ = QFileDialog.getSaveFileName(
                self, "Choose a separate reviewer decision JSONL log", "",
                "JSON Lines (*.jsonl);;All files (*)",
            )
            if not filename:
                return
            path = Path(filename).expanduser().resolve()
            if path.suffix.lower() != ".jsonl":
                path = path.with_suffix(".jsonl")
            self._review_decision_log_path = path
        path = self._review_decision_log_path

        if self._loaded_history_store_path is not None and path == self._loaded_history_store_path:
            QMessageBox.warning(
                self, "Separate audit log required",
                "Reviewer decisions must be stored in a separate file from the snapshot history store.",
            )
            return
        source_roots = set()
        if self.discovery_result is not None:
            source_roots.add(self.discovery_result.root.expanduser().resolve())
        for message_path in self.message_paths:
            resolved = message_path.expanduser().resolve()
            source_roots.add(
                resolved.parent.parent if resolved.parent.name.isdigit() else resolved.parent
            )
        for root in source_roots:
            try:
                path.relative_to(root)
            except ValueError:
                continue
            QMessageBox.warning(
                self, "Choose an external audit-log location",
                "The reviewer decision log cannot be written inside a source dossier. "
                "Choose a separate workspace or application-data folder.",
            )
            return

        try:
            store = V4HistoryReviewDecisionStore(path)
            existing = store.read_all()
            decision = create_review_decision(
                reviewer=reviewer,
                rationale=rationale,
                decision=decision_kind,
                application_id=record["application_id"],
                sequence_number=record["sequence_number"],
                message_id=record["message_id"],
                submission_unit_id=record["submission_unit_id"],
                discovered=record["discovered"],
                stored=record["stored"],
                previous_record_sha256=(
                    existing[-1].decision_sha256 if existing else None
                ),
            )
            store.append(decision)
            self._loaded_review_decisions = store.read_all()
        except (OSError, ValueError) as exc:
            QMessageBox.critical(self, "Reviewer decision not recorded", str(exc))
            return

        QMessageBox.information(
            self, "Reviewer decision recorded",
            f"Decision {decision.decision_id} appended to:\n{path}\n"
            f"Audit records: {len(self._loaded_review_decisions)}\n"
            "Neither snapshot was changed, and this decision does not authorize evaluator input.",
        )
        self.output.setPlainText(json.dumps({
            "review_decision_log": str(path),
            "verified_decision_count": len(self._loaded_review_decisions),
            "latest_decision": {
                "decision_id": decision.decision_id,
                "recorded_at": decision.recorded_at,
                "reviewer": decision.reviewer,
                "decision": decision.decision,
                "application_id": decision.application_id,
                "sequence_number": decision.sequence_number,
                "message_id": decision.message_id,
                "discovered_normalized_sha256": decision.discovered_normalized_sha256,
                "stored_normalized_sha256": decision.stored_normalized_sha256,
                "decision_sha256": decision.decision_sha256,
            },
            "note": "Audit-only decision; snapshots remain immutable and no evaluator eligibility changes.",
        }, indent=2, ensure_ascii=False))

    def _admission_status_for_row(self, row: dict) -> str:
        hashes = {
            item.provenance.normalized_sha256
            for item in (row.get("discovered"), row.get("stored")) if item is not None
        }
        matching = [
            item for item in self._loaded_admission_records
            if item.get("admission", {}).get("snapshot_normalized_sha256") in hashes
        ]
        if not matching:
            return "Not verified"
        latest = matching[-1].get("admission", {})
        verification = latest.get("verification", {})
        if latest.get("admitted"):
            return "Admitted"
        if verification.get("status") == "verified":
            return "Verified, not admitted"
        return f"Not verified: {verification.get('status', 'unknown')}"

    def _load_history_admission_ledger(self) -> None:
        filename, _ = QFileDialog.getOpenFileName(
            self, "Load v4.0 history admission evidence ledger", "",
            "JSON Lines (*.jsonl);;All files (*)",
        )
        if not filename:
            return
        path = Path(filename).expanduser().resolve()
        try:
            records = V4HistoryAdmissionStore(path).read_all()
        except (OSError, ValueError) as exc:
            QMessageBox.critical(self, "Admission ledger rejected", str(exc))
            return
        self._admission_ledger_path = path
        self._loaded_admission_records = records
        self._populate_history_comparison_rows()
        QMessageBox.information(
            self, "Admission ledger verified",
            f"Loaded and integrity-checked {len(records)} evidence record(s). "
            "The ledger does not change evaluator input.",
        )

    def _verify_and_admit_history_snapshot(self) -> None:
        selected = self.history_comparison_table.selectionModel().selectedRows()
        if not selected:
            QMessageBox.information(
                self, "Select a comparison first",
                "Select the discovered-versus-stored row whose reviewer decision should be revalidated.",
            )
            return
        if self.package_root is None or not self.schema_picker.currentData():
            QMessageBox.warning(
                self, "Official schema required",
                "Select the official ICH schema package and exact message entry-point XSD first.",
            )
            return
        row_index = selected[0].row()
        if row_index >= len(self._history_comparison_rows):
            return
        row = self._history_comparison_rows[row_index]
        matching_decisions = [
            item for item in self._loaded_review_decisions
            if item.application_id == row["application_id"]
            and item.sequence_number == row["sequence_number"]
            and item.message_id == row["message_id"]
            and item.submission_unit_id == row["submission_unit_id"]
        ]
        if not matching_decisions:
            QMessageBox.warning(
                self, "Reviewer decision required",
                "Load or record a reviewer decision for this exact snapshot identity before admission.",
            )
            return
        decision = matching_decisions[-1]
        if decision.decision == "prefer_discovered":
            snapshot = row["discovered"]
        elif decision.decision == "retain_stored":
            snapshot = row["stored"]
        else:
            QMessageBox.information(
                self, "Decision deferred",
                "The latest reviewer decision is deferred. No snapshot can be admitted.",
            )
            return
        if snapshot is None:
            QMessageBox.warning(
                self, "Selected snapshot unavailable",
                "The snapshot selected by the reviewer decision is not present in this comparison.",
            )
            return

        suggested_root = str(self.discovery_result.root) if self.discovery_result is not None else ""
        dossier_root = QFileDialog.getExistingDirectory(
            self, "Select the source dossier root for read-only revalidation", suggested_root,
        )
        if not dossier_root:
            return
        source_file, _ = QFileDialog.getOpenFileName(
            self, "Select the exact original XML for this historical snapshot",
            dossier_root, "XML files (*.xml);;All files (*)",
        )
        if not source_file:
            return
        try:
            verification = verify_history_snapshot_source(
                snapshot, dossier_root=dossier_root,
                schema_file=self.schema_picker.currentData(),
                schema_package_root=self.package_root,
                source_file=source_file,
            )
            admission = admit_verified_history_snapshot(snapshot, verification, decision)
        except (OSError, ValueError) as exc:
            QMessageBox.critical(self, "History revalidation failed", str(exc))
            return

        if self._admission_ledger_path is None:
            filename, _ = QFileDialog.getSaveFileName(
                self, "Choose a separate admission evidence JSONL ledger", "",
                "JSON Lines (*.jsonl);;All files (*)",
            )
            if not filename:
                return
            ledger_path = Path(filename).expanduser().resolve()
            if ledger_path.suffix.lower() != ".jsonl":
                ledger_path = ledger_path.with_suffix(".jsonl")
            self._admission_ledger_path = ledger_path
        ledger_path = self._admission_ledger_path

        protected_paths = {
            path for path in (self._loaded_history_store_path, self._review_decision_log_path)
            if path is not None
        }
        if ledger_path in protected_paths:
            QMessageBox.warning(
                self, "Separate evidence ledger required",
                "Admission evidence must use a separate file from the snapshot store and reviewer decision log.",
            )
            return
        try:
            Path(ledger_path).relative_to(Path(dossier_root).expanduser().resolve())
        except ValueError:
            pass
        else:
            QMessageBox.warning(
                self, "External ledger location required",
                "The admission ledger cannot be written inside the source dossier.",
            )
            return

        try:
            store = V4HistoryAdmissionStore(ledger_path)
            store.append(admission)
            self._loaded_admission_records = store.read_all()
        except (OSError, ValueError) as exc:
            QMessageBox.critical(self, "Admission evidence not recorded", str(exc))
            return

        if admission.admitted and row["discovered"] is None and row["stored"] is not None:
            try:
                explicitly_selected_message = parse_v4_message(
                    verification.source_path,
                    implementation_guide_version=snapshot.provenance.implementation_guide_version,
                )
                if snapshot_message(explicitly_selected_message) != snapshot:
                    raise ValueError("Explicitly selected XML does not reproduce the admitted stored snapshot.")
                identity = (snapshot.application_id, snapshot.sequence_number, snapshot.message_id)
                self._explicit_history_messages[identity] = explicitly_selected_message
            except (OSError, ValueError) as exc:
                QMessageBox.critical(
                    self, "Historical snapshot not added",
                    f"The snapshot was admitted to the evidence ledger but could not be added to this session's evaluator candidates: {exc}",
                )
                return

        self._populate_history_comparison_rows()
        status = "ADMITTED" if admission.admitted else "NOT ADMITTED"
        QMessageBox.information(
            self, "Historical snapshot revalidation complete",
            f"Result: {status}\nVerification: {verification.status}\n"
            f"Evidence ledger: {ledger_path}\nReason: {admission.reason}\n"
            "No source XML, snapshot record, or evaluator input was modified.",
        )
        self.history_comparison_details.setPlainText(json.dumps({
            "status": status, "verification": asdict(verification),
            "admission": asdict(admission), "ledger": str(ledger_path),
        }, indent=2, ensure_ascii=False))


    def _evaluate_admitted_history(self) -> None:
        """Execute history rules only against the exact source-revalidated admitted set."""
        candidate_messages = list(self._last_validated_messages)
        candidate_by_identity = {
            (item.application_id, item.submission_unit.sequence_number, item.message_id): item
            for item in candidate_messages
        }
        candidate_conflicts: list[dict] = []
        for identity, explicit_message in self._explicit_history_messages.items():
            current = candidate_by_identity.get(identity)
            if current is None:
                candidate_messages.append(explicit_message)
                candidate_by_identity[identity] = explicit_message
            elif snapshot_message(current) != snapshot_message(explicit_message):
                candidate_conflicts.append({
                    "message_id": identity[2],
                    "reason": "The explicitly admitted stored snapshot conflicts with the currently loaded message for the same identity.",
                })
        if not candidate_messages:
            QMessageBox.information(
                self, "Validated messages required",
                "Run standard schema-validated analysis or explicitly revalidate a stored-only snapshot first.",
            )
            return

        profile_payload = self._regional_history_profile_payload()
        if not profile_payload["profile_selected"] or not profile_payload["scope_gate"]["permitted"]:
            QMessageBox.warning(
                self, "Regional scope gate is closed",
                profile_payload["scope_gate"]["reason"],
            )
            return
        completeness = self.history_completeness_attestation.text().strip()
        if not completeness:
            QMessageBox.warning(
                self, "Completeness attestation required",
                "A separate operator completeness attestation is required. Individual admissions do not prove that no historical messages are missing.",
            )
            return
        if not self._loaded_admission_records:
            QMessageBox.warning(
                self, "Admission evidence required",
                "Load the integrity-checked admission evidence ledger before evaluating history.",
            )
            return
        if not self._loaded_review_decisions:
            QMessageBox.warning(
                self, "Reviewer decision log required",
                "Load the integrity-checked reviewer decision log as well as the admission ledger. Admission records must resolve to a validated reviewer decision.",
            )
            return
        if self.package_root is None or not self.schema_picker.currentData():
            QMessageBox.warning(
                self, "Official schema required",
                "Select the official ICH schema package and exact message entry-point XSD.",
            )
            return

        suggested_root = str(self.discovery_result.root) if self.discovery_result is not None else ""
        dossier_root = QFileDialog.getExistingDirectory(
            self, "Select dossier root for fresh source revalidation", suggested_root,
        )
        if not dossier_root:
            return

        try:
            grouped_items: dict[str, list[V4AdmittedHistoryItem]] = {}
            missing_evidence: list[str] = []
            rejected_evidence: list[dict] = list(candidate_conflicts)
            for message in candidate_messages:
                snapshot = snapshot_message(message)
                matching_records = []
                for record in self._loaded_admission_records:
                    admission_data = record.get("admission", {})
                    if (
                        admission_data.get("snapshot_normalized_sha256")
                        == snapshot.provenance.normalized_sha256
                        and admission_data.get("snapshot_source_sha256")
                        == snapshot.provenance.source_sha256
                        and admission_data.get("verification", {}).get("application_id")
                        == snapshot.application_id
                        and admission_data.get("verification", {}).get("sequence_number")
                        == snapshot.sequence_number
                        and admission_data.get("verification", {}).get("message_id")
                        == snapshot.message_id
                        and admission_data.get("verification", {}).get("submission_unit_id")
                        == snapshot.submission_unit_id
                    ):
                        matching_records.append(record)

                if not matching_records:
                    missing_evidence.append(
                        f"{snapshot.application_id} / {snapshot.sequence_number} / {snapshot.message_id}: no exact admission record"
                    )
                    continue

                # The last ledger entry for this exact snapshot is authoritative.
                admission_data = matching_records[-1]["admission"]
                decision_record = next((
                    item for item in self._loaded_review_decisions
                    if item.decision_id == admission_data.get("decision_id")
                ), None)
                if decision_record is None:
                    rejected_evidence.append({
                        "message_id": snapshot.message_id,
                        "reason": "Admission decision ID is absent from the integrity-checked reviewer decision log.",
                    })
                    continue
                selected_normalized_hash = (
                    decision_record.discovered_normalized_sha256
                    if decision_record.decision == "prefer_discovered"
                    else decision_record.stored_normalized_sha256
                    if decision_record.decision == "retain_stored"
                    else None
                )
                selected_source_hash = (
                    decision_record.discovered_source_sha256
                    if decision_record.decision == "prefer_discovered"
                    else decision_record.stored_source_sha256
                    if decision_record.decision == "retain_stored"
                    else None
                )
                if (
                    decision_record.application_id != snapshot.application_id
                    or decision_record.sequence_number != snapshot.sequence_number
                    or decision_record.message_id != snapshot.message_id
                    or decision_record.submission_unit_id != snapshot.submission_unit_id
                    or decision_record.decision != admission_data.get("decision")
                    or decision_record.reviewer != admission_data.get("reviewer")
                    or decision_record.rationale != admission_data.get("rationale")
                    or selected_normalized_hash != snapshot.provenance.normalized_sha256
                    or selected_source_hash != snapshot.provenance.source_sha256
                ):
                    rejected_evidence.append({
                        "message_id": snapshot.message_id,
                        "reason": "Admission does not match the exact identity, reviewer, rationale, decision and selected fingerprints in the verified reviewer decision log.",
                    })
                    continue
                if not admission_data.get("admitted"):
                    rejected_evidence.append({
                        "message_id": snapshot.message_id,
                        "reason": "Latest matching ledger record is not admitted.",
                    })
                    continue

                identity = (snapshot.application_id, snapshot.sequence_number, snapshot.message_id)
                explicit_source = (
                    message.source_xml
                    if identity in self._explicit_history_messages
                    else None
                )
                verification = verify_history_snapshot_source(
                    snapshot,
                    dossier_root=dossier_root,
                    schema_file=self.schema_picker.currentData(),
                    schema_package_root=self.package_root,
                    source_file=explicit_source,
                )
                if not verification.verified:
                    rejected_evidence.append({
                        "message_id": snapshot.message_id,
                        "reason": verification.status,
                        "errors": list(verification.errors),
                    })
                    continue

                reparsed = parse_v4_message(
                    verification.source_path,
                    implementation_guide_version=message.implementation_guide_version,
                )
                if snapshot_message(reparsed) != snapshot:
                    rejected_evidence.append({
                        "message_id": snapshot.message_id,
                        "reason": "Freshly parsed source no longer reproduces the selected snapshot.",
                    })
                    continue

                admission = admit_verified_history_snapshot(
                    snapshot, verification, decision_record
                )
                if not admission.admitted:
                    rejected_evidence.append({
                        "message_id": snapshot.message_id,
                        "reason": admission.reason,
                    })
                    continue
                grouped_items.setdefault(snapshot.application_id, []).append(
                    V4AdmittedHistoryItem(snapshot=snapshot, message=reparsed, admission=admission)
                )

            if missing_evidence or rejected_evidence:
                report = {
                    "status": "withheld",
                    "reason": "Every selected message must have an exact admitted record and pass fresh source/schema revalidation.",
                    "missing_evidence": missing_evidence,
                    "rejected_evidence": rejected_evidence,
                    "history_rules_executed": False,
                }
                self._write_history_evaluation_report(report)
                QMessageBox.warning(
                    self, "History evaluation withheld",
                    "One or more selected messages lack exact admitted evidence or failed fresh source revalidation. No history rules were executed.",
                )
                return

            scope = build_v4_registered_history_scope(
                profile_payload["profile_id"],
                operator_attestation=self.regional_population_attestation.text().strip(),
            )
            application_results = []
            for application_id, items in sorted(grouped_items.items()):
                context = build_admitted_history_context(
                    items,
                    application_id=application_id,
                    completeness_attestation=completeness,
                )
                result = evaluate_v4_scoped_admitted_history(context, scope)
                application_results.append({
                    "application_id": application_id,
                    "executed": result.executed,
                    "reason": result.reason,
                    "scope_gate": ({
                        "permitted": result.scope_decision.permitted,
                        "status": result.scope_decision.status,
                        "reason": result.scope_decision.reason,
                        "profile_id": result.scope_decision.profile_id,
                        "population": result.scope_decision.population.value,
                    } if result.scope_decision else None),
                    "evidence_ids": list(result.evidence_ids),
                    "findings": [{
                        "rule_id": finding.rule_id,
                        "severity": finding.severity,
                        "message": finding.message,
                        "context_of_use_id": finding.context_of_use_id,
                        "document_id": finding.document_id,
                    } for finding in result.findings],
                    "finding_evidence": [{
                        "rule_id": evidence.finding.rule_id,
                        "evidence_ids": list(evidence.evidence_ids),
                        "source_sha256s": list(evidence.source_sha256s),
                        "normalized_sha256s": list(evidence.normalized_sha256s),
                        "schema_package_sha256s": list(evidence.schema_package_sha256s),
                        "reviewer_ids": list(evidence.reviewer_ids),
                        "completeness_attestation": evidence.completeness_attestation,
                    } for evidence in result.finding_evidence],
                })

            fda_559_evaluation = {"status": "not_applicable"}
            selected_authority = str(profile_payload.get("authority") or "").strip().casefold()
            selected_profile_id = str(profile_payload.get("profile_id") or "").strip().upper()
            if "food and drug administration" in selected_authority or selected_profile_id.startswith("FDA-"):
                fda_559_applications = []
                for application_id, items in sorted(grouped_items.items()):
                    try:
                        admitted_history = build_source_verified_application_history(
                            [item.snapshot for item in items],
                            [item.admission for item in items],
                        )
                        outcome = validate_fda_v4_criterion_559(
                            dossier_root,
                            history=admitted_history,
                            messages=[item.message for item in items],
                        )
                        if hasattr(outcome, "status"):
                            fda_559_applications.append({
                                "application_id": application_id,
                                "status": outcome.status,
                                "detail": outcome.detail,
                                "findings": [],
                            })
                        else:
                            fda_559_applications.append({
                                "application_id": application_id,
                                "status": "executed",
                                "detail": None,
                                "findings": [{
                                    "rule_id": finding.rule_id,
                                    "severity": finding.severity,
                                    "message": finding.message,
                                    "path": finding.path,
                                } for finding in outcome],
                            })
                    except (OSError, ValueError, TypeError) as exc:
                        fda_559_applications.append({
                            "application_id": application_id,
                            "status": "not_evaluable",
                            "detail": f"Source-verified FDA history assembly failed safely: {exc}",
                            "findings": [],
                        })
                fda_559_evaluation = {
                    "status": (
                        "executed" if fda_559_applications
                        and all(item["status"] == "executed" for item in fda_559_applications)
                        else "withheld"
                    ),
                    "criterion": "US-eCTD4-559",
                    "applications": fda_559_applications,
                    "limitations": [
                        "Only the exact messages freshly source/schema-revalidated and admitted in this workbench session are supplied.",
                        "An operator completeness attestation does not independently prove that every authority-transmitted historical message is present.",
                        "Imported histories beginning after sequence 1 remain withheld unless an explicit baseline is supplied through a supported workflow.",
                    ],
                }

            report = {
                "status": (
                    "executed" if application_results and all(item["executed"] for item in application_results)
                    else "withheld"
                ),
                "profile_id": profile_payload["profile_id"],
                "selected_message_count": len(candidate_messages),
                "explicitly_included_stored_only_count": len(self._explicit_history_messages),
                "admitted_message_count": sum(len(items) for items in grouped_items.values()),
                "completeness_attestation": completeness,
                "applications": application_results,
                "fda_us_ectd4_559": fda_559_evaluation,
                "limitations": [
                    "The evaluator set consists of currently loaded schema-validated messages plus stored-only snapshots explicitly selected as original XML, freshly revalidated, reviewer-decided and admitted during this workbench session.",
                    "The operator completeness attestation is not independent proof that no historical submissions are missing; fresh source/schema revalidation confirms selected files, not omitted messages.",
                    "Two-way history remains blocked until sender/party mapping is independently verified.",
                    "The evaluator's existing history rule implementations remain subject to their individual regulatory applicability and fixture review.",
                ],
            }
            self._write_history_evaluation_report(report)
            QMessageBox.information(
                self, "Admitted history evaluation complete",
                f"Status: {report['status']}\n"
                f"Applications: {len(application_results)}\n"
                f"Messages freshly revalidated: {report['admitted_message_count']}",
            )
        except (OSError, ValueError, KeyError, TypeError) as exc:
            QMessageBox.critical(self, "History evaluation failed safely", str(exc))

    def _write_history_evaluation_report(self, evaluation: dict) -> None:
        try:
            report = json.loads(self.output.toPlainText())
            if not isinstance(report, dict):
                report = {}
        except (TypeError, json.JSONDecodeError):
            report = {}
        report["appendix2_history_evaluation"] = evaluation
        self.output.setPlainText(json.dumps(report, indent=2, ensure_ascii=False))

    def _choose_mapping(self) -> None:
        filename, _ = QFileDialog.getOpenFileName(
            self, "Select vocabulary field mapping YAML", "",
            "YAML files (*.yaml *.yml);;All files (*)",
        )
        if filename:
            self.mapping_path = Path(filename)
            self.mapping_label.setText(str(self.mapping_path))

    def _choose_cv_package(self) -> None:
        filename, _ = QFileDialog.getOpenFileName(
            self, "Select official ICH CV Package v1.0.3", "",
            "ZIP archives (*.zip);;All files (*)",
        )
        if not filename:
            return
        try:
            package = load_ich_cv_package(filename)
        except (OSError, ValueError) as exc:
            QMessageBox.critical(self, "ICH CV package import failed", str(exc))
            return
        self.cv_package_path = Path(filename)
        self.cv_package_label.setText(
            f"ICH CV v{package.package_version} / workbook v{package.workbook_version}; "
            f"{len(package.vocabularies)} code lists; SHA-256 {package.package_sha256[:16]}…"
        )
        self.output.setPlainText(json.dumps(package.manifest(), indent=2))

    def _choose_cv(self) -> None:
        filename, _ = QFileDialog.getOpenFileName(
            self, "Select local ICH Genericode CodeList", "",
            "Genericode XML (*.xml *.gc);;All files (*)",
        )
        if filename:
            self.cv_path = Path(filename)
            self.cv_label.setText(str(self.cv_path))

    def _import_cv(self) -> None:
        if self.cv_path is None:
            QMessageBox.information(self, "Genericode required", "Select a local Genericode file.")
            return
        try:
            vocabulary = import_genericode(
                self.cv_path,
                vocabulary_id=self.cv_id.text().strip(),
                version=self.cv_version.text().strip(),
                code_column_id=self.cv_code_column.text().strip(),
                label_column_id=self.cv_label_column.text().strip() or None,
            )
            self.vocabulary_registry.register(vocabulary)
        except (OSError, ValueError) as exc:
            QMessageBox.critical(self, "Vocabulary import failed", str(exc))
            return
        self.output.setPlainText(
            f"Imported {len(vocabulary.codes)} codes into {vocabulary.vocabulary_id} "
            f"version {vocabulary.version}.\nSource SHA-256: {vocabulary.source_sha256}"
        )

    def _populate_history_review(self, records: list[dict]) -> None:
        self._history_review_records = list(records)
        self.history_table.setRowCount(0)
        self.history_issue_details.clear()
        if not records:
            self.history_issue_details.setPlainText(
                "No validated application histories are available. Run the v4.0 analysis first."
            )
            return

        for record in records:
            row = self.history_table.rowCount()
            self.history_table.insertRow(row)
            sequences = record.get("sequence_numbers", [])
            issues = record.get("issues", [])
            values = (
                record.get("application_id", ""),
                "No detected issues" if record.get("complete") else "Issues detected",
                ", ".join(str(value) for value in sequences) if sequences else "No validated sequence numbers",
                str(len(record.get("snapshots", []))),
                str(len(issues)),
                record.get("store_status", "Not compared"),
            )
            for column, value in enumerate(values):
                self.history_table.setItem(row, column, QTableWidgetItem(value))

        self.history_table.resizeColumnsToContents()
        if self.history_table.rowCount():
            self.history_table.selectRow(0)

    def _show_selected_history_details(self) -> None:
        selected = self.history_table.selectionModel().selectedRows()
        if not selected:
            return
        row = selected[0].row()
        if row >= len(self._history_review_records):
            return
        record = self._history_review_records[row]
        lines = [
            f"Application: {record.get('application_id', '')}",
            f"History contract: {record.get('contract_version', '')}",
            f"Sequence numbers supplied: {record.get('sequence_numbers', [])}",
            f"Snapshots: {len(record.get('snapshots', []))}",
        ]
        issues = record.get("issues", [])
        if issues:
            lines.append("History issues:")
            for issue in issues:
                sequence = issue.get("sequence_number")
                suffix = f" (sequence {sequence})" if sequence is not None else ""
                lines.append(
                    f"- [{issue.get('severity', 'unknown')}] "
                    f"{issue.get('code', 'UNKNOWN')}{suffix}: "
                    f"{issue.get('message', '')}"
                )
        else:
            lines.append("No history-contract issues were detected in the supplied messages.")

        lines.extend([
            "",
            "Scope limitation: this review covers only the messages selected and accepted in this run. "
            "A clean sequence review does not prove that every historical submission for the application was supplied.",
            "Source and normalized SHA-256 fingerprints are available in the JSON report.",
        ])
        store_issues = record.get("store_issues", [])
        if record.get("store_status"):
            lines.extend(["", f"Saved-store comparison: {record.get('store_status')}"])
            for issue in store_issues:
                sequence = issue.get("sequence_number")
                suffix = f" (sequence {sequence})" if sequence is not None else ""
                lines.append(
                    f"- [{issue.get('severity', 'unknown')}] "
                    f"{issue.get('code', 'UNKNOWN')}{suffix}: {issue.get('message', '')}"
                )
            if record.get("stored_only_application"):
                lines.append(
                    "This application exists in the loaded store but has no message in the current discovery set."
                )
        lines.extend([
            "",
            "Stored-only snapshots are comparison evidence only; they are not automatically admitted to evaluator input.",
        ])
        self.history_issue_details.setPlainText("\n".join(lines))

    def _save_history_snapshots(self) -> None:
        if not self._last_history_snapshots:
            QMessageBox.information(
                self, "No history snapshots",
                "Run a successful v4.0 message analysis before saving history snapshots.",
            )
            return

        filename, _ = QFileDialog.getSaveFileName(
            self,
            "Choose a JSONL history store outside the source submission folders",
            "",
            "JSON Lines (*.jsonl);;All files (*)",
        )
        if not filename:
            return

        destination = Path(filename).expanduser().resolve()
        if destination.suffix.lower() != ".jsonl":
            destination = destination.with_suffix(".jsonl")

        # Keep the source dossier read-only. A selected message under a numeric
        # sequence folder belongs to the parent application dossier; otherwise
        # its containing folder is treated as the source root.
        source_roots = set()
        if self.discovery_result is not None:
            source_roots.add(self.discovery_result.root.expanduser().resolve())
        for message_path in self.message_paths:
            resolved_message = message_path.expanduser().resolve()
            source_root = (
                resolved_message.parent.parent
                if resolved_message.parent.name.isdigit()
                else resolved_message.parent
            )
            source_roots.add(source_root.resolve())

        for source_root in source_roots:
            try:
                destination.relative_to(source_root)
            except ValueError:
                continue
            QMessageBox.warning(
                self,
                "Choose a separate history-store location",
                "The JSONL history store cannot be written inside a selected source submission folder. "
                "Choose a separate workspace or application-data location. The source dossier remains read-only.",
            )
            return

        try:
            store = V4JsonlSnapshotStore(destination)
            appended = store.append_many(self._last_history_snapshots)
        except (OSError, ValueError) as exc:
            QMessageBox.critical(self, "History persistence failed", str(exc))
            return

        skipped = len(self._last_history_snapshots) - len(appended)
        QMessageBox.information(
            self,
            "History snapshots saved",
            f"Added {len(appended)} snapshot(s) to:\n{destination}\n"
            f"Identical existing snapshots skipped: {skipped}.\n"
            "The JSONL store is append-only; the source submission files were not modified.",
        )

    def _run_analysis(self) -> None:
        self._last_history_snapshots = ()
        self._last_validated_messages = ()
        self._explicit_history_messages = {}
        self._populate_history_review([])
        if self.package_root is None or not self.schema_picker.currentData():
            QMessageBox.information(self, "Schema package required", "Select the official package and message entry-point XSD.")
            return
        version = self.version_input.text().strip()
        if not version:
            QMessageBox.information(self, "Version required", "Enter the declared ICH Implementation Guide version.")
            return
        if not self.message_paths:
            QMessageBox.information(self, "Messages required", "Select one or more submissionunit.xml files.")
            return
        try:
            # Parse first to order messages by their declared sequence number,
            # then require schema validation before analysis.
            preliminary = []
            rejected: list[dict[str, str]] = []
            for path in self.message_paths:
                try:
                    preliminary.append((
                        path,
                        parse_v4_message(path, implementation_guide_version=version),
                    ))
                except (OSError, ValueError) as exc:
                    rejected.append({"file": path.name, "reason": str(exc)})
            preliminary.sort(key=lambda item: (
                item[1].submission_unit.sequence_number
                if item[1].submission_unit.sequence_number is not None else 10**9,
                str(item[0]),
            ))
            messages = []
            for path, parsed in preliminary:
                try:
                    validated = validate_and_parse_v4_message(
                        path, self.schema_picker.currentData(), self.package_root,
                        implementation_guide_version=version,
                        required_implementation_guide_version=version,
                    )
                    messages.append(validated)
                except (OSError, ValueError) as exc:
                    rejected.append({"file": path.name, "reason": str(exc)})

            relationship_result = analyze_v4_relationships(messages)
            lifecycle_result = analyze_v4_lifecycle(messages)
            self._last_validated_messages = tuple(messages)
            messages_by_application: dict[str, list] = {}
            for message in messages:
                messages_by_application.setdefault(message.application_id, []).append(message)
            application_history_results = []
            history_snapshots = []
            for application_id, application_messages in sorted(messages_by_application.items()):
                history = build_application_history(application_messages)
                history_snapshots.extend(history.snapshots)
                application_history_results.append({
                    "application_id": application_id,
                    "contract_version": HISTORY_CONTRACT_VERSION,
                    "complete": history.complete,
                    "sequence_numbers": list(history.sequence_numbers),
                    "snapshots": [{
                        "sequence_number": snapshot.sequence_number,
                        "submission_unit_id": snapshot.submission_unit_id,
                        "message_id": snapshot.message_id,
                        "source_name": snapshot.provenance.source_name,
                        "source_sha256": snapshot.provenance.source_sha256,
                        "normalized_sha256": snapshot.provenance.normalized_sha256,
                        "implementation_guide_version": snapshot.provenance.implementation_guide_version,
                    } for snapshot in history.snapshots],
                    "issues": [{
                        "code": issue.code,
                        "severity": issue.severity,
                        "message": issue.message,
                        "sequence_number": issue.sequence_number,
                    } for issue in history.issues],
                    "persistence": "operator-controlled JSONL append; not written automatically",
                })
            rule_engine_results = []
            for message in messages:
                if message.source_xml is None:
                    continue
                engine_result = validate_v4_ich_rules(
                    message.source_xml,
                    target_implementation_guide_version=version,
                    submission_root=(
                        message.source_xml.parent.parent
                        if message.submission_unit.sequence_number is not None
                        and message.source_xml.parent.name == str(message.submission_unit.sequence_number)
                        else message.source_xml.parent
                    ),
                    schema_file=self.schema_picker.currentData(),
                    schema_package_root=self.package_root,
                    cv_package_file=self.cv_package_path,
                )
                rule_engine_results.append({
                    "message_id": message.message_id,
                    "rule_pack_id": engine_result.rule_pack_id,
                    "source_guide_version": engine_result.source_guide_version,
                    "target_guide_version": engine_result.target_guide_version,
                    "release_verification": engine_result.release_verification,
                    "schema_validated_separately": engine_result.schema_validated_separately,
                    "coverage_status": engine_result.coverage_status,
                    "passed_selected_checks": engine_result.passed,
                    "executed_rule_ids": list(engine_result.executed_rule_ids),
                    "skipped_rule_ids": list(engine_result.skipped_rule_ids),
                    "partial_rule_ids": list(engine_result.partial_rule_ids),
                    "cv_package_version": engine_result.cv_package_version,
                    "cv_package_sha256": engine_result.cv_package_sha256,
                    "findings": [{
                        "rule_id": finding.rule_id,
                        "severity": finding.severity,
                        "category": finding.category,
                        "message": finding.message,
                        "path": finding.path,
                        "source_guide_version": finding.source_guide_version,
                        "applicability": finding.applicability,
                    } for finding in engine_result.findings],
                })

            self._last_history_review_records = application_history_results
            self._last_history_snapshots = tuple(history_snapshots)
            self._refresh_history_store_comparison()

            mappings = ()
            vocabulary_results = []
            if self.mapping_path.is_file():
                mappings = load_v4_vocabulary_field_mappings(self.mapping_path)
                if self.vocabulary_registry.entries():
                    for message in messages:
                        if message.source_xml:
                            findings = validate_v4_message_vocabularies(
                                message.source_xml, self.vocabulary_registry, mappings
                            )
                            vocabulary_results.extend({
                                "message": message.message_id,
                                "mapping_id": finding.mapping_id,
                                "field": finding.field_name,
                                "code": finding.code,
                                "code_system": finding.code_system,
                                "vocabulary": finding.vocabulary_id,
                                "version": finding.version,
                                "message_text": finding.message,
                            } for finding in findings)

            report = {
                "implementation_guide_version": version,
                "validated_message_count": len(messages),
                "rejected_messages": rejected,
                "messages": [{
                    "message_id": message.message_id,
                    "application_id": message.application_id,
                    "submission_unit_id": message.submission_unit.submission_unit_id,
                    "sequence_number": message.submission_unit.sequence_number,
                    "submission_unit_type": message.submission_unit.submission_unit_type,
                    "submission_unit_type_code_system": message.submission_unit.submission_unit_type_code_system,
                    "contexts_of_use": [{
                        "id": context.context_of_use_id,
                        "status": context.status_code,
                        "code": context.code,
                        "code_system": context.code_system,
                        "document_reference_id": context.document_reference_id,
                        "related_context_ids": list(context.related_context_of_use_ids),
                        "priority_number": context.priority_number,
                    } for context in message.submission_unit.context_of_use],
                    "documents": [{
                        "id": document.document_id,
                        "title": document.title,
                        "file_reference": str(document.file_path) if document.file_path else None,
                        "media_type": document.media_type,
                        "language": document.language,
                        "checksum_algorithm": document.checksum_algorithm,
                        "checksum": document.checksum,
                    } for document in message.submission_unit.document_references],
                } for message in messages],
                "ich_appendix2_rule_engine": rule_engine_results,
                "relationship_findings": [{
                    "rule_id": finding.rule_id,
                    "severity": finding.severity,
                    "message": finding.message,
                    "context_of_use_id": finding.context_of_use_id,
                    "document_id": finding.document_id,
                } for finding in relationship_result.findings],
                "lifecycle_events": [{
                    "message_id": event.message_id,
                    "sequence_number": event.sequence_number,
                    "context_of_use_id": event.context_of_use_id,
                    "event": event.event,
                    "related_context_ids": list(event.related_context_ids),
                    "document_id": event.document_id,
                } for event in lifecycle_result.events],
                "application_histories": self._history_review_records,
                "regional_history_profile": self._regional_history_profile_payload(),
                "dossier_discovery": ({
                    "root": str(self.discovery_result.root),
                    "inspected_xml_files": self.discovery_result.inspected_xml_files,
                    "candidate_message_files": len(self.discovery_result.candidate_paths),
                    "skipped_non_message_xml": self.discovery_result.skipped_non_message_xml,
                    "scan_limit_reached": self.discovery_result.scan_limit_reached,
                    "issues": [{
                        "path": issue.path,
                        "code": issue.code,
                        "message": issue.message,
                    } for issue in self.discovery_result.issues],
                } if self.discovery_result is not None else None),
                "history_store_comparison": ({
                    "path": str(self._loaded_history_store_path),
                    "loaded_snapshot_count": len(self._loaded_history_store_snapshots),
                    "note": "Stored-only snapshots are comparison evidence and are not added to evaluator input.",
                    "applications": self._history_review_records,
                } if self._loaded_history_store_path is not None else None),
                "appendix2_history_evaluation": {
                    "status": "not_executed",
                    "reason": (
                        "History-dependent rules require the separate Evaluate admitted history workflow, "
                        "including exact source-revalidated admissions, regional scope and completeness attestations."
                    ),
                },
                "lifecycle_findings": [{
                    "rule_id": finding.rule_id,
                    "severity": finding.severity,
                    "message": finding.message,
                    "context_of_use_id": finding.context_of_use_id,
                } for finding in lifecycle_result.findings],
                "final_context_status": dict(lifecycle_result.final_context_status),
                "document_reuse": dict(lifecycle_result.document_reuse),
                "vocabulary_findings": vocabulary_results,
                "vocabulary_validation": (
                    "executed against configured exact releases"
                    if self.vocabulary_registry.entries() and mappings
                    else "not run: import the mapped Genericode release"
                ),
                "limitations": [
                    "Only messages passing the selected local XSD are included in semantic analysis.",
                    "The operator-declared IG release is not cryptographically authenticated by the schema inventory hash.",
                    "Regional Module 1 and authority-specific validation rules are not included.",
                    "External v3.2.2 forward-compatibility references require the originating dossier history for full verification.",
                    "Document file references are reported as supplied; this workspace does not resolve or modify submission files.",
                ],
            }
            self.output.setPlainText(json.dumps(report, indent=2, ensure_ascii=False))
        except (OSError, ValueError) as exc:
            QMessageBox.critical(self, "v4.0 analysis failed", str(exc))
