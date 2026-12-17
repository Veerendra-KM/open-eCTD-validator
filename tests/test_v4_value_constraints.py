from __future__ import annotations

import uuid
from pathlib import Path

import pytest

from open_ectd_validator.v4.rule_engine import validate_v4_ich_rules


def _message(*, unit_status="active", context_status="active", priority="1"):
    ids = [str(uuid.uuid4()) for _ in range(5)]
    unit_id, submission_id, application_id, context_id, document_id = ids
    return f"""<?xml version="1.0" encoding="UTF-8"?>
    <PORP_IN000001UV xmlns="urn:hl7-org:v3">
      <controlActProcess><subject><submissionUnit>
        <id root="{unit_id}"/>
        <code code="regional_sub_unit_1" codeSystem="2.16.840.1.113883.3.989.1.1"/>
        <statusCode code="{unit_status}"/>
        <component><priorityNumber value="{priority}"/>
          <contextOfUse>
            <id root="{context_id}"/>
            <code code="ich_2.5" codeSystem="2.16.840.1.113883.3.989.2.2.1.1.1"/>
            <statusCode code="{context_status}"/>
            <referencedBy typeCode="REFR"><keyword><code code="ich_keyword_type_1" codeSystem="2.16.840.1.113883.3.989.2.2.1.2.1"/></keyword></referencedBy>
            <derivedFrom><documentReference><id root="{document_id}"/></documentReference></derivedFrom>
          </contextOfUse>
        </component>
        <componentOf1><sequenceNumber value="1"/>
          <submission><id><item root="{submission_id}"/></id>
            <code code="ich_submission_type_1" codeSystem="2.16.840.1.113883.3.989.1.2"/>
            <componentOf><application>
              <id><item root="{application_id}"/></id>
              <code code="ich_application_type_1" codeSystem="2.16.840.1.113883.3.989.1.3"/>
              <component><document><id root="{document_id}"/>
                <title value="Clinical overview"/>
                <text mediaType="application/pdf" integrityCheckAlgorithm="SHA256">
                  <reference value="m2/clinical.pdf"/>
                  <integrityCheck value="0123456789abcdef"/>
                </text>
              </document></component>
            </application></componentOf>
          </submission>
        </componentOf1>
      </submissionUnit></subject></controlActProcess>
    </PORP_IN000001UV>"""


@pytest.mark.parametrize("value", ["inactive", "unknown", "", "Active"])
def test_context_of_use_rejects_status_values_outside_active_or_suspended(tmp_path: Path, value: str):
    message = tmp_path / "invalid-context-status.xml"
    message.write_text(_message(context_status=value), encoding="utf-8")

    result = validate_v4_ich_rules(message, target_implementation_guide_version="1.7")

    assert "eCTD4-023" in {finding.rule_id for finding in result.findings}


@pytest.mark.parametrize("value", ["suspended", "inactive", ""])
def test_submission_unit_status_must_be_active(tmp_path: Path, value: str):
    message = tmp_path / "invalid-unit-status.xml"
    message.write_text(_message(unit_status=value), encoding="utf-8")

    result = validate_v4_ich_rules(message, target_implementation_guide_version="1.7")

    assert "eCTD4-010" in {finding.rule_id for finding in result.findings}


@pytest.mark.parametrize("value", ["0", "-1", "1000000", "1.5", "abc"])
def test_context_of_use_priority_must_be_integer_in_range(tmp_path: Path, value: str):
    message = tmp_path / "invalid-priority.xml"
    message.write_text(_message(priority=value), encoding="utf-8")

    result = validate_v4_ich_rules(message, target_implementation_guide_version="1.7")

    assert "eCTD4-018" in {finding.rule_id for finding in result.findings}
