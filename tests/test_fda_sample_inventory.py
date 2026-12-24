from __future__ import annotations

import hashlib
import json
from zipfile import ZIP_DEFLATED, ZipFile

from open_ectd_validator.v4.fda_sample_archive import (
    FDAArchiveInspection,
    FDAArchiveIssue,
    inspect_fda_sample_archive,
)
from open_ectd_validator.v4 import (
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



def test_inventory_exposes_exact_code_diagnostic_enrichment(tmp_path):
    archive = tmp_path / "malformed-sample.zip"
    with ZipFile(archive, "w", ZIP_DEFLATED) as output:
        output.writestr("sample-b/submissionunit.xml", b"<not-closed>")

    inspection = inspect_fda_sample_archive(archive)
    payload = inspection.to_dict()
    issue = payload["issues"][0]
    enriched = payload["issue_diagnostics"]

    assert issue["code"] == "MESSAGE_PARSE_FAILED"
    assert issue["diagnostic_knowledge"]["status"] == "matched"
    assert len(enriched) == 1
    assert enriched[0]["issue_index"] == 0
    assert enriched[0]["issue_code"] == "MESSAGE_PARSE_FAILED"
    assert enriched[0]["match_status"] == "matched"
    assert enriched[0]["diagnostic"]["code"] == "MESSAGE_PARSE_FAILED"
    assert enriched[0]["diagnostic"]["remediation"]
    assert enriched[0]["diagnostic"]["source_references"]


def test_inventory_keeps_unknown_issue_codes_explicitly_unmapped():
    inspection = FDAArchiveInspection(
        archive_filename="sample.zip",
        archive_size_bytes=0,
        archive_sha256="0" * 64,
        members=(),
        messages=(),
        issues=(FDAArchiveIssue("UNREGISTERED_TEST_CODE", "Unknown issue"),),
    )

    enriched = inspection.to_dict()["issue_diagnostics"]

    assert enriched == [{
        "issue_index": 0,
        "issue_code": "UNREGISTERED_TEST_CODE",
        "match_status": "unmapped",
        "diagnostic": None,
    }]
