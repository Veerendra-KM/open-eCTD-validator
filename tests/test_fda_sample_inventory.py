from __future__ import annotations

import hashlib
import json
from zipfile import ZIP_DEFLATED, ZipFile

from open_ectd_validator.v4.fda_sample_archive import inspect_fda_sample_archive
from open_ectd_validator.v4.fda_sample_inventory import (
    FDA_SAMPLE_INVENTORY_SCHEMA,
    export_fda_sample_inventory_json,
)


def _message():
    return b"""<?xml version="1.0" encoding="UTF-8"?>
<rps:RPS xmlns:rps="urn:hl7-org:v3">
  <rps:id root="message-42"/>
  <rps:controlActProcess><rps:subject><rps:submissionUnit>
    <rps:id root="unit-42"/>
    <rps:code code="unit-type-a" codeSystem="unit-type-system"/>
    <rps:componentOf1><rps:sequenceNumber value="12"/>
      <rps:submission><rps:id><rps:item root="11111111-1111-4111-8111-111111111111"/>
        <rps:item root="2.16.840.1.113883.3.989.5.1.2.2.1.16.1" extension="0012"/>
      </rps:id><rps:code code="submission-type-a" codeSystem="submission-type-system"/></rps:submission>
    </rps:componentOf1>
    <rps:component><rps:application><rps:id root="app-42"/></rps:application></rps:component>
  </rps:submissionUnit></rps:subject></rps:controlActProcess>
</rps:RPS>"""


def test_json_inventory_export_is_deterministic_and_preserves_evidence(tmp_path):
    archive = tmp_path / "official-sample.zip"
    xml = _message()
    with ZipFile(archive, "w", ZIP_DEFLATED) as output:
        output.writestr("sample-42/submissionunit.xml", xml)
        output.writestr("sample-42/notes.txt", "sample notes")

    inspection = inspect_fda_sample_archive(archive)
    first = export_fda_sample_inventory_json(
        inspection, tmp_path / "inventory-one.json"
    ).read_bytes()
    second = export_fda_sample_inventory_json(
        inspection, tmp_path / "inventory-two.json"
    ).read_bytes()

    assert first == second
    payload = json.loads(first)
    assert payload["schema"] == FDA_SAMPLE_INVENTORY_SCHEMA
    inventory = payload["inventory"]
    assert inventory["archive_sha256"] == hashlib.sha256(archive.read_bytes()).hexdigest()
    assert inventory["counts"]["submission_declarations"] == 1
    member = next(item for item in inventory["members"] if item["artifact_type"] == "submissionunit_xml")
    assert member["sha256"] == hashlib.sha256(xml).hexdigest()
    declaration = inventory["messages"][0]["declarations"][0]
    assert declaration["declaration_index"] == 0
    assert len(declaration["identifiers"]) == 2
    assert declaration["activity_start_classification"] == "not_evaluable"
    assert inventory["interpretation_boundary"]["sample_content_is_normative"] is False


def test_json_inventory_export_rejects_non_inspection_input(tmp_path):
    import pytest

    with pytest.raises(TypeError, match="FDAArchiveInspection"):
        export_fda_sample_inventory_json({}, tmp_path / "invalid.json")
