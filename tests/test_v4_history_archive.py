from __future__ import annotations

from pathlib import Path

import pytest

from open_ectd_validator.v4.application_history_discovery import (
    discover_complete_local_application_history,
)
from open_ectd_validator.v4.history_archive import archive_discovered_application_history
from open_ectd_validator.v4.application_history import V4JsonlSnapshotStore


def _write_message(root: Path, sequence: int) -> Path:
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
        <componentOf><application><id><item root="application-1"/></id></application></componentOf>
      </submission>
    </componentOf1>
  </submissionUnit></subject></controlActProcess>
</PORP_IN000001UV>""",
        encoding="utf-8",
    )
    return path


def test_archive_discovered_history_persists_verified_snapshots_idempotently(tmp_path: Path):
    _write_message(tmp_path, 1)
    current = _write_message(tmp_path, 2)
    inventory = discover_complete_local_application_history(tmp_path, current)
    store_path = tmp_path / "audit" / "application-history.jsonl"

    first = archive_discovered_application_history(inventory, store_path)
    second = archive_discovered_application_history(inventory, store_path)

    assert first.snapshots_appended == 2
    assert first.snapshots_already_present == 0
    assert second.snapshots_appended == 0
    assert second.snapshots_already_present == 2
    assert second.total_snapshots_for_application == 2
    assert len(V4JsonlSnapshotStore(store_path).read_all()) == 2


def test_archive_rejects_inventory_changed_after_discovery(tmp_path: Path):
    _write_message(tmp_path, 1)
    current = _write_message(tmp_path, 2)
    inventory = discover_complete_local_application_history(tmp_path, current)
    current.write_text("<broken/>", encoding="utf-8")

    with pytest.raises(ValueError):
        archive_discovered_application_history(inventory, tmp_path / "history.jsonl")
