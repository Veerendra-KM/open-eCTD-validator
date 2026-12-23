from __future__ import annotations

import hashlib
import json
from pathlib import Path

from open_ectd_validator.v4.fda_history_admission import admit_fda_v4_history


def _write_history(tmp_path: Path, *, history_complete: bool = True) -> tuple[Path, Path]:
    sequence = tmp_path / "0001"
    sequence.mkdir()
    message = sequence / "submissionunit.xml"
    message.write_text("<submissionUnit/>", encoding="utf-8")
    manifest = tmp_path / "fda-history-manifest.json"
    manifest.write_text(json.dumps({
        "schema_version": 1,
        "application_id": "APP-123",
        "history_complete": history_complete,
        "attested_by": "quality reviewer",
        "attested_at": "2026-12-23T10:00:00+05:30",
        "evidence_reference": "controlled-export-001",
        "messages": [{
            "path": "0001/submissionunit.xml",
            "sequence_number": 1,
            "sha256": hashlib.sha256(message.read_bytes()).hexdigest(),
        }],
    }), encoding="utf-8")
    return message, manifest


def test_admits_explicit_complete_manifest_with_matching_inventory(tmp_path: Path) -> None:
    _, manifest = _write_history(tmp_path)
    result = admit_fda_v4_history(tmp_path, manifest)
    assert result.admitted
    assert result.application_id == "APP-123"
    assert result.sequence_numbers == (1,)
    assert len(result.message_files) == 1


def test_missing_completeness_attestation_fails_closed(tmp_path: Path) -> None:
    _, manifest = _write_history(tmp_path, history_complete=False)
    result = admit_fda_v4_history(tmp_path, manifest)
    assert not result.admitted
    assert "COMPLETENESS_NOT_ATTESTED" in {issue.code for issue in result.issues}


def test_unlisted_local_message_fails_closed(tmp_path: Path) -> None:
    _, manifest = _write_history(tmp_path)
    extra = tmp_path / "0002"
    extra.mkdir()
    (extra / "submissionunit.xml").write_text("<submissionUnit/>", encoding="utf-8")
    result = admit_fda_v4_history(tmp_path, manifest)
    assert not result.admitted
    assert "UNDECLARED_LOCAL_MESSAGE" in {issue.code for issue in result.issues}


def test_modified_message_fails_hash_verification(tmp_path: Path) -> None:
    message, manifest = _write_history(tmp_path)
    message.write_text("<submissionUnit modified='true'/>", encoding="utf-8")
    result = admit_fda_v4_history(tmp_path, manifest)
    assert not result.admitted
    assert "MESSAGE_HASH_MISMATCH" in {issue.code for issue in result.issues}


def test_sequence_folder_mismatch_fails_closed(tmp_path: Path) -> None:
    _, manifest = _write_history(tmp_path)
    payload = json.loads(manifest.read_text(encoding="utf-8"))
    payload["messages"][0]["sequence_number"] = 2
    manifest.write_text(json.dumps(payload), encoding="utf-8")
    result = admit_fda_v4_history(tmp_path, manifest)
    assert not result.admitted
    assert "SEQUENCE_PATH_MISMATCH" in {issue.code for issue in result.issues}


def test_missing_manifest_fails_closed(tmp_path: Path) -> None:
    result = admit_fda_v4_history(tmp_path, tmp_path / "absent.json")
    assert not result.admitted
    assert "MANIFEST_UNAVAILABLE" in {issue.code for issue in result.issues}


def test_manifest_cannot_escape_submission_root(tmp_path: Path) -> None:
    outside = tmp_path.parent / "outside-history.json"
    outside.write_text("{}", encoding="utf-8")
    result = admit_fda_v4_history(tmp_path, outside)
    assert not result.admitted
    assert "MANIFEST_OUTSIDE_ROOT" in {issue.code for issue in result.issues}

def test_duplicate_manifest_path_is_rejected(tmp_path: Path) -> None:
    _, manifest = _write_history(tmp_path)
    payload = json.loads(manifest.read_text(encoding="utf-8"))
    payload["messages"].append(dict(payload["messages"][0]))
    manifest.write_text(json.dumps(payload), encoding="utf-8")
    result = admit_fda_v4_history(tmp_path, manifest)
    assert not result.admitted
    assert "MESSAGE_PATH_DUPLICATE" in {issue.code for issue in result.issues}

def test_invalid_json_is_rejected(tmp_path: Path) -> None:
    manifest = tmp_path / "fda-history-manifest.json"
    manifest.write_text("{not-json", encoding="utf-8")
    result = admit_fda_v4_history(tmp_path, manifest)
    assert not result.admitted
    assert "MANIFEST_UNREADABLE" in {issue.code for issue in result.issues}

def test_non_object_manifest_is_rejected(tmp_path: Path) -> None:
    manifest = tmp_path / "fda-history-manifest.json"
    manifest.write_text("[]", encoding="utf-8")
    result = admit_fda_v4_history(tmp_path, manifest)
    assert not result.admitted
    assert "MANIFEST_SHAPE_INVALID" in {issue.code for issue in result.issues}

def test_path_traversal_is_rejected(tmp_path: Path) -> None:
    _, manifest = _write_history(tmp_path)
    payload = json.loads(manifest.read_text(encoding="utf-8"))
    payload["messages"][0]["path"] = "../outside/submissionunit.xml"
    manifest.write_text(json.dumps(payload), encoding="utf-8")
    result = admit_fda_v4_history(tmp_path, manifest)
    assert not result.admitted
    assert "MESSAGE_PATH_ESCAPE" in {issue.code for issue in result.issues}

def test_invalid_sha256_is_rejected(tmp_path: Path) -> None:
    _, manifest = _write_history(tmp_path)
    payload = json.loads(manifest.read_text(encoding="utf-8"))
    payload["messages"][0]["sha256"] = "not-a-sha256"
    manifest.write_text(json.dumps(payload), encoding="utf-8")
    result = admit_fda_v4_history(tmp_path, manifest)
    assert not result.admitted
    assert "MESSAGE_HASH_INVALID" in {issue.code for issue in result.issues}

def test_missing_attestation_fields_are_rejected(tmp_path: Path) -> None:
    _, manifest = _write_history(tmp_path)
    payload = json.loads(manifest.read_text(encoding="utf-8"))
    payload["attested_by"] = " "
    payload["evidence_reference"] = None
    manifest.write_text(json.dumps(payload), encoding="utf-8")
    result = admit_fda_v4_history(tmp_path, manifest)
    assert not result.admitted
    assert "MANIFEST_FIELD_MISSING" in {issue.code for issue in result.issues}

def test_message_symlink_is_rejected_when_supported(tmp_path: Path) -> None:
    _, manifest = _write_history(tmp_path)
    message = tmp_path / "0001" / "submissionunit.xml"
    target = tmp_path / "0001" / "actual.xml"
    message.rename(target)
    try:
        message.symlink_to(target.name)
    except (OSError, NotImplementedError):
        return
    result = admit_fda_v4_history(tmp_path, manifest)
    assert not result.admitted
    assert "MESSAGE_FILE_UNAVAILABLE" in {issue.code for issue in result.issues}
