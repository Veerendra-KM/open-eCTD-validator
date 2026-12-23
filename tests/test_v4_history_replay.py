from __future__ import annotations

from pathlib import Path

import pytest

from open_ectd_validator.v4.application_history import (
    V4JsonlSnapshotStore,
    snapshot_message,
)
from open_ectd_validator.v4.history_replay import load_archived_application_history
from open_ectd_validator.v4.message_parser import parse_v4_message
from open_ectd_validator.v4.rule_engine import validate_v4_ich_rules


def _message(root: Path, sequence: int, *, keyword_type: str = "type-indication") -> Path:
    folder = root / str(sequence)
    folder.mkdir(parents=True, exist_ok=True)
    path = folder / "submissionunit.xml"
    path.write_text(
        f"""<?xml version="1.0" encoding="UTF-8"?>
<PORP_IN000001UV xmlns="urn:hl7-org:v3" root="message-{sequence}">
  <id root="message-{sequence}"/>
  <controlActProcess><subject><submissionUnit>
    <id root="unit-{sequence}"/>
    <code code="regional_sub_unit_1" codeSystem="2.16.840.1.113883.3.989.1.1"/>
    <statusCode code="active"/>
    <componentOf1><sequenceNumber value="{sequence}"/>
      <submission><id><item root="submission-{sequence}"/></id>
        <componentOf><application>
          <id><item root="application-1"/></id>
          <keywordDefinition>
            <code code="{keyword_type}" codeSystem="1.2.3.type"/>
            <value><item code="IND-1" codeSystem="1.2.3.value">
              <displayName value="Indication"/>
            </item></value>
          </keywordDefinition>
        </application></componentOf>
      </submission>
    </componentOf1>
  </submissionUnit></subject></controlActProcess>
</PORP_IN000001UV>""",
        encoding="utf-8",
    )
    return path


def test_archive_replay_reconstructs_ordered_messages_and_keyword_definitions(tmp_path: Path):
    first = _message(tmp_path, 1)
    second = _message(tmp_path, 2, keyword_type="type-study")
    store_path = tmp_path / "archive" / "history.jsonl"
    store = V4JsonlSnapshotStore(store_path)
    store.append_many((
        snapshot_message(parse_v4_message(first, implementation_guide_version="1.7")),
        snapshot_message(parse_v4_message(second, implementation_guide_version="1.7")),
    ))

    # Replay must remain possible even when original source files are no longer present.
    first.unlink()
    second.unlink()

    history = load_archived_application_history(store_path, "application-1")

    assert history.sequence_numbers == (1, 2)
    assert [message.message_id for message in history.messages] == ["message-1", "message-2"]
    assert history.messages[0].source_xml is None
    assert history.messages[0].submission_unit.submissions[0].identifiers[0].root == "submission-1"
    assert history.messages[1].submission_unit.submissions[0].identifiers[0].root == "submission-2"
    assert history.messages[1].keyword_definitions[0].code == "type-study"
    assert history.messages[1].keyword_definitions[0].values[0].display_name == "Indication"
    assert len(history.snapshots[0].provenance.source_sha256) == 64


def test_archive_replay_rejects_missing_sequence(tmp_path: Path):
    first = _message(tmp_path, 1)
    third = _message(tmp_path, 3)
    store_path = tmp_path / "history.jsonl"
    V4JsonlSnapshotStore(store_path).append_many((
        snapshot_message(parse_v4_message(first, implementation_guide_version="1.7")),
        snapshot_message(parse_v4_message(third, implementation_guide_version="1.7")),
    ))

    with pytest.raises(ValueError, match="incomplete or inconsistent"):
        load_archived_application_history(store_path, "application-1")


def test_archive_replay_rejects_missing_application(tmp_path: Path):
    first = _message(tmp_path, 1)
    store_path = tmp_path / "history.jsonl"
    V4JsonlSnapshotStore(store_path).append(
        snapshot_message(parse_v4_message(first, implementation_guide_version="1.7"))
    )

    with pytest.raises(ValueError, match="No archived history"):
        load_archived_application_history(store_path, "application-absent")


def test_archive_replay_rejects_tampered_snapshot_payload(tmp_path: Path):
    first = _message(tmp_path, 1)
    store_path = tmp_path / "history.jsonl"
    V4JsonlSnapshotStore(store_path).append(
        snapshot_message(parse_v4_message(first, implementation_guide_version="1.7"))
    )
    content = store_path.read_text(encoding="utf-8")
    store_path.write_text(content.replace("application-1", "application-2", 1), encoding="utf-8")

    with pytest.raises(ValueError, match="Invalid history snapshot"):
        load_archived_application_history(store_path, "application-1")



def test_rule_engine_uses_verified_archive_history_for_lifecycle_and_keyword_audit(tmp_path: Path):
    first = _message(tmp_path, 1)
    second = _message(tmp_path, 2, keyword_type="type-study")
    store_path = tmp_path / "history.jsonl"
    V4JsonlSnapshotStore(store_path).append_many((
        snapshot_message(parse_v4_message(first, implementation_guide_version="1.7")),
        snapshot_message(parse_v4_message(second, implementation_guide_version="1.7")),
    ))

    result = validate_v4_ich_rules(
        second,
        target_implementation_guide_version="1.7",
        history_store_path=store_path,
    )

    assert result.history_store_verified is True
    assert result.history_store_error is None
    assert "eCTD4-014" in result.executed_rule_ids
    assert "eCTD4-015" in result.executed_rule_ids
    assert result.keyword_history_report is not None
    assert result.keyword_history_report.conflict_count == 1


def test_rule_engine_rejects_current_xml_that_differs_from_verified_archive(tmp_path: Path):
    first = _message(tmp_path, 1)
    second = _message(tmp_path, 2)
    store_path = tmp_path / "history.jsonl"
    V4JsonlSnapshotStore(store_path).append_many((
        snapshot_message(parse_v4_message(first, implementation_guide_version="1.7")),
        snapshot_message(parse_v4_message(second, implementation_guide_version="1.7")),
    ))
    second.write_text(second.read_text(encoding="utf-8") + "\n<!-- changed after archival -->\n", encoding="utf-8")

    result = validate_v4_ich_rules(
        second,
        target_implementation_guide_version="1.7",
        history_store_path=store_path,
    )

    assert result.history_store_verified is False
    assert "source fingerprint" in (result.history_store_error or "")
    assert any(finding.category == "Application History" for finding in result.findings)
    assert result.keyword_history_report is None
