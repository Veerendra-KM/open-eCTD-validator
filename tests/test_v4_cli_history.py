from pathlib import Path

import pytest

from open_ectd_validator.v4 import cli_history, history_admission
from open_ectd_validator.v4.application_history import (
    V4JsonlSnapshotStore,
    snapshot_message,
)
from open_ectd_validator.v4.history_review import (
    V4HistoryReviewDecisionStore,
    create_review_decision,
)
from open_ectd_validator.v4.models import V4Message, V4SubmissionUnit


def _message(source, sequence=1):
    return V4Message(
        message_id="message-1",
        application_id="app-1",
        implementation_guide_version="1.7",
        submission_unit=V4SubmissionUnit(
            submission_unit_id="unit-1",
            sequence_number=sequence,
        ),
        source_xml=source,
    )


def _stores(tmp_path, monkeypatch, sequence=1):
    dossier = tmp_path / "dossier"
    dossier.mkdir()
    source = dossier / "submissionunit.xml"
    source.write_text("<message/>", encoding="utf-8")
    message = _message(source, sequence=sequence)
    snapshot = snapshot_message(message)

    snapshots_path = tmp_path / "snapshots.jsonl"
    reviews_path = tmp_path / "reviews.jsonl"
    admissions_path = tmp_path / "admissions.jsonl"
    V4JsonlSnapshotStore(snapshots_path).append(snapshot)

    decision = create_review_decision(
        reviewer="Reviewer A",
        rationale="Verified the source and selected snapshot.",
        decision="prefer_discovered",
        application_id=snapshot.application_id,
        sequence_number=snapshot.sequence_number,
        message_id=snapshot.message_id,
        submission_unit_id=snapshot.submission_unit_id,
        discovered=snapshot,
        stored=None,
        previous_record_sha256=None,
        recorded_at="2026-12-30T10:00:00+00:00",
    )
    V4HistoryReviewDecisionStore(reviews_path).append(decision)

    verification = history_admission.V4SnapshotVerification(
        status="verified",
        application_id=snapshot.application_id,
        sequence_number=snapshot.sequence_number,
        message_id=snapshot.message_id,
        submission_unit_id=snapshot.submission_unit_id,
        source_path=str(source.resolve()),
        expected_source_sha256=snapshot.provenance.source_sha256,
        actual_source_sha256=snapshot.provenance.source_sha256,
        expected_normalized_sha256=snapshot.provenance.normalized_sha256,
        actual_normalized_sha256=snapshot.provenance.normalized_sha256,
        schema_file="/schema/entry.xsd",
        schema_package_root="/schema",
        schema_package_sha256="a" * 64,
        errors=(),
    )
    admission = history_admission.admit_verified_history_snapshot(
        snapshot, verification, decision
    )
    assert admission.admitted
    history_admission.V4HistoryAdmissionStore(admissions_path).append(admission)

    monkeypatch.setattr(
        cli_history,
        "verify_history_snapshot_source",
        lambda *args, **kwargs: verification,
    )
    monkeypatch.setattr(
        cli_history,
        "parse_v4_message",
        lambda *args, **kwargs: message,
    )
    return dossier, snapshots_path, reviews_path, admissions_path, message


def test_cli_rebuilds_history_from_persisted_reviewer_admitted_stores(tmp_path, monkeypatch):
    dossier, snapshots, reviews, admissions, message = _stores(tmp_path, monkeypatch)

    result = cli_history.load_cli_admitted_fda_histories(
        dossier_root=dossier,
        snapshot_store_path=snapshots,
        review_log_path=reviews,
        admission_ledger_path=admissions,
        schema_file=tmp_path / "entry.xsd",
        schema_package_root=tmp_path / "schema",
    )

    assert len(result) == 1
    history, messages = result[0]
    assert history.application_id == "app-1"
    assert history.complete
    assert history.sequence_numbers == (1,)
    assert messages == (message,)
    assert not history.authority_completeness_verified


def test_cli_rejects_snapshot_without_matching_admission_record(tmp_path, monkeypatch):
    dossier, snapshots, reviews, admissions, _ = _stores(tmp_path, monkeypatch)
    admissions.write_text("", encoding="utf-8")

    with pytest.raises(ValueError, match="admission evidence ledger is empty"):
        cli_history.load_cli_admitted_fda_histories(
            dossier_root=dossier,
            snapshot_store_path=snapshots,
            review_log_path=reviews,
            admission_ledger_path=admissions,
            schema_file=tmp_path / "entry.xsd",
            schema_package_root=tmp_path / "schema",
        )


def test_cli_rejects_reviewer_decision_that_does_not_select_snapshot(tmp_path, monkeypatch):
    dossier, snapshots, reviews, admissions, _ = _stores(tmp_path, monkeypatch)
    # Altering the decision log without recomputing its hash is rejected before
    # the CLI can use the decision as admission evidence.
    reviews.write_text(
        reviews.read_text(encoding="utf-8").replace(
            "Verified the source and selected snapshot.",
            "Changed after admission.",
        ),
        encoding="utf-8",
    )

    with pytest.raises(ValueError, match="fingerprint does not match"):
        cli_history.load_cli_admitted_fda_histories(
            dossier_root=dossier,
            snapshot_store_path=snapshots,
            review_log_path=reviews,
            admission_ledger_path=admissions,
            schema_file=tmp_path / "entry.xsd",
            schema_package_root=tmp_path / "schema",
        )



def test_cli_rebuilds_imported_history_from_declared_baseline(tmp_path, monkeypatch):
    dossier, snapshots, reviews, admissions, message = _stores(
        tmp_path, monkeypatch, sequence=5
    )

    result = cli_history.load_cli_admitted_fda_histories(
        dossier_root=dossier,
        snapshot_store_path=snapshots,
        review_log_path=reviews,
        admission_ledger_path=admissions,
        schema_file=tmp_path / "entry.xsd",
        schema_package_root=tmp_path / "schema",
        baseline_start_sequence=5,
        baseline_evidence="controlled-import-register/CASE-104",
    )

    history, messages = result[0]
    assert history.complete
    assert history.sequence_numbers == (5,)
    assert history.baseline is not None
    assert history.baseline.start_sequence == 5
    assert history.baseline.evidence_reference == "controlled-import-register/CASE-104"
    assert history.completeness_basis == "source_verified_admitted_imported_baseline"
    assert not history.authority_completeness_verified
    assert messages == (message,)


def test_cli_rejects_imported_baseline_without_evidence_reference(tmp_path, monkeypatch):
    dossier, snapshots, reviews, admissions, _ = _stores(
        tmp_path, monkeypatch, sequence=5
    )

    with pytest.raises(ValueError, match="non-empty evidence reference"):
        cli_history.load_cli_admitted_fda_histories(
            dossier_root=dossier,
            snapshot_store_path=snapshots,
            review_log_path=reviews,
            admission_ledger_path=admissions,
            schema_file=tmp_path / "entry.xsd",
            schema_package_root=tmp_path / "schema",
            baseline_start_sequence=5,
        )


def test_cli_rejects_imported_baseline_when_first_sequence_does_not_match(tmp_path, monkeypatch):
    dossier, snapshots, reviews, admissions, _ = _stores(
        tmp_path, monkeypatch, sequence=5
    )

    with pytest.raises(ValueError, match="expected 4"):
        cli_history.load_cli_admitted_fda_histories(
            dossier_root=dossier,
            snapshot_store_path=snapshots,
            review_log_path=reviews,
            admission_ledger_path=admissions,
            schema_file=tmp_path / "entry.xsd",
            schema_package_root=tmp_path / "schema",
            baseline_start_sequence=4,
            baseline_evidence="controlled-import-register/CASE-104",
        )
