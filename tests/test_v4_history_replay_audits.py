from __future__ import annotations

from pathlib import Path

from open_ectd_validator.v4.application_history import (
    V4JsonlSnapshotStore,
    snapshot_message,
)
from open_ectd_validator.v4.history_replay import load_archived_application_history
from open_ectd_validator.v4.keyword_definition_history import audit_keyword_definition_history
from open_ectd_validator.v4.message_parser import parse_v4_message
from open_ectd_validator.v4.lifecycle import validate_v4_history_rules


def _write_message(root: Path, sequence: int, definition_type: str) -> Path:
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
            <code code="{definition_type}" codeSystem="1.2.3.type"/>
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


def test_replayed_archive_can_drive_keyword_and_lifecycle_history_audits(tmp_path: Path):
    first = _write_message(tmp_path, 1, "type-indication")
    second = _write_message(tmp_path, 2, "type-study")
    store_path = tmp_path / "history.jsonl"
    store = V4JsonlSnapshotStore(store_path)
    store.append_many((
        snapshot_message(parse_v4_message(first, implementation_guide_version="1.7")),
        snapshot_message(parse_v4_message(second, implementation_guide_version="1.7")),
    ))

    archived = load_archived_application_history(store_path, "application-1")

    keyword_report = audit_keyword_definition_history(archived.messages)
    lifecycle_findings = validate_v4_history_rules(archived.messages)

    assert keyword_report.conflict_count == 1
    assert keyword_report.events[0].kind == "conflicting_sender_definition"
    assert archived.sequence_numbers == (1, 2)
    assert not any(item.rule_id in {"eCTD4-014", "eCTD4-015"} for item in lifecycle_findings)
