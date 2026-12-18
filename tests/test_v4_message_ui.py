import os
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from pathlib import Path

from PySide6.QtWidgets import QApplication, QFileDialog, QMessageBox, QPushButton, QTableWidgetItem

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
    assert dialog.history_comparison_table.rowCount() == 2
    assert dialog.history_comparison_table.item(0, 3).text() == "Matched"
    assert dialog.history_comparison_table.item(1, 3).text() == "Stored only"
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



def test_admitted_history_controls_are_exposed_and_require_separate_attestations():
    _app()
    dialog = V4MessageIntelligenceDialog()
    labels = {button.text() for button in dialog.findChildren(QPushButton)}
    assert "Evaluate admitted history…" in labels
    assert dialog.history_completeness_attestation.text() == ""
    assert "selected admitted set is complete" in dialog.history_completeness_attestation.placeholderText()
    dialog.close()


def test_admitted_history_execution_revalidates_exact_ledger_evidence(tmp_path, monkeypatch):
    from open_ectd_validator.v4.history_admission import V4SnapshotVerification
    from open_ectd_validator.v4.models import V4Message, V4SubmissionUnit
    import open_ectd_validator.v4_message_ui as ui_module

    _app()
    source = tmp_path / "submissionunit.xml"
    source.write_text("<submission/>", encoding="utf-8")
    message = V4Message(
        message_id="message-1",
        application_id="app-1",
        implementation_guide_version="1.7",
        submission_unit=V4SubmissionUnit(
            submission_unit_id="unit-1",
            sequence_number=1,
        ),
        source_xml=source,
    )
    snapshot = snapshot_message(message)
    verification = V4SnapshotVerification(
        status="verified",
        application_id="app-1",
        sequence_number=1,
        message_id="message-1",
        submission_unit_id="unit-1",
        source_path=str(source),
        expected_source_sha256=snapshot.provenance.source_sha256,
        actual_source_sha256=snapshot.provenance.source_sha256,
        expected_normalized_sha256=snapshot.provenance.normalized_sha256,
        actual_normalized_sha256=snapshot.provenance.normalized_sha256,
        schema_file=str(tmp_path / "entry.xsd"),
        schema_package_root=str(tmp_path),
        schema_package_sha256="a" * 64,
        errors=(),
    )
    from open_ectd_validator.v4.history_review import create_review_decision
    decision = create_review_decision(
        reviewer="Reviewer A",
        rationale="Reviewed source and schema.",
        decision="prefer_discovered",
        application_id=snapshot.application_id,
        sequence_number=snapshot.sequence_number,
        message_id=snapshot.message_id,
        submission_unit_id=snapshot.submission_unit_id,
        discovered=snapshot,
        stored=None,
        previous_record_sha256=None,
    )
    dialog = V4MessageIntelligenceDialog()
    dialog.package_root = tmp_path
    dialog.schema_picker.addItem("entry.xsd", str(tmp_path / "entry.xsd"))
    dialog._last_validated_messages = (message,)
    dialog._loaded_review_decisions = (decision,)
    dialog._loaded_admission_records = [{
        "admission": {
            "admitted": True,
            "decision_id": decision.decision_id,
            "decision": "prefer_discovered",
            "reviewer": "Reviewer A",
            "rationale": "Reviewed source and schema.",
            "snapshot_normalized_sha256": snapshot.provenance.normalized_sha256,
            "snapshot_source_sha256": snapshot.provenance.source_sha256,
            "verification": {
                "application_id": "app-1",
                "sequence_number": 1,
                "message_id": "message-1",
                "submission_unit_id": "unit-1",
            },
            "reason": "Admitted.",
        }
    }]
    dialog.regional_profile_picker.setCurrentIndex(
        dialog.regional_profile_picker.findData("FDA-ECTD-4.0-REGIONAL-IG-1.9")
    )
    dialog.regional_population_attestation.setText(
        "All supplied messages are applicant-issued FDA submissions."
    )
    dialog.history_completeness_attestation.setText(
        "I reviewed the inventory and attest this selected application history is complete."
    )
    monkeypatch.setattr(QFileDialog, "getExistingDirectory", lambda *args: str(tmp_path))
    monkeypatch.setattr(ui_module, "verify_history_snapshot_source", lambda *args, **kwargs: verification)
    monkeypatch.setattr(ui_module, "parse_v4_message", lambda *args, **kwargs: message)
    notices = []
    errors = []
    monkeypatch.setattr(QMessageBox, "information", lambda *args: notices.append(args[2]))
    monkeypatch.setattr(QMessageBox, "critical", lambda *args: errors.append(args[2]))

    dialog._evaluate_admitted_history()

    report = __import__("json").loads(dialog.output.toPlainText())
    evaluation = report["appendix2_history_evaluation"]
    assert evaluation["status"] == "executed"
    assert evaluation["admitted_message_count"] == 1
    assert evaluation["applications"][0]["executed"]
    assert evaluation["applications"][0]["evidence_ids"] == [decision.decision_id]
    assert notices
    dialog.close()


def test_admitted_history_execution_withholds_when_any_message_lacks_exact_admission(tmp_path, monkeypatch):
    from open_ectd_validator.v4.models import V4Message, V4SubmissionUnit

    _app()
    source = tmp_path / "submissionunit.xml"
    source.write_text("<submission/>", encoding="utf-8")
    message = V4Message(
        message_id="message-1",
        application_id="app-1",
        implementation_guide_version="1.7",
        submission_unit=V4SubmissionUnit(
            submission_unit_id="unit-1",
            sequence_number=1,
        ),
        source_xml=source,
    )
    dialog = V4MessageIntelligenceDialog()
    dialog.package_root = tmp_path
    dialog.schema_picker.addItem("entry.xsd", str(tmp_path / "entry.xsd"))
    dialog._last_validated_messages = (message,)
    dialog.regional_profile_picker.setCurrentIndex(
        dialog.regional_profile_picker.findData("FDA-ECTD-4.0-REGIONAL-IG-1.9")
    )
    dialog.regional_population_attestation.setText(
        "All supplied messages are applicant-issued FDA submissions."
    )
    dialog.history_completeness_attestation.setText("I attest this selected set is complete.")
    dialog._loaded_admission_records = []
    warnings = []
    monkeypatch.setattr(QMessageBox, "warning", lambda *args: warnings.append(args[2]))

    dialog._evaluate_admitted_history()

    assert warnings
    assert "Load the integrity-checked admission evidence ledger" in warnings[0]
    dialog.close()



def test_stored_only_snapshot_is_explicitly_revalidated_and_added_to_session_candidates(tmp_path, monkeypatch):
    from open_ectd_validator.v4.history_admission import V4SnapshotVerification
    from open_ectd_validator.v4.history_review import create_review_decision
    import open_ectd_validator.v4_message_ui as ui_module

    _app()
    source = tmp_path / "submissionunit.xml"
    source.write_text("<submission/>", encoding="utf-8")
    message = V4Message(
        message_id="stored-message",
        application_id="app-1",
        implementation_guide_version="1.7",
        submission_unit=V4SubmissionUnit(
            submission_unit_id="stored-unit",
            sequence_number=2,
        ),
        source_xml=source,
    )
    stored_snapshot = snapshot_message(message)
    decision = create_review_decision(
        reviewer="Reviewer B",
        rationale="The stored-only source was reviewed against the dossier inventory.",
        decision="retain_stored",
        application_id=stored_snapshot.application_id,
        sequence_number=stored_snapshot.sequence_number,
        message_id=stored_snapshot.message_id,
        submission_unit_id=stored_snapshot.submission_unit_id,
        discovered=None,
        stored=stored_snapshot,
        previous_record_sha256=None,
    )
    verification = V4SnapshotVerification(
        status="verified",
        application_id="app-1",
        sequence_number=2,
        message_id="stored-message",
        submission_unit_id="stored-unit",
        source_path=str(source),
        expected_source_sha256=stored_snapshot.provenance.source_sha256,
        actual_source_sha256=stored_snapshot.provenance.source_sha256,
        expected_normalized_sha256=stored_snapshot.provenance.normalized_sha256,
        actual_normalized_sha256=stored_snapshot.provenance.normalized_sha256,
        schema_file=str(tmp_path / "entry.xsd"),
        schema_package_root=str(tmp_path),
        schema_package_sha256="b" * 64,
        errors=(),
    )
    dialog = V4MessageIntelligenceDialog()
    dialog.package_root = tmp_path
    dialog.schema_picker.addItem("entry.xsd", str(tmp_path / "entry.xsd"))
    dialog._history_comparison_rows = [{
        "application_id": "app-1",
        "sequence_number": 2,
        "message_id": "stored-message",
        "submission_unit_id": "stored-unit",
        "discovered": None,
        "stored": stored_snapshot,
        "status": "Stored only",
    }]
    dialog.history_comparison_table.setRowCount(1)
    for column, value in enumerate(("app-1", "2", "stored-message", "Stored only")):
        dialog.history_comparison_table.setItem(0, column, QTableWidgetItem(value))
    dialog.history_comparison_table.selectRow(0)
    dialog._loaded_review_decisions = (decision,)
    external_evidence_dir = tmp_path.parent / f"{tmp_path.name}-external-evidence"
    external_evidence_dir.mkdir()
    dialog._admission_ledger_path = external_evidence_dir / "admissions.jsonl"

    monkeypatch.setattr(QFileDialog, "getExistingDirectory", lambda *args: str(tmp_path))
    monkeypatch.setattr(QFileDialog, "getOpenFileName", lambda *args: (str(source), ""))
    monkeypatch.setattr(ui_module, "verify_history_snapshot_source", lambda *args, **kwargs: verification)
    monkeypatch.setattr(ui_module, "parse_v4_message", lambda *args, **kwargs: message)
    notices = []
    errors = []
    monkeypatch.setattr(QMessageBox, "information", lambda *args: notices.append(args[2]))
    monkeypatch.setattr(QMessageBox, "critical", lambda *args: errors.append(args[2]))

    dialog._verify_and_admit_history_snapshot()

    identity = ("app-1", 2, "stored-message")
    assert dialog._explicit_history_messages[identity] == message
    assert dialog._loaded_admission_records[-1]["admission"]["admitted"] is True
    assert dialog._loaded_admission_records[-1]["admission"]["decision_id"] == decision.decision_id
    assert notices and "ADMITTED" in notices[0]
    assert not report.get("errors", [])
    dialog.close()



def test_explicit_stored_only_message_can_be_evaluated_after_all_evidence_gates(tmp_path, monkeypatch):
    from open_ectd_validator.v4.history_admission import (
        V4HistoryAdmissionStore, V4SnapshotVerification,
        admit_verified_history_snapshot,
    )
    from open_ectd_validator.v4.history_review import create_review_decision
    import open_ectd_validator.v4_message_ui as ui_module

    _app()
    source = tmp_path / "submissionunit.xml"
    source.write_text("<submission/>", encoding="utf-8")
    message = V4Message(
        message_id="stored-message",
        application_id="app-1",
        implementation_guide_version="1.7",
        submission_unit=V4SubmissionUnit(
            submission_unit_id="stored-unit",
            sequence_number=2,
        ),
        source_xml=source,
    )
    snapshot = snapshot_message(message)
    decision = create_review_decision(
        reviewer="Reviewer B",
        rationale="Stored-only XML was reviewed and selected.",
        decision="retain_stored",
        application_id="app-1",
        sequence_number=2,
        message_id="stored-message",
        submission_unit_id="stored-unit",
        discovered=None,
        stored=snapshot,
        previous_record_sha256=None,
    )
    verification = V4SnapshotVerification(
        status="verified",
        application_id="app-1",
        sequence_number=2,
        message_id="stored-message",
        submission_unit_id="stored-unit",
        source_path=str(source),
        expected_source_sha256=snapshot.provenance.source_sha256,
        actual_source_sha256=snapshot.provenance.source_sha256,
        expected_normalized_sha256=snapshot.provenance.normalized_sha256,
        actual_normalized_sha256=snapshot.provenance.normalized_sha256,
        schema_file=str(tmp_path / "entry.xsd"),
        schema_package_root=str(tmp_path),
        schema_package_sha256="c" * 64,
        errors=(),
    )
    admission = admit_verified_history_snapshot(snapshot, verification, decision)
    ledger = V4HistoryAdmissionStore(tmp_path / "admissions.jsonl")
    ledger.append(admission)

    dialog = V4MessageIntelligenceDialog()
    dialog.package_root = tmp_path
    dialog.schema_picker.addItem("entry.xsd", str(tmp_path / "entry.xsd"))
    dialog._last_validated_messages = ()
    dialog._explicit_history_messages[("app-1", 2, "stored-message")] = message
    dialog._loaded_review_decisions = (decision,)
    dialog._loaded_admission_records = ledger.read_all()
    dialog.regional_profile_picker.setCurrentIndex(
        dialog.regional_profile_picker.findData("FDA-ECTD-4.0-REGIONAL-IG-1.9")
    )
    dialog.regional_population_attestation.setText(
        "All supplied messages are applicant-issued FDA submissions."
    )
    dialog.history_completeness_attestation.setText(
        "I reviewed the complete application inventory and attest the selected history is complete."
    )
    monkeypatch.setattr(QFileDialog, "getExistingDirectory", lambda *args: str(tmp_path))
    monkeypatch.setattr(ui_module, "verify_history_snapshot_source", lambda *args, **kwargs: verification)
    monkeypatch.setattr(ui_module, "parse_v4_message", lambda *args, **kwargs: message)
    notices = []
    monkeypatch.setattr(QMessageBox, "information", lambda *args: notices.append(args[2]))

    dialog._evaluate_admitted_history()

    report = __import__("json").loads(dialog.output.toPlainText())
    evaluation = report["appendix2_history_evaluation"]
    assert evaluation["status"] == "executed"
    assert evaluation["selected_message_count"] == 1
    assert evaluation["explicitly_included_stored_only_count"] == 1
    assert evaluation["admitted_message_count"] == 1
    assert evaluation["applications"][0]["evidence_ids"] == [decision.decision_id]
    assert notices
    assert not errors, errors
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
