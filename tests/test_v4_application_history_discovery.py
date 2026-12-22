from __future__ import annotations

from pathlib import Path

import pytest

from open_ectd_validator.v4.application_history_discovery import (
    discover_complete_local_application_history,
)


def _message(
    sequence: int,
    application_id: str = "application-1",
    keyword_type: str | None = None,
) -> str:
    keyword_definition = ""
    if keyword_type is not None:
        keyword_definition = f"""
        <keywordDefinition>
          <code code="{keyword_type}" codeSystem="1.2.3.type"/>
          <value><item code="IND-1" codeSystem="1.2.3.value">
            <displayName value="Indication"/>
          </item></value>
        </keywordDefinition>"""
    return f"""<?xml version="1.0" encoding="UTF-8"?>
<PORP_IN000001UV xmlns="urn:hl7-org:v3" root="message-{sequence}">
  <id root="message-{sequence}"/>
  <controlActProcess><subject><submissionUnit>
    <id root="unit-{sequence}"/>
    <code code="regional_sub_unit_1" codeSystem="2.16.840.1.113883.3.989.1.1"/>
    <statusCode code="active"/>
    <componentOf1><sequenceNumber value="{sequence}"/>
      <submission><id><item root="submission-{sequence}"/></id>
        <componentOf><application>
          <id><item root="{application_id}"/></id>
          {keyword_definition}
        </application></componentOf>
      </submission>
    </componentOf1>
  </submissionUnit></subject></controlActProcess>
</PORP_IN000001UV>"""


def _write(
    root: Path,
    sequence: int,
    application_id: str = "application-1",
    keyword_type: str | None = None,
) -> Path:
    folder = root / str(sequence)
    folder.mkdir(parents=True, exist_ok=True)
    path = folder / "submissionunit.xml"
    path.write_text(
        _message(sequence, application_id, keyword_type), encoding="utf-8"
    )
    return path


def test_local_history_discovery_returns_ordered_prior_messages(tmp_path: Path):
    _write(tmp_path, 1)
    current = _write(tmp_path, 2)

    inventory = discover_complete_local_application_history(tmp_path, current)

    assert inventory.application_id == "application-1"
    assert inventory.current_message == current.resolve()
    assert inventory.prior_message_files == ((tmp_path / "1" / "submissionunit.xml").resolve(),)
    assert inventory.sequence_numbers == (1, 2)
    assert inventory.inspected_message_files == 2


def test_local_history_discovery_rejects_sequence_gaps(tmp_path: Path):
    _write(tmp_path, 1)
    current = _write(tmp_path, 3)

    with pytest.raises(ValueError, match="incomplete or inconsistent"):
        discover_complete_local_application_history(tmp_path, current)


def test_local_history_discovery_rejects_folder_message_sequence_mismatch(tmp_path: Path):
    current = _write(tmp_path, 2)
    current.write_text(_message(3), encoding="utf-8")

    with pytest.raises(ValueError, match="does not match message sequence"):
        discover_complete_local_application_history(tmp_path, current)


def test_local_history_discovery_requires_current_message_inside_dossier(tmp_path: Path):
    dossier = tmp_path / "dossier"
    dossier.mkdir()
    current = _write(tmp_path, 1)

    with pytest.raises(ValueError, match="inside the selected dossier root"):
        discover_complete_local_application_history(dossier, current)


def test_local_history_discovery_rejects_scan_limit(tmp_path: Path):
    current = _write(tmp_path, 1)
    (tmp_path / "extra.xml").write_text("<not-a-message/>", encoding="utf-8")

    with pytest.raises(ValueError, match="scan limit"):
        discover_complete_local_application_history(tmp_path, current, max_xml_files=1)


def test_local_history_discovery_rejects_current_message_before_latest_sequence(tmp_path: Path):
    current = _write(tmp_path, 2)
    _write(tmp_path, 3)

    with pytest.raises(ValueError, match="future sequences cannot be used as prior history"):
        discover_complete_local_application_history(tmp_path, current)


def test_rule_engine_can_discover_local_history_without_manual_prior_file_list(tmp_path: Path):
    from open_ectd_validator.v4.rule_engine import validate_v4_ich_rules

    _write(tmp_path, 1)
    current = _write(tmp_path, 2)

    result = validate_v4_ich_rules(
        current,
        target_implementation_guide_version="1.7",
        submission_root=tmp_path,
        discover_local_application_history=True,
    )

    assert {"eCTD4-014", "eCTD4-015"}.issubset(set(result.executed_rule_ids))
    assert not {
        finding.rule_id for finding in result.findings
        if finding.rule_id in {"eCTD4-014", "eCTD4-015"}
    }


def test_rule_engine_discovery_feeds_keyword_definition_history_audit(tmp_path: Path):
    from open_ectd_validator.v4.rule_engine import validate_v4_ich_rules

    _write(tmp_path, 1, keyword_type="type-indication")
    current = _write(tmp_path, 2, keyword_type="type-study")

    result = validate_v4_ich_rules(
        current,
        target_implementation_guide_version="1.7",
        submission_root=tmp_path,
        discover_local_application_history=True,
    )

    assert result.keyword_history_error is None
    assert result.keyword_history_report is not None
    assert result.keyword_history_report.conflict_count == 1
    assert result.keyword_history_report.events[0].kind == "conflicting_sender_definition"


def test_rule_engine_rejects_ambiguous_local_history_discovery_inputs(tmp_path: Path):
    from open_ectd_validator.v4.rule_engine import validate_v4_ich_rules

    current = _write(tmp_path, 1)

    with pytest.raises(ValueError, match="cannot be combined"):
        validate_v4_ich_rules(
            current,
            target_implementation_guide_version="1.7",
            submission_root=tmp_path,
            prior_sequence_numbers=[1],
            discover_local_application_history=True,
        )
