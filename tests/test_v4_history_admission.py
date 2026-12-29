from pathlib import Path
from dataclasses import replace

import pytest

from open_ectd_validator.v4.application_history import snapshot_message
from open_ectd_validator.v4.history_review import create_review_decision
from open_ectd_validator.v4.models import V4Message, V4SubmissionUnit
from open_ectd_validator.v4 import history_admission


def _message(path):
    return V4Message(
        message_id="message-1",
        application_id="app-1",
        implementation_guide_version="1.7",
        submission_unit=V4SubmissionUnit(
            submission_unit_id="unit-1",
            sequence_number=1,
        ),
        source_xml=path,
    )


def _prepare_schema(monkeypatch, package_root):
    package_root.mkdir()
    (package_root / "coreschemas").mkdir()
    (package_root / "schema").mkdir()
    monkeypatch.setattr(history_admission, "load_v4_schema", lambda *a, **k: object())
    monkeypatch.setattr(
        history_admission, "inspect_schema_package",
        lambda root: type("Package", (), {"package_sha256": "a" * 64})(),
    )
    monkeypatch.setattr(history_admission, "validate_v4_message", lambda *a: [])


def test_snapshot_source_is_revalidated_and_admitted_only_with_matching_reviewer_decision(tmp_path, monkeypatch):
    dossier = tmp_path / "dossier"
    dossier.mkdir()
    source = dossier / "submissionunit.xml"
    source.write_text("<message/>", encoding="utf-8")
    package = tmp_path / "package"
    _prepare_schema(monkeypatch, package)
    message = _message(source)
    snapshot = snapshot_message(message)
    monkeypatch.setattr(history_admission, "parse_v4_message", lambda *a, **k: message)

    verification = history_admission.verify_history_snapshot_source(
        snapshot, dossier_root=dossier, schema_file=package / "schema" / "entry.xsd",
        schema_package_root=package,
    )

    assert verification.verified
    assert verification.actual_source_sha256 == snapshot.provenance.source_sha256
    assert verification.actual_normalized_sha256 == snapshot.provenance.normalized_sha256

    decision = create_review_decision(
        reviewer="Reviewer A", rationale="Source bytes and schema evidence checked.",
        decision="prefer_discovered", application_id=snapshot.application_id,
        sequence_number=snapshot.sequence_number, message_id=snapshot.message_id,
        submission_unit_id=snapshot.submission_unit_id, discovered=snapshot,
        stored=None, previous_record_sha256=None,
    )
    admission = history_admission.admit_verified_history_snapshot(
        snapshot, verification, decision,
    )
    assert admission.admitted

    assembled = history_admission.build_source_verified_application_history(
        [snapshot], [admission],
    )
    assert assembled.complete
    assert assembled.sequence_numbers == (1,)
    assert assembled.completeness_basis == "source_verified_admitted_from_sequence_one"
    assert not assembled.authority_completeness_verified

    with pytest.raises(ValueError, match="exactly one reviewer admission"):
        history_admission.build_source_verified_application_history([snapshot], [])

    rejected = replace(admission, admitted=False)
    with pytest.raises(ValueError, match="without matching successful source verification"):
        history_admission.build_source_verified_application_history([snapshot], [rejected])

    ledger = history_admission.V4HistoryAdmissionStore(tmp_path / "admissions.jsonl")
    first_record = ledger.append(admission)
    assert len(ledger.read_all()) == 1
    assert ledger.read_all()[0]["record_sha256"] == first_record["record_sha256"]

    forged_verification = replace(verification, actual_source_sha256="0" * 64)
    forged_admission = history_admission.admit_verified_history_snapshot(
        snapshot, forged_verification, decision,
    )
    assert not forged_admission.admitted


def test_changed_source_is_not_verified_or_admitted(tmp_path, monkeypatch):
    dossier = tmp_path / "dossier"
    dossier.mkdir()
    source = dossier / "submissionunit.xml"
    source.write_text("<message/>", encoding="utf-8")
    package = tmp_path / "package"
    _prepare_schema(monkeypatch, package)
    snapshot = snapshot_message(_message(source))
    source.write_text("<message changed='yes'/>", encoding="utf-8")

    result = history_admission.verify_history_snapshot_source(
        snapshot, dossier_root=dossier, schema_file=package / "schema" / "entry.xsd",
        schema_package_root=package,
    )

    assert result.status == "source_changed"
    assert not result.verified


def test_missing_or_ambiguous_source_is_not_verified(tmp_path, monkeypatch):
    dossier = tmp_path / "dossier"
    dossier.mkdir()
    package = tmp_path / "package"
    _prepare_schema(monkeypatch, package)
    original = dossier / "submissionunit.xml"
    original.write_text("<original/>", encoding="utf-8")
    missing_snapshot = snapshot_message(_message(original))
    original.unlink()

    missing = history_admission.verify_history_snapshot_source(
        missing_snapshot, dossier_root=dossier,
        schema_file=package / "schema" / "entry.xsd", schema_package_root=package,
    )
    assert missing.status == "missing_source"

    (dossier / "one").mkdir()
    (dossier / "two").mkdir()
    (dossier / "one" / "submissionunit.xml").write_text("<one/>", encoding="utf-8")
    (dossier / "two" / "submissionunit.xml").write_text("<two/>", encoding="utf-8")
    ambiguous = history_admission.verify_history_snapshot_source(
        missing_snapshot, dossier_root=dossier,
        schema_file=package / "schema" / "entry.xsd", schema_package_root=package,
    )
    assert ambiguous.status == "ambiguous_source"


def test_deferred_or_nonmatching_reviewer_choice_never_admits(tmp_path, monkeypatch):
    dossier = tmp_path / "dossier"
    dossier.mkdir()
    source = dossier / "submissionunit.xml"
    source.write_text("<message/>", encoding="utf-8")
    package = tmp_path / "package"
    _prepare_schema(monkeypatch, package)
    message = _message(source)
    snapshot = snapshot_message(message)
    monkeypatch.setattr(history_admission, "parse_v4_message", lambda *a, **k: message)
    verification = history_admission.verify_history_snapshot_source(
        snapshot, dossier_root=dossier, schema_file=package / "schema" / "entry.xsd",
        schema_package_root=package,
    )
    decision = create_review_decision(
        reviewer="Reviewer A", rationale="Need more evidence.",
        decision="defer_unresolved", application_id=snapshot.application_id,
        sequence_number=snapshot.sequence_number, message_id=snapshot.message_id,
        submission_unit_id=snapshot.submission_unit_id, discovered=snapshot,
        stored=None, previous_record_sha256=None,
    )

    result = history_admission.admit_verified_history_snapshot(snapshot, verification, decision)
    assert not result.admitted



def test_admission_ledger_detects_tampering(tmp_path, monkeypatch):
    dossier = tmp_path / "dossier"
    dossier.mkdir()
    source = dossier / "submissionunit.xml"
    source.write_text("<message/>", encoding="utf-8")
    package = tmp_path / "package"
    _prepare_schema(monkeypatch, package)
    message = _message(source)
    snapshot = snapshot_message(message)
    monkeypatch.setattr(history_admission, "parse_v4_message", lambda *a, **k: message)
    verification = history_admission.verify_history_snapshot_source(
        snapshot, dossier_root=dossier, schema_file=package / "schema" / "entry.xsd",
        schema_package_root=package,
    )
    decision = create_review_decision(
        reviewer="Reviewer A", rationale="Checked source and schema.",
        decision="prefer_discovered", application_id=snapshot.application_id,
        sequence_number=snapshot.sequence_number, message_id=snapshot.message_id,
        submission_unit_id=snapshot.submission_unit_id, discovered=snapshot,
        stored=None, previous_record_sha256=None,
    )
    admission = history_admission.admit_verified_history_snapshot(snapshot, verification, decision)
    ledger_path = tmp_path / "admissions.jsonl"
    ledger = history_admission.V4HistoryAdmissionStore(ledger_path)
    ledger.append(admission)
    ledger_path.write_text(ledger_path.read_text(encoding="utf-8").replace('"admitted":true', '"admitted":false'), encoding="utf-8")
    with pytest.raises(ValueError, match="digest"):
        ledger.read_all()

def test_explicit_original_xml_selection_is_confined_to_dossier_and_matches_recorded_name(tmp_path, monkeypatch):
    dossier = tmp_path / "dossier"
    dossier.mkdir()
    source = dossier / "submissionunit.xml"
    source.write_text("<message/>", encoding="utf-8")
    outside = tmp_path / "submissionunit.xml"
    outside.write_text("<message/>", encoding="utf-8")
    package = tmp_path / "package"
    _prepare_schema(monkeypatch, package)
    message = _message(source)
    snapshot = snapshot_message(message)
    monkeypatch.setattr(history_admission, "parse_v4_message", lambda *a, **k: message)

    verified = history_admission.verify_history_snapshot_source(
        snapshot,
        dossier_root=dossier,
        schema_file=package / "schema" / "entry.xsd",
        schema_package_root=package,
        source_file=source,
    )
    assert verified.verified
    assert Path(verified.source_path) == source.resolve()

    with pytest.raises(ValueError, match="inside the selected dossier root"):
        history_admission.verify_history_snapshot_source(
            snapshot,
            dossier_root=dossier,
            schema_file=package / "schema" / "entry.xsd",
            schema_package_root=package,
            source_file=outside,
        )

    wrong_name = dossier / "different.xml"
    wrong_name.write_text(source.read_text(encoding="utf-8"), encoding="utf-8")
    with pytest.raises(ValueError, match="match the snapshot's recorded source filename"):
        history_admission.verify_history_snapshot_source(
            snapshot,
            dossier_root=dossier,
            schema_file=package / "schema" / "entry.xsd",
            schema_package_root=package,
            source_file=wrong_name,
        )

def test_explicit_source_symlink_components_are_rejected(tmp_path, monkeypatch):
    dossier = tmp_path / "dossier"
    real_folder = dossier / "real"
    real_folder.mkdir(parents=True)
    source = real_folder / "submissionunit.xml"
    source.write_text("<message/>", encoding="utf-8")
    alias = dossier / "alias"
    alias.symlink_to(real_folder, target_is_directory=True)
    package = tmp_path / "package"
    _prepare_schema(monkeypatch, package)
    snapshot = snapshot_message(_message(source))

    with pytest.raises(ValueError, match="symbolic-link path components"):
        history_admission.verify_history_snapshot_source(
            snapshot,
            dossier_root=dossier,
            schema_file=package / "schema" / "entry.xsd",
            schema_package_root=package,
            source_file=alias / "submissionunit.xml",
        )
