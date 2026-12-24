from __future__ import annotations

import hashlib
from zipfile import ZIP_DEFLATED, ZipFile

from open_ectd_validator.v4.fda_sample_archive import inspect_fda_sample_archive


def _message(*, message_id="message-1", sequence="1", app="app-123"):
    return f"""<?xml version="1.0" encoding="UTF-8"?>
<rps:RPS xmlns:rps="urn:hl7-org:v3">
  <rps:id root="{message_id}"/>
  <rps:controlActProcess>
    <rps:subject>
      <rps:submissionUnit>
        <rps:id root="unit-1"/>
        <rps:code code="unit-type-a" codeSystem="unit-type-system"/>
        <rps:componentOf1>
          <rps:sequenceNumber value="{sequence}"/>
          <rps:submission>
            <rps:id>
              <rps:item root="11111111-1111-4111-8111-111111111111"/>
              <rps:item root="2.16.840.1.113883.3.989.5.1.2.2.1.16.1" extension="0007"/>
            </rps:id>
            <rps:code code="submission-type-a" codeSystem="submission-type-system"/>
          </rps:submission>
          <rps:submission>
            <rps:id root="22222222-2222-4222-8222-222222222222"/>
            <rps:code code="submission-type-b" codeSystem="submission-type-system"/>
          </rps:submission>
        </rps:componentOf1>
        <rps:component>
          <rps:application><rps:id root="{app}"/></rps:application>
        </rps:component>
      </rps:submissionUnit>
    </rps:subject>
  </rps:controlActProcess>
</rps:RPS>
"""


def test_archive_inspection_hashes_members_and_preserves_grouped_declarations(tmp_path):
    archive = tmp_path / "fda-samples.zip"
    xml = _message().encode()
    with ZipFile(archive, "w", ZIP_DEFLATED) as output:
        output.writestr("sample-a/submissionunit.xml", xml)
        output.writestr("sample-a/readme.txt", "sample notes")

    report = inspect_fda_sample_archive(archive)

    assert report.archive_sha256 == hashlib.sha256(archive.read_bytes()).hexdigest()
    assert report.counts == {
        "archive_members": 2,
        "submissionunit_xml_files": 1,
        "parsed_messages": 1,
        "parse_errors": 0,
        "submission_declarations": 2,
    }
    message = report.messages[0]
    assert message.sample_id == "sample-a"
    assert message.message_id == "message-1"
    assert message.sequence_number == 1
    assert message.application_id == "app-123"
    assert [item.declaration_index for item in message.declarations] == [0, 1]
    assert message.declarations[0].identifiers == (
        {"root": "11111111-1111-4111-8111-111111111111", "extension": None},
        {"root": "2.16.840.1.113883.3.989.5.1.2.2.1.16.1", "extension": "0007"},
    )
    assert message.declarations[0].activity_start_classification == "not_evaluable"
    assert message.declarations[0].source_xpath


def test_archive_inspection_records_malformed_submissionunit_xml(tmp_path):
    archive = tmp_path / "broken.zip"
    with ZipFile(archive, "w", ZIP_DEFLATED) as output:
        output.writestr("sample-b/submissionunit.xml", b"<not-closed>")

    report = inspect_fda_sample_archive(archive)

    assert report.counts["parse_errors"] == 1
    assert report.counts["submission_declarations"] == 0
    assert report.messages[0].parse_status == "parse_error"
    assert "MESSAGE_PARSE_FAILED" in {issue.code for issue in report.issues}


def test_archive_inspection_rejects_unsafe_member_paths(tmp_path):
    archive = tmp_path / "unsafe.zip"
    with ZipFile(archive, "w", ZIP_DEFLATED) as output:
        output.writestr("../outside.txt", "not extracted")
        output.writestr("sample\\\\..\\\\outside.txt", "not extracted")
        output.writestr("sample-c/readme.txt", "safe")

    report = inspect_fda_sample_archive(archive)

    assert "UNSAFE_ARCHIVE_PATH" in {issue.code for issue in report.issues}
    assert [member.path for member in report.members] == ["sample-c/readme.txt"]


def test_archive_inspection_keeps_nested_archives_explicitly_uninspected(tmp_path):
    archive = tmp_path / "nested.zip"
    with ZipFile(archive, "w", ZIP_DEFLATED) as output:
        output.writestr("sample-d/inner.zip", b"not expanded")

    report = inspect_fda_sample_archive(archive)

    assert report.members[0].artifact_type == "nested_archive"
    assert report.members[0].parse_status == "not_inspected"



def test_archive_issue_records_are_enriched_from_exact_diagnostic_codes(tmp_path):
    archive = tmp_path / "unsafe-enriched.zip"
    with ZipFile(archive, "w", ZIP_DEFLATED) as output:
        output.writestr("../outside.txt", "not extracted")

    report = inspect_fda_sample_archive(archive)
    issue = report.to_dict()["issues"][0]

    assert issue["code"] == "UNSAFE_ARCHIVE_PATH"
    assert issue["diagnostic_knowledge"]["status"] == "matched"
    assert issue["diagnostic_knowledge"]["code"] == "UNSAFE_ARCHIVE_PATH"
    assert issue["diagnostic_knowledge"]["remediation"]
    assert issue["message"].startswith("Archive member path")
