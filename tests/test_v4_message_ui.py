import os
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from pathlib import Path

from PySide6.QtWidgets import QApplication, QFileDialog, QMessageBox, QPushButton

from open_ectd_validator.v4.application_history import snapshot_message
from open_ectd_validator.v4.history_discovery import V4DossierDiscovery
from open_ectd_validator.v4.models import V4ContextOfUse, V4Message, V4SubmissionUnit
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


def test_history_review_panel_compares_loaded_store_without_importing_store_only_messages():
    _app()
    dialog = V4MessageIntelligenceDialog()
    discovered = V4Message(
        message_id="message-1",
        application_id="app-1",
        implementation_guide_version="1.7",
        submission_unit=V4SubmissionUnit(
            submission_unit_id="unit-1",
            sequence_number=1,
            context_of_use=(V4ContextOfUse(
                context_of_use_id="cou-1",
                document_reference_id="doc-1",
                code="ich_2.5",
                code_system="example",
            ),),
        ),
    )
    stored_only = V4Message(
        message_id="message-2",
        application_id="app-1",
        implementation_guide_version="1.7",
        submission_unit=V4SubmissionUnit(
            submission_unit_id="unit-2",
            sequence_number=2,
        ),
    )
    discovered_snapshot = snapshot_message(discovered)
    stored_snapshot = snapshot_message(stored_only)
    dialog._last_history_review_records = [{
        "application_id": "app-1",
        "contract_version": "1.0",
        "complete": True,
        "sequence_numbers": [1],
        "snapshots": [{"message_id": "message-1"}],
        "issues": [],
    }]
    dialog._last_history_snapshots = (discovered_snapshot,)
    dialog._loaded_history_store_path = Path("history.jsonl")
    dialog._loaded_history_store_snapshots = (discovered_snapshot, stored_snapshot)

    dialog._refresh_history_store_comparison()

    assert dialog.history_table.rowCount() == 1
    assert "1 matched; 1 difference(s)" in dialog.history_table.item(0, 5).text()
    details = dialog.history_issue_details.toPlainText()
    assert "STORED_NOT_IN_DISCOVERY" in details
    assert "not added to evaluator input" in details
    assert "Application: app-1" in details
    dialog.close()


def test_history_export_blocks_destination_inside_discovered_dossier(tmp_path, monkeypatch):
    _app()
    dossier = tmp_path / "dossier"
    sequence_folder = dossier / "0001"
    sequence_folder.mkdir(parents=True)
    message_path = sequence_folder / "submissionunit.xml"
    message_path.write_text("<message/>", encoding="utf-8")
    destination = dossier / "history.jsonl"

    dialog = V4MessageIntelligenceDialog()
    dialog.message_paths = [message_path]
    dialog.discovery_result = V4DossierDiscovery(
        root=dossier.resolve(),
        candidate_paths=(message_path.resolve(),),
        inspected_xml_files=1,
        skipped_non_message_xml=0,
        issues=(),
    )
    dialog._last_history_snapshots = (snapshot_message(V4Message(
        message_id="message-1",
        application_id="app-1",
        submission_unit=V4SubmissionUnit(
            submission_unit_id="unit-1",
            sequence_number=1,
        ),
    )),)

    warnings = []
    monkeypatch.setattr(QFileDialog, "getSaveFileName", lambda *args: (str(destination), ""))
    monkeypatch.setattr(
        QMessageBox, "warning",
        lambda *args: warnings.append(args[2]),
    )

    dialog._save_history_snapshots()

    assert warnings
    assert "cannot be written inside" in warnings[0]
    assert not destination.exists()
    dialog.close()


def test_reviewer_decision_ui_records_side_by_side_conflict_without_mutating_snapshots(tmp_path, monkeypatch):
    _app()
    discovered_message = V4Message(
        message_id="message-1",
        application_id="app-1",
        implementation_guide_version="1.7",
        submission_unit=V4SubmissionUnit(
            submission_unit_id="unit-1",
            sequence_number=1,
            context_of_use=(V4ContextOfUse(
                context_of_use_id="cou-discovered",
                document_reference_id="doc-discovered",
                code="ich_2.5",
                code_system="example",
            ),),
        ),
    )
    stored_message = V4Message(
        message_id="message-1",
        application_id="app-1",
        implementation_guide_version="1.7",
        submission_unit=V4SubmissionUnit(
            submission_unit_id="unit-1",
            sequence_number=1,
            context_of_use=(V4ContextOfUse(
                context_of_use_id="cou-stored",
                document_reference_id="doc-stored",
                code="ich_2.5",
                code_system="example",
            ),),
        ),
    )
    discovered = snapshot_message(discovered_message)
    stored = snapshot_message(stored_message)
    original_discovered_payload = discovered.normalized_payload
    original_stored_payload = stored.normalized_payload
    store_path = tmp_path / "snapshots.jsonl"
    decision_path = tmp_path / "review-decisions.jsonl"

    dialog = V4MessageIntelligenceDialog()
    dialog._last_history_snapshots = (discovered,)
    dialog._loaded_history_store_path = store_path
    dialog._loaded_history_store_snapshots = (stored,)
    dialog._refresh_history_store_comparison()

    assert dialog.history_comparison_table.rowCount() == 1
    assert dialog.history_comparison_table.item(0, 3).text() == "Conflict"
    detail = dialog.history_comparison_details.toPlainText()
    assert "discovered_version" in detail
    assert "stored_version" in detail
    assert discovered.provenance.normalized_sha256 in detail
    assert stored.provenance.normalized_sha256 in detail

    dialog.review_reviewer.setText("Reviewer A")
    dialog.review_rationale.setPlainText("Compared the source package and confirmed the discovered XML is the intended candidate.")
    dialog.review_decision.setCurrentIndex(
        dialog.review_decision.findData("prefer_discovered")
    )
    monkeypatch.setattr(
        QFileDialog, "getSaveFileName",
        lambda *args: (str(decision_path), ""),
    )
    messages = []
    monkeypatch.setattr(
        QMessageBox, "information",
        lambda *args: messages.append(args[2]),
    )

    dialog._record_history_review_decision()

    assert decision_path.exists()
    assert "Decision " in messages[0]
    assert discovered.normalized_payload == original_discovered_payload
    assert stored.normalized_payload == original_stored_payload
    from open_ectd_validator.v4.history_review import V4HistoryReviewDecisionStore
    decisions = V4HistoryReviewDecisionStore(decision_path).read_all()
    assert len(decisions) == 1
    assert decisions[0].decision == "prefer_discovered"
    assert decisions[0].reviewer == "Reviewer A"
    assert decisions[0].discovered_normalized_sha256 == discovered.provenance.normalized_sha256
    assert decisions[0].stored_normalized_sha256 == stored.provenance.normalized_sha256
    dialog.close()


def test_reviewer_decision_ui_requires_reviewer_and_rationale(tmp_path, monkeypatch):
    _app()
    discovered = snapshot_message(V4Message(
        message_id="message-1",
        application_id="app-1",
        submission_unit=V4SubmissionUnit(
            submission_unit_id="unit-1",
            sequence_number=1,
        ),
    ))
    stored_message = V4Message(
        message_id="message-1",
        application_id="app-1",
        submission_unit=V4SubmissionUnit(
            submission_unit_id="unit-1",
            sequence_number=1,
            context_of_use=(V4ContextOfUse(
                context_of_use_id="cou-stored",
                document_reference_id="doc-stored",
                code="ich_2.5",
                code_system="example",
            ),),
        ),
    )
    stored = snapshot_message(stored_message)
    dialog = V4MessageIntelligenceDialog()
    dialog._last_history_snapshots = (discovered,)
    dialog._loaded_history_store_path = tmp_path / "snapshots.jsonl"
    dialog._loaded_history_store_snapshots = (stored,)
    dialog._refresh_history_store_comparison()
    warnings = []
    monkeypatch.setattr(
        QMessageBox, "warning",
        lambda *args: warnings.append(args[2]),
    )

    dialog._record_history_review_decision()

    assert warnings
    assert "reviewer identity and a written rationale" in warnings[0]
    dialog.close()



def test_history_admission_controls_and_evidence_status_are_exposed():
    _app()
    dialog = V4MessageIntelligenceDialog()
    labels = {button.text() for button in dialog.findChildren(QPushButton)}
    assert "Load admission evidence ledger…" in labels
    assert "Revalidate and record admission…" in labels

    snapshot = snapshot_message(V4Message(
        message_id="message-1",
        application_id="app-1",
        submission_unit=V4SubmissionUnit(
            submission_unit_id="unit-1",
            sequence_number=1,
        ),
    ))
    row = {"discovered": snapshot, "stored": None}
    assert dialog._admission_status_for_row(row) == "Not verified"

    dialog._loaded_admission_records = [{
        "admission": {
            "snapshot_normalized_sha256": snapshot.provenance.normalized_sha256,
            "admitted": False,
            "verification": {"status": "verified"},
        }
    }]
    assert dialog._admission_status_for_row(row) == "Verified, not admitted"

    dialog._loaded_admission_records[0]["admission"]["admitted"] = True
    assert dialog._admission_status_for_row(row) == "Admitted"
    dialog.close()



def test_regional_history_profile_picker_exposes_reviewed_scope_and_requires_attestation():
    _app()
    dialog = V4MessageIntelligenceDialog()
    assert dialog.regional_profile_picker.count() == 4
    initial = dialog._regional_history_profile_payload()
    assert initial["scope_gate"]["status"] == "blocked_profile_not_selected"

    index = dialog.regional_profile_picker.findData(
        "EU-ECTD-4.0-CP-PRACTICAL-GUIDANCE-1.0"
    )
    assert index > 0
    dialog.regional_profile_picker.setCurrentIndex(index)
    blocked = dialog._regional_history_profile_payload()
    assert blocked["scope_gate"]["status"] == "blocked_missing_population_attestation"
    assert blocked["source"]["version"] == "v1.0 (December 2025)"
    assert "Centralised Procedure" in blocked["procedure_scope"]

    dialog.regional_population_attestation.setText(
        "I confirm all selected messages belong to this EU Centralised Procedure applicant history."
    )
    permitted = dialog._regional_history_profile_payload()
    assert permitted["scope_gate"]["permitted"]
    assert permitted["scope_gate"]["status"] == "permitted_applicant_only"
    assert permitted["history_evaluation"].startswith("not_executed")
    assert "not proof of message origin" in dialog.regional_profile_summary.text()
    dialog.close()


def test_regional_history_profile_report_does_not_claim_history_rules_were_executed():
    _app()
    dialog = V4MessageIntelligenceDialog()
    index = dialog.regional_profile_picker.findData(
        "FDA-ECTD-4.0-REGIONAL-IG-1.9"
    )
    dialog.regional_profile_picker.setCurrentIndex(index)
    dialog.regional_population_attestation.setText(
        "All supplied messages are applicant-issued FDA submissions."
    )
    payload = dialog._regional_history_profile_payload()
    assert payload["scope_gate"]["permitted"]
    assert payload["history_evaluation"].startswith("not_executed")
    dialog.close()
