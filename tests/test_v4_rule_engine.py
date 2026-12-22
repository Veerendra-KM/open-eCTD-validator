from __future__ import annotations

import hashlib
import re
import uuid
from pathlib import Path

from open_ectd_validator.v4.rule_engine import (
    load_v4_rule_catalog,
    validate_v4_ich_rules,
)


def _valid_message(document_path="m2/clinical.pdf", *, status="active", priority="1"):
    unit_id = str(uuid.uuid4())
    submission_id = str(uuid.uuid4())
    application_id = str(uuid.uuid4())
    context_id = str(uuid.uuid4())
    document_id = str(uuid.uuid4())
    return f"""<?xml version="1.0" encoding="UTF-8"?>
    <PORP_IN000001UV xmlns="urn:hl7-org:v3">
      <controlActProcess><subject><submissionUnit>
        <id root="{unit_id}"/>
        <code code="regional_sub_unit_1" codeSystem="2.16.840.1.113883.3.989.1.1"/>
        <statusCode code="active"/>
        <component><priorityNumber value="{priority}"/>
          <contextOfUse>
            <id root="{context_id}"/>
            <code code="ich_2.5" codeSystem="2.16.840.1.113883.3.989.2.2.1.1.1"/>
            <statusCode code="{status}"/>
            <referencedBy typeCode="REFR"><keyword><code code="ich_keyword_type_1" codeSystem="2.16.840.1.113883.3.989.2.2.1.2.1"/></keyword></referencedBy>
            <derivedFrom><documentReference><id root="{document_id}"/></documentReference></derivedFrom>
          </contextOfUse>
        </component>
        <componentOf1>
          <sequenceNumber value="1"/>
          <submission>
            <id><item root="{submission_id}"/></id>
            <code code="ich_submission_type_1" codeSystem="2.16.840.1.113883.3.989.1.2"/>
            <componentOf><application>
              <id><item root="{application_id}"/></id>
              <code code="ich_application_type_1" codeSystem="2.16.840.1.113883.3.989.1.3"/>
              <component><document>
                <id root="{document_id}"/>
                <title value="Clinical overview"/>
                <text mediaType="application/pdf" integrityCheckAlgorithm="SHA256">
                  <reference value="{document_path}"/>
                  <integrityCheck value="0123456789abcdef"/>
                </text>
              </document></component>
            </application></componentOf>
          </submission>
        </componentOf1>
      </submissionUnit></subject></controlActProcess>
    </PORP_IN000001UV>"""


def test_rule_catalog_records_source_version_and_explicit_release_boundary():
    payload, rules = load_v4_rule_catalog()

    assert payload["source_guide_version"] == "1.7"
    assert payload["target_release_baseline"] == "1.7"
    assert payload["release_verification"] == "verified_against_ich_v1_7_uploaded_official_package"
    assert len(rules) == 85
    assert "eCTD4-051" in {rule.rule_id for rule in rules}


def test_ich_rule_engine_executes_core_rules_on_valid_message(tmp_path: Path):
    package = tmp_path / "package"
    sequence_folder = package / "1"
    (sequence_folder / "m2").mkdir(parents=True)
    document_bytes = b"%PDF-1.7 test"
    (sequence_folder / "m2" / "clinical.pdf").write_bytes(document_bytes)
    message = sequence_folder / "submissionunit.xml"
    xml = _valid_message().replace(
        "0123456789abcdef", hashlib.sha256(document_bytes).hexdigest()
    )
    message.write_text(xml, encoding="utf-8")
    (sequence_folder / "sha256.txt").write_text(
        f"{hashlib.sha256(message.read_bytes()).hexdigest()}  submissionunit.xml\n",
        encoding="utf-8",
    )

    result = validate_v4_ich_rules(
        message,
        target_implementation_guide_version="1.7",
        submission_root=package,
    )

    assert result.findings == ()
    assert result.passed
    assert result.source_guide_version == "1.7"
    assert result.release_verification == "verified_against_ich_v1_7_uploaded_official_package"
    assert "eCTD4-051" in result.executed_rule_ids
    assert "eCTD4-014" in result.skipped_rule_ids
    assert result.schema_validated_separately is False
    assert result.coverage_status == "partial"


def test_ich_rule_engine_identifies_core_business_rule_failures(tmp_path: Path):
    message = tmp_path / "submissionunit.xml"
    message.write_text(_valid_message(document_path=""), encoding="utf-8")

    result = validate_v4_ich_rules(
        message, target_implementation_guide_version="1.7"
    )
    triggered = {finding.rule_id for finding in result.findings}

    assert "eCTD4-050" in triggered
    assert "eCTD4-051" not in triggered
    assert "eCTD4-051" in result.skipped_rule_ids
    assert not result.passed


def test_ich_rule_engine_checks_local_document_path_and_rejects_escape(tmp_path: Path):
    package = tmp_path / "package"
    sequence_folder = package / "1"
    sequence_folder.mkdir(parents=True)
    outside = tmp_path / "outside.pdf"
    outside.write_bytes(b"not in package")
    message = sequence_folder / "submissionunit.xml"
    message.write_text(
        _valid_message(document_path="../../outside.pdf"), encoding="utf-8"
    )
    (sequence_folder / "sha256.txt").write_text(
        f"{hashlib.sha256(message.read_bytes()).hexdigest()}  submissionunit.xml\n",
        encoding="utf-8",
    )

    result = validate_v4_ich_rules(
        message,
        target_implementation_guide_version="1.7",
        submission_root=package,
    )

    assert "eCTD4-051" in {finding.rule_id for finding in result.findings}


def test_package_validator_eCTD4_051_rejects_missing_and_symlinked_documents(tmp_path: Path):
    from open_ectd_validator.v4.package_validation import validate_v4_submission_package

    # Missing references and symbolic-link traversal are both invalid even
    # when the message and its sequence-folder checksum file are present.
    for case in ("missing", "symlink"):
        package = tmp_path / case / "package"
        sequence_folder = package / "1"
        sequence_folder.mkdir(parents=True)
        if case == "symlink":
            outside = tmp_path / case / "outside.pdf"
            outside.write_bytes(b"outside package")
            (sequence_folder / "m2").mkdir()
            (sequence_folder / "m2" / "clinical.pdf").symlink_to(outside)
        message = sequence_folder / "submissionunit.xml"
        message.write_text(_valid_message(), encoding="utf-8")
        (sequence_folder / "sha256.txt").write_text(
            f"{hashlib.sha256(message.read_bytes()).hexdigest()}  submissionunit.xml\n",
            encoding="utf-8",
        )

        findings = validate_v4_submission_package(package, message)
        assert "eCTD4-051" in {finding.rule_id for finding in findings}, case


def test_ich_rule_engine_reports_well_formed_xml_failure(tmp_path: Path):
    message = tmp_path / "broken.xml"
    message.write_text("<submissionUnit>", encoding="utf-8")

    result = validate_v4_ich_rules(
        message, target_implementation_guide_version="1.7"
    )

    assert result.findings[0].rule_id == "eCTD4-001"
    assert result.error_count == 1


def test_package_validator_accepts_matching_document_sha256_bytes(tmp_path: Path):
    from open_ectd_validator.v4.package_validation import validate_v4_submission_package

    package = tmp_path / "package"
    sequence_folder = package / "1"
    document_bytes = b"verified clinical document bytes"
    document = sequence_folder / "m2" / "clinical.pdf"
    document.parent.mkdir(parents=True)
    document.write_bytes(document_bytes)

    message = sequence_folder / "submissionunit.xml"
    message.write_text(
        _valid_message().replace(
            "0123456789abcdef", hashlib.sha256(document_bytes).hexdigest()
        ),
        encoding="utf-8",
    )
    (sequence_folder / "sha256.txt").write_text(
        f"{hashlib.sha256(message.read_bytes()).hexdigest()}  submissionunit.xml\n",
        encoding="utf-8",
    )

    findings = validate_v4_submission_package(package, message)
    assert "eCTD4-064" not in {finding.rule_id for finding in findings}
    assert "eCTD4-062" not in {finding.rule_id for finding in findings}


def test_package_validator_isolates_document_checksum_mismatch_from_submission_checksum(tmp_path: Path):
    from open_ectd_validator.v4.package_validation import validate_v4_submission_package

    package = tmp_path / "package"
    sequence_folder = package / "1"
    document_bytes = b"actual clinical document bytes"
    document = sequence_folder / "m2" / "clinical.pdf"
    document.parent.mkdir(parents=True)
    document.write_bytes(document_bytes)

    message = sequence_folder / "submissionunit.xml"
    message.write_text(
        _valid_message().replace(
            "0123456789abcdef", hashlib.sha256(b"different document bytes").hexdigest()
        ),
        encoding="utf-8",
    )
    (sequence_folder / "sha256.txt").write_text(
        f"{hashlib.sha256(message.read_bytes()).hexdigest()}  submissionunit.xml\n",
        encoding="utf-8",
    )

    findings = validate_v4_submission_package(package, message)
    triggered = {finding.rule_id for finding in findings}
    assert "eCTD4-064" in triggered
    assert "eCTD4-062" not in triggered


def test_package_validator_accepts_uppercase_document_sha256_hex(tmp_path: Path):
    from open_ectd_validator.v4.package_validation import validate_v4_submission_package

    package = tmp_path / "package"
    sequence_folder = package / "1"
    document_bytes = b"uppercase checksum fixture"
    document = sequence_folder / "m2" / "clinical.pdf"
    document.parent.mkdir(parents=True)
    document.write_bytes(document_bytes)

    message = sequence_folder / "submissionunit.xml"
    checksum = hashlib.sha256(document_bytes).hexdigest().upper()
    message.write_text(
        _valid_message().replace("0123456789abcdef", checksum),
        encoding="utf-8",
    )
    (sequence_folder / "sha256.txt").write_text(
        f"{hashlib.sha256(message.read_bytes()).hexdigest()}  submissionunit.xml\n",
        encoding="utf-8",
    )

    findings = validate_v4_submission_package(package, message)
    assert "eCTD4-064" not in {finding.rule_id for finding in findings}
    assert "eCTD4-062" not in {finding.rule_id for finding in findings}


def test_package_validator_rejects_non_sha256_document_algorithm(tmp_path: Path):
    from open_ectd_validator.v4.package_validation import validate_v4_submission_package

    package = tmp_path / "package"
    sequence_folder = package / "1"
    document_bytes = b"verified clinical document bytes"
    document = sequence_folder / "m2" / "clinical.pdf"
    document.parent.mkdir(parents=True)
    document.write_bytes(document_bytes)

    xml = _valid_message().replace(
        "0123456789abcdef", hashlib.sha256(document_bytes).hexdigest()
    ).replace('integrityCheckAlgorithm="SHA256"', 'integrityCheckAlgorithm="MD5"')
    message = sequence_folder / "submissionunit.xml"
    message.write_text(xml, encoding="utf-8")
    (sequence_folder / "sha256.txt").write_text(
        f"{hashlib.sha256(message.read_bytes()).hexdigest()}  submissionunit.xml\n",
        encoding="utf-8",
    )

    findings = validate_v4_submission_package(package, message)
    assert "eCTD4-064" in {finding.rule_id for finding in findings}


def test_package_validator_flags_submission_and_document_checksum_mismatches(tmp_path: Path):
    from open_ectd_validator.v4.package_validation import validate_v4_submission_package

    package = tmp_path / "package"
    sequence_folder = package / "1"
    (sequence_folder / "m2").mkdir(parents=True)
    (sequence_folder / "m2" / "clinical.pdf").write_bytes(b"actual document bytes")
    message = sequence_folder / "submissionunit.xml"
    message.write_text(_valid_message(), encoding="utf-8")
    (sequence_folder / "sha256.txt").write_text(
        f"{'0' * 64}  submissionunit.xml\n", encoding="utf-8"
    )

    findings = validate_v4_submission_package(package, message)
    triggered = {finding.rule_id for finding in findings}

    assert "eCTD4-062" in triggered
    assert "eCTD4-064" in triggered


def test_package_validator_enforces_ich_filename_and_folder_limits(tmp_path: Path):
    from open_ectd_validator.v4.package_validation import validate_v4_submission_package

    package = tmp_path / "package"
    sequence_folder = package / "1"
    long_folder = "f" * 65
    long_name = "d" * 61 + ".pdf"
    target = sequence_folder / long_folder / long_name
    target.parent.mkdir(parents=True)
    target.write_bytes(b"file")
    message = sequence_folder / "submissionunit.xml"
    xml = _valid_message(document_path=f"{long_folder}/{long_name}")
    message.write_text(xml, encoding="utf-8")
    (sequence_folder / "sha256.txt").write_text(
        f"{hashlib.sha256(message.read_bytes()).hexdigest()}  submissionunit.xml\n",
        encoding="utf-8",
    )

    findings = validate_v4_submission_package(package, message)
    triggered = {finding.rule_id for finding in findings}

    assert "eCTD4-065" in triggered
    assert "eCTD4-066" in triggered


def _package_path_length_findings(tmp_path: Path, third_folder_length: int):
    from open_ectd_validator.v4.package_validation import validate_v4_submission_package

    package = tmp_path / "package"
    sequence_folder = package / "1"
    reference_path = "/".join(["a" * 64, "b" * 64, "c" * third_folder_length, "file.pdf"])
    document = sequence_folder / reference_path
    document.parent.mkdir(parents=True)
    document.write_bytes(b"document bytes")
    message = sequence_folder / "submissionunit.xml"
    message.write_text(_valid_message(document_path=reference_path), encoding="utf-8")
    (sequence_folder / "sha256.txt").write_text(
        f"{hashlib.sha256(message.read_bytes()).hexdigest()}  submissionunit.xml\n",
        encoding="utf-8",
    )
    return validate_v4_submission_package(package, message)


def test_ectd4_067_accepts_180_character_reference_path_including_first_level_folder(tmp_path: Path):
    # 64 + 1 + 64 + 1 + 41 + 1 + 8 = 180 characters.
    findings = _package_path_length_findings(tmp_path, 41)

    assert "eCTD4-067" not in {finding.rule_id for finding in findings}


def test_ectd4_067_rejects_reference_path_over_180_characters(tmp_path: Path):
    # Increasing the third folder by one makes the reference path 181 characters.
    findings = _package_path_length_findings(tmp_path, 42)

    assert "eCTD4-067" in {finding.rule_id for finding in findings}

def test_v1_7_catalog_has_all_85_unique_appendix_rule_ids():
    _payload, rules = load_v4_rule_catalog()
    ids = [rule.rule_id for rule in rules]
    assert len(ids) == 85
    assert len(set(ids)) == 85
    assert {f"eCTD4-{number:03d}" for number in range(1, 86)} - set(ids) == set()


def test_v1_7_keyword_definition_rules_and_study_id_title_format(tmp_path: Path):
    message = tmp_path / "keyword-definition.xml"
    xml = _valid_message().replace(
        "</application>",
        """<referencedBy><keywordDefinition>
          <code code="ich_keyword_type_8" codeSystem="2.16.840.1.113883.3.989.2.2.1.5.2"/>
          <statusCode code="active"/>
          <value><item code="STUDY1" codeSystem="2.16.840.1.113883.3">
            <displayName value="Study001_$Title A"/>
          </item></value>
        </keywordDefinition></referencedBy></application>""",
    )
    message.write_text(xml, encoding="utf-8")
    result = validate_v4_ich_rules(message, target_implementation_guide_version="1.7")
    assert not {finding.rule_id for finding in result.findings} & {
        "eCTD4-052", "eCTD4-054", "eCTD4-056", "eCTD4-057",
        "eCTD4-058", "eCTD4-073", "eCTD4-083",
    }


def test_v1_7_keyword_definition_invalid_study_format_and_oid_are_reported(tmp_path: Path):
    message = tmp_path / "bad-keyword-definition.xml"
    xml = _valid_message().replace(
        "</application>",
        """<referencedBy><keywordDefinition>
          <code code="ich_keyword_type_8" codeSystem="not-an-oid"/>
          <statusCode code="active"/>
          <value><item code="STUDY1" codeSystem="2.16.840.1.113883.3">
            <displayName value="StudyWithoutSeparator"/>
          </item></value>
        </keywordDefinition></referencedBy></application>""",
    )
    message.write_text(xml, encoding="utf-8")
    result = validate_v4_ich_rules(message, target_implementation_guide_version="1.7")
    triggered = {finding.rule_id for finding in result.findings}
    assert "eCTD4-073" in triggered
    assert "eCTD4-083" in triggered


def test_v1_7_detects_document_not_referenced_by_context(tmp_path: Path):
    message = tmp_path / "orphan-document.xml"
    xml = _valid_message().replace(
        '<id root="', '<id root="', 1
    )
    # Change only the Document Reference identifier, not the Document id.
    import re
    xml = re.sub(
        r'(<documentReference><id root=")[^"]+',
        r'\g<1>unreferenced-document',
        xml,
    )
    message.write_text(xml, encoding="utf-8")
    result = validate_v4_ich_rules(message, target_implementation_guide_version="1.7")
    assert "eCTD4-082" in {finding.rule_id for finding in result.findings}


def test_v1_7_detects_duplicate_keyword_types_and_document_update_conflict(tmp_path: Path):
    message = tmp_path / "duplicate-keyword-update-conflict.xml"
    xml = _valid_message().replace(
        "</referencedBy>",
        """<keyword><code code="ich_keyword_type_1" codeSystem="2.16.840.1.113883.3.989.2.2.1.2.1"/></keyword></referencedBy>""",
        1,
    )
    xml = xml.replace(
        "<document>",
        '<document updateMode="R">',
    )
    message.write_text(xml, encoding="utf-8")
    result = validate_v4_ich_rules(message, target_implementation_guide_version="1.7")
    triggered = {finding.rule_id for finding in result.findings}
    # Type-aware eCTD4-072 requires the selected ICH CV package to resolve
    # keyword types; without it the engine must report the rule as skipped.
    assert "eCTD4-072" not in triggered
    assert "eCTD4-072" in result.skipped_rule_ids
    assert "eCTD4-085" in triggered


def test_v1_7_checks_sequence_cardinality_and_priority_cardinality(tmp_path: Path):
    message = tmp_path / "duplicate-cardinality.xml"
    xml = _valid_message().replace(
        '<priorityNumber value="1"/>',
        '<priorityNumber value="1"/><priorityNumber value="2"/>',
    ).replace(
        '<sequenceNumber value="1"/>',
        '<sequenceNumber value="1"/><sequenceNumber value="2"/>',
    )
    message.write_text(xml, encoding="utf-8")
    result = validate_v4_ich_rules(message, target_implementation_guide_version="1.7")
    triggered = {finding.rule_id for finding in result.findings}
    assert "eCTD4-016" in triggered
    assert "eCTD4-019" in triggered


def test_v1_7_partial_oid_checks_are_executed_and_reported_as_partial(tmp_path: Path):
    message = tmp_path / "invalid-oids.xml"
    xml = _valid_message().replace(
        'codeSystem="2.16.840.1.113883.3.989.1.1"',
        'codeSystem="not-an-oid"',
    ).replace(
        'codeSystem="2.16.840.1.113883.3.989.1.2"',
        'codeSystem="not-an-oid"',
    )
    message.write_text(xml, encoding="utf-8")
    result = validate_v4_ich_rules(message, target_implementation_guide_version="1.7")
    triggered = {finding.rule_id for finding in result.findings}
    assert "eCTD4-009" in triggered
    assert "eCTD4-037" in triggered
    assert "eCTD4-009" in result.partial_rule_ids
    assert result.coverage_status == "partial"


def test_v1_7_document_checksum_syntax_is_checked_separately_from_package_bytes(tmp_path: Path):
    message = tmp_path / "checksum-syntax.xml"
    message.write_text(_valid_message(), encoding="utf-8")
    result = validate_v4_ich_rules(message, target_implementation_guide_version="1.7")
    assert "eCTD4-049" in {finding.rule_id for finding in result.findings}
    assert "eCTD4-049" in result.executed_rule_ids


def test_v1_7_schema_valid_fixture_passes_selected_message_rule_checks():
    fixture = Path(__file__).parent / "fixtures" / "v4_0" / "ich_v17_valid_message.xml"
    result = validate_v4_ich_rules(fixture, target_implementation_guide_version="1.7")
    assert result.findings == ()
    assert "eCTD4-017" in result.executed_rule_ids
    assert "eCTD4-019" in result.executed_rule_ids


def test_v1_7_study_id_title_requires_exactly_one_separator_and_two_values(tmp_path: Path):
    malformed_values = (
        "Study1_Title",
        "Study1_$Title_$Extra",
        "_$StudyTitle",
        "Study1_$   ",
        "   _$StudyTitle",
    )
    for index, display_name in enumerate(malformed_values):
        message = tmp_path / f"malformed-study-keyword-{index}.xml"
        xml = _valid_message().replace(
            "</application>",
            f'''<referencedBy><keywordDefinition>
              <code code="ich_keyword_type_8" codeSystem="2.16.840.1.113883.3.989.2.2.1.5.2"/>
              <statusCode code="active"/>
              <value><item code="STUDY{index}" codeSystem="2.16.840.1.113883.3">
                <displayName value="{display_name}"/>
              </item></value>
            </keywordDefinition></referencedBy></application>''',
        )
        message.write_text(xml, encoding="utf-8")
        result = validate_v4_ich_rules(message, target_implementation_guide_version="1.7")
        assert "eCTD4-073" in {finding.rule_id for finding in result.findings}, display_name


def test_v1_7_study_id_title_allows_spaces_inside_title(tmp_path: Path):
    message = tmp_path / "valid-study-keyword.xml"
    xml = _valid_message().replace(
        "</application>",
        '''<referencedBy><keywordDefinition>
          <code code="ich_keyword_type_8" codeSystem="2.16.840.1.113883.3.989.2.2.1.5.2"/>
          <statusCode code="active"/>
          <value><item code="STUDY001" codeSystem="2.16.840.1.113883.3">
            <displayName value="Study0001_$A Clinical Study Title"/>
          </item></value>
        </keywordDefinition></referencedBy></application>''',
    )
    message.write_text(xml, encoding="utf-8")
    result = validate_v4_ich_rules(message, target_implementation_guide_version="1.7")
    assert "eCTD4-073" not in {finding.rule_id for finding in result.findings}



def test_package_validator_enforces_ich_folder_path_allowable_characters(tmp_path: Path):
    from open_ectd_validator.v4.package_validation import validate_v4_submission_package

    cases = (
        ("m2/$-_+!'()/clinical.pdf", False, True),
        ("m2/bad#folder/clinical.pdf", True, True),
        ("m2/23-qos/clinical*file.pdf", True, True),
        ("m2/bad.folder/clinical.pdf", True, True),
        ("m2/bad#missing/absent.pdf", True, False),
    )
    for index, (document_path, should_flag, create_document) in enumerate(cases):
        package = tmp_path / f"package-{index}"
        sequence_folder = package / "1"
        target = sequence_folder / Path(*document_path.split("/"))
        if create_document:
            target.parent.mkdir(parents=True)
            target.write_bytes(b"document")
        else:
            sequence_folder.mkdir(parents=True)
        message = sequence_folder / "submissionunit.xml"
        message.write_text(_valid_message(document_path=document_path), encoding="utf-8")
        (sequence_folder / "sha256.txt").write_text(
            f"{hashlib.sha256(message.read_bytes()).hexdigest()}  submissionunit.xml\n",
            encoding="utf-8",
        )

        findings = validate_v4_submission_package(package, message)
        has_character_finding = any(item.rule_id == "eCTD4-074" for item in findings)
        assert has_character_finding is should_flag, document_path



def test_v1_7_checksum_rule_accepts_sha256_hex_and_rejects_malformed_values(tmp_path: Path):
    valid = tmp_path / "valid-checksum.xml"
    valid.write_text(
        _valid_message().replace("0123456789abcdef", "a" * 64),
        encoding="utf-8",
    )
    valid_result = validate_v4_ich_rules(
        valid, target_implementation_guide_version="1.7"
    )
    assert "eCTD4-049" not in {item.rule_id for item in valid_result.findings}
    assert "eCTD4-049" in valid_result.executed_rule_ids

    invalid = tmp_path / "invalid-checksum.xml"
    invalid.write_text(
        _valid_message().replace("0123456789abcdef", "g" * 64),
        encoding="utf-8",
    )
    invalid_result = validate_v4_ich_rules(
        invalid, target_implementation_guide_version="1.7"
    )
    assert "eCTD4-049" in {item.rule_id for item in invalid_result.findings}


def test_v1_7_package_inventory_flags_unassociated_files_and_honours_region_allowlist(tmp_path: Path):
    from open_ectd_validator.v4.package_validation import validate_v4_submission_package

    package = tmp_path / "package"
    sequence_folder = package / "1"
    (sequence_folder / "m2").mkdir(parents=True)
    (sequence_folder / "m2" / "clinical.pdf").write_bytes(b"clinical document")
    (sequence_folder / "regional-index.xml").write_text("<index/>", encoding="utf-8")
    message = sequence_folder / "submissionunit.xml"
    message.write_text(
        _valid_message(document_path="m2/clinical.pdf").replace(
            "0123456789abcdef", "a" * 64
        ),
        encoding="utf-8",
    )
    (sequence_folder / "sha256.txt").write_text(
        f"{hashlib.sha256(message.read_bytes()).hexdigest()}  submissionunit.xml\n",
        encoding="utf-8",
    )

    findings = validate_v4_submission_package(package, message)
    unassociated = [item for item in findings if item.rule_id == "eCTD4-069"]
    assert len(unassociated) == 1
    assert "regional-index.xml" in unassociated[0].message

    allowed = validate_v4_submission_package(
        package, message, allowed_package_files=("1/regional-index.xml",)
    )
    assert not any(item.rule_id == "eCTD4-069" for item in allowed)


def test_v1_7_package_inventory_allowlist_rejects_parent_paths(tmp_path: Path):
    from open_ectd_validator.v4.package_validation import validate_v4_submission_package

    package = tmp_path / "package"
    sequence_folder = package / "1"
    (sequence_folder / "m2").mkdir(parents=True)
    (sequence_folder / "m2" / "clinical.pdf").write_bytes(b"clinical document")
    (sequence_folder / "m2" / "reviewer-note.txt").write_text("unassociated", encoding="utf-8")
    message = sequence_folder / "submissionunit.xml"
    message.write_text(_valid_message(), encoding="utf-8")
    (sequence_folder / "sha256.txt").write_text(
        f"{hashlib.sha256(message.read_bytes()).hexdigest()}  submissionunit.xml\n",
        encoding="utf-8",
    )

    findings = validate_v4_submission_package(
        package, message, allowed_package_files=("../1/m2/reviewer-note.txt",)
    )
    unassociated = [item for item in findings if item.rule_id == "eCTD4-069"]
    assert len(unassociated) == 1
    assert "m2/reviewer-note.txt" in unassociated[0].message


def test_v1_7_package_inventory_accepts_normalized_root_relative_allowlist(tmp_path: Path):
    from open_ectd_validator.v4.package_validation import validate_v4_submission_package

    package = tmp_path / "package"
    sequence_folder = package / "1"
    (sequence_folder / "m2").mkdir(parents=True)
    (sequence_folder / "m2" / "clinical.pdf").write_bytes(b"clinical document")
    (sequence_folder / "regional-index.xml").write_text("<index/>", encoding="utf-8")
    message = sequence_folder / "submissionunit.xml"
    message.write_text(_valid_message(), encoding="utf-8")
    (sequence_folder / "sha256.txt").write_text(
        f"{hashlib.sha256(message.read_bytes()).hexdigest()}  submissionunit.xml\n",
        encoding="utf-8",
    )

    findings = validate_v4_submission_package(
        package, message, allowed_package_files=("./1/./regional-index.xml",)
    )
    assert not any(item.rule_id == "eCTD4-069" for item in findings)



def test_v1_7_package_inventory_handles_nested_references_and_nested_unassociated_files(tmp_path: Path):
    from open_ectd_validator.v4.package_validation import validate_v4_submission_package

    package = tmp_path / "package"
    sequence_folder = package / "1"
    (sequence_folder / "m2" / "clinical").mkdir(parents=True)
    (sequence_folder / "m2" / "clinical" / "report.pdf").write_bytes(b"referenced report")
    (sequence_folder / "support" / "deep").mkdir(parents=True)
    unassociated = sequence_folder / "support" / "deep" / "orphan.txt"
    unassociated.write_text("not referenced", encoding="utf-8")
    message = sequence_folder / "submissionunit.xml"
    message.write_text(_valid_message(document_path="m2/clinical/report.pdf"), encoding="utf-8")
    (sequence_folder / "sha256.txt").write_text(
        f"{hashlib.sha256(message.read_bytes()).hexdigest()}  submissionunit.xml\n",
        encoding="utf-8",
    )

    findings = validate_v4_submission_package(package, message)
    unassociated_findings = [item for item in findings if item.rule_id == "eCTD4-069"]

    assert len(unassociated_findings) == 1
    assert "support/deep/orphan.txt" in unassociated_findings[0].message
    assert not any("report.pdf" in item.message for item in unassociated_findings)


def test_v1_7_package_inventory_does_not_follow_or_report_symlinked_files(tmp_path: Path):
    from open_ectd_validator.v4.package_validation import validate_v4_submission_package

    package = tmp_path / "package"
    sequence_folder = package / "1"
    sequence_folder.mkdir(parents=True)
    outside = tmp_path / "outside"
    outside.mkdir()
    (outside / "external.txt").write_text("outside package", encoding="utf-8")
    message = sequence_folder / "submissionunit.xml"
    message.write_text(_valid_message(), encoding="utf-8")
    (sequence_folder / "sha256.txt").write_text(
        f"{hashlib.sha256(message.read_bytes()).hexdigest()}  submissionunit.xml\n",
        encoding="utf-8",
    )
    link = sequence_folder / "external-link.txt"
    try:
        link.symlink_to(outside / "external.txt")
    except (OSError, NotImplementedError):
        import pytest
        pytest.skip("Symbolic links are not available in this environment")

    findings = validate_v4_submission_package(package, message)
    assert not any(item.rule_id == "eCTD4-069" for item in findings)



def test_v4_rule_engine_uses_regional_profile_inventory_allowlist(tmp_path: Path):
    package = tmp_path / "package"
    sequence_folder = package / "1"
    (sequence_folder / "m2").mkdir(parents=True)
    document = sequence_folder / "m2" / "clinical.pdf"
    document.write_bytes(b"clinical document")
    message = sequence_folder / "submissionunit.xml"
    xml = _valid_message(document_path="m2/clinical.pdf").replace(
        "0123456789abcdef", hashlib.sha256(document.read_bytes()).hexdigest()
    )
    message.write_text(xml, encoding="utf-8")
    (sequence_folder / "sha256.txt").write_text(
        f"{hashlib.sha256(message.read_bytes()).hexdigest()}  submissionunit.xml\n",
        encoding="utf-8",
    )
    (sequence_folder / "warnings.xml").write_text(
        "<warnings-explained/>", encoding="utf-8"
    )
    (sequence_folder / "support").mkdir()
    (sequence_folder / "support" / "warnings.xml").write_text(
        "<not-a-sequence-companion/>", encoding="utf-8"
    )

    without_profile = validate_v4_ich_rules(
        message,
        target_implementation_guide_version="1.7",
        submission_root=package,
    )
    assert "eCTD4-069" in {item.rule_id for item in without_profile.findings}

    with_profile = validate_v4_ich_rules(
        message,
        target_implementation_guide_version="1.7",
        submission_root=package,
        profile=Path(__file__).resolve().parents[1] / "profiles" / "australia_ectd_4_0.yaml",
    )
    profile_inventory_findings = [
        item for item in with_profile.findings if item.rule_id == "eCTD4-069"
    ]
    assert len(profile_inventory_findings) == 1
    assert "support/warnings.xml" in profile_inventory_findings[0].message
    assert "eCTD4-069" in with_profile.executed_rule_ids



def test_v1_7_document_identifier_container_is_required_by_043(tmp_path: Path):
    message = tmp_path / "missing-document-id.xml"
    xml = re.sub(
        r'(<component><document>\s*)<id\b[^>]*/>',
        r'\1',
        _valid_message(),
        count=1,
    )
    message.write_text(xml, encoding="utf-8")

    result = validate_v4_ich_rules(message, target_implementation_guide_version="1.7")
    triggered = {finding.rule_id for finding in result.findings}

    assert "eCTD4-043" in triggered
    assert "eCTD4-044" not in triggered
    assert "eCTD4-045" not in triggered


def test_v1_7_document_identifier_root_is_required_by_044(tmp_path: Path):
    message = tmp_path / "missing-document-id-root.xml"
    xml = re.sub(
        r'(<component><document>\s*)<id\b[^>]*/>',
        r'\1<id/>',
        _valid_message(),
        count=1,
    )
    message.write_text(xml, encoding="utf-8")

    result = validate_v4_ich_rules(message, target_implementation_guide_version="1.7")
    triggered = {finding.rule_id for finding in result.findings}

    assert "eCTD4-043" not in triggered
    assert "eCTD4-044" in triggered
    assert "eCTD4-045" not in triggered


def test_v1_7_document_identifier_uuid_format_remains_045(tmp_path: Path):
    message = tmp_path / "invalid-document-id-uuid.xml"
    xml = re.sub(
        r'(<component><document>\s*<id root=")[^"]+',
        r'\1not-a-uuid',
        _valid_message(),
        count=1,
    )
    message.write_text(xml, encoding="utf-8")

    result = validate_v4_ich_rules(message, target_implementation_guide_version="1.7")
    triggered = {finding.rule_id for finding in result.findings}

    assert "eCTD4-043" not in triggered
    assert "eCTD4-044" not in triggered
    assert "eCTD4-045" in triggered



def test_v1_7_catalogue_has_complete_execution_or_explicit_skip_partition(tmp_path: Path):
    """Every catalogue rule must be accounted for on a message-only run."""
    _payload, rules = load_v4_rule_catalog()
    message = tmp_path / "catalogue-contract.xml"
    message.write_text(_valid_message(), encoding="utf-8")

    result = validate_v4_ich_rules(
        message, target_implementation_guide_version="1.7"
    )

    catalogue_ids = {rule.rule_id for rule in rules}
    executed = set(result.executed_rule_ids)
    skipped = set(result.skipped_rule_ids)

    assert len(catalogue_ids) == 85
    assert all(rule.evaluator for rule in rules)
    assert not (executed & skipped), "A rule cannot be both executed and skipped"
    assert executed | skipped == catalogue_ids, (
        f"Unaccounted catalogue rules: {sorted(catalogue_ids - executed - skipped)}"
    )
    assert {"eCTD4-001", "eCTD4-043", "eCTD4-044", "eCTD4-045", "eCTD4-046"} <= executed
    assert "eCTD4-002" in skipped
    assert {"eCTD4-070", "eCTD4-071", "eCTD4-072"} <= skipped
    assert "eCTD4-051" in skipped


def test_v1_7_document_identifier_uniqueness_rule_046_detects_duplicate_roots(tmp_path: Path):
    message = tmp_path / "duplicate-document-id.xml"
    xml = _valid_message()
    duplicate_document = """
      <component><document>
        <id root="{document_id}"/>
        <title value="Duplicate document"/>
        <text mediaType="application/pdf">
          <reference value="m2/duplicate.pdf"/>
          <integrityCheck value="aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa"/>
        </text>
      </document></component>
    """
    document_id = re.search(r'<document>\s*<id root="([^"]+)"', xml)
    assert document_id is not None
    xml = xml.replace(
        "</application>",
        duplicate_document.format(document_id=document_id.group(1)) + "</application>",
        1,
    )
    message.write_text(xml, encoding="utf-8")

    result = validate_v4_ich_rules(
        message, target_implementation_guide_version="1.7"
    )

    assert "eCTD4-046" in {finding.rule_id for finding in result.findings}


def test_package_validator_rejects_missing_and_malformed_document_sha256(tmp_path: Path):
    from open_ectd_validator.v4.package_validation import validate_v4_submission_package

    package = tmp_path / "package"
    sequence_folder = package / "1"
    document = sequence_folder / "m2" / "clinical.pdf"
    document.parent.mkdir(parents=True)
    document.write_bytes(b"document bytes for checksum validation")
    message = sequence_folder / "submissionunit.xml"
    for checksum in ("", "not-a-sha256", "0" * 64):
        message.write_text(
            _valid_message().replace("0123456789abcdef", checksum),
            encoding="utf-8",
        )
        (sequence_folder / "sha256.txt").write_text(
            f"{hashlib.sha256(message.read_bytes()).hexdigest()}  submissionunit.xml\n",
            encoding="utf-8",
        )
        findings = validate_v4_submission_package(package, message)
        assert "eCTD4-064" in {finding.rule_id for finding in findings}, repr(checksum)


def test_ich_rule_engine_skips_document_checksum_without_submission_root(tmp_path: Path):
    message = tmp_path / "submissionunit.xml"
    message.write_text(_valid_message(), encoding="utf-8")
    result = validate_v4_ich_rules(message, target_implementation_guide_version="1.7")
    assert "eCTD4-064" in result.skipped_rule_ids
    assert "eCTD4-064" not in result.executed_rule_ids


def test_package_validator_rejects_malformed_or_ambiguous_submission_checksum_files(tmp_path: Path):
    from open_ectd_validator.v4.package_validation import validate_v4_submission_package

    invalid_checksum_files = (
        "not-a-sha256-digest\\n",
        f"{'0' * 63}  submissionunit.xml\\n",
        "wrong-filename",
        "duplicate-entry",
        bytes([255, 254]),
    )

    for index, checksum_content in enumerate(invalid_checksum_files):
        package = tmp_path / f"case-{index}" / "package"
        sequence_folder = package / "1"
        (sequence_folder / "m2").mkdir(parents=True)
        document_bytes = b"document bytes for checksum fixture"
        document = sequence_folder / "m2" / "clinical.pdf"
        document.write_bytes(document_bytes)
        xml = _valid_message().replace(
            "0123456789abcdef", hashlib.sha256(document_bytes).hexdigest()
        )
        message = sequence_folder / "submissionunit.xml"
        message.write_text(xml, encoding="utf-8")
        actual_message_digest = hashlib.sha256(message.read_bytes()).hexdigest()
        if checksum_content == "wrong-filename":
            checksum_content = f"{actual_message_digest}  another-file.xml\\n"
        elif checksum_content == "duplicate-entry":
            checksum_content = (
                f"{actual_message_digest}  submissionunit.xml\\n"
                f"{actual_message_digest}  submissionunit.xml\\n"
            )
        elif isinstance(checksum_content, str) and checksum_content.startswith("000"):
            checksum_content = f"{'0' * 63}  submissionunit.xml\\n"
        checksum_file = sequence_folder / "sha256.txt"
        if isinstance(checksum_content, bytes):
            checksum_file.write_bytes(checksum_content)
        else:
            checksum_file.write_text(checksum_content, encoding="utf-8")

        findings = validate_v4_submission_package(package, message)
        assert "eCTD4-062" in {finding.rule_id for finding in findings}, index


def test_v1_7_checksum_syntax_rejects_wrong_lengths_and_non_hex_values(tmp_path: Path):
    invalid_values = ("a" * 63, "a" * 65, "g" * 64, "a" * 63 + " ")
    for index, checksum in enumerate(invalid_values):
        message = tmp_path / f"invalid-checksum-{index}.xml"
        message.write_text(
            _valid_message().replace("0123456789abcdef", checksum),
            encoding="utf-8",
        )
        result = validate_v4_ich_rules(
            message, target_implementation_guide_version="1.7"
        )
        assert "eCTD4-049" in {item.rule_id for item in result.findings}, repr(checksum)


def test_v1_7_checksum_syntax_rejects_unsupported_or_missing_algorithm(tmp_path: Path):
    for index, algorithm in enumerate(("MD5", "")):
        message = tmp_path / f"unsupported-checksum-algorithm-{index}.xml"
        xml = _valid_message().replace(
            "0123456789abcdef", "a" * 64
        ).replace('integrityCheckAlgorithm="SHA256"',
                  f'integrityCheckAlgorithm="{algorithm}"')
        message.write_text(xml, encoding="utf-8")
        result = validate_v4_ich_rules(
            message, target_implementation_guide_version="1.7"
        )
        assert "eCTD4-049" in {item.rule_id for item in result.findings}


def test_v1_7_checksum_syntax_excludes_title_only_replacement(tmp_path: Path):
    message = tmp_path / "title-only-replacement.xml"
    xml = _valid_message().replace(
        '<title value="Clinical overview"/>',
        '<title value="Updated title" updateMode="R"/>',
    )
    message.write_text(xml, encoding="utf-8")
    result = validate_v4_ich_rules(
        message, target_implementation_guide_version="1.7"
    )
    assert "eCTD4-049" not in {item.rule_id for item in result.findings}
    assert "eCTD4-049" in result.executed_rule_ids


def test_ectd4_014_requires_initial_sequence_one_when_history_is_supplied(tmp_path: Path):
    message = tmp_path / "submissionunit.xml"
    message.write_text(_valid_message().replace(
        '<sequenceNumber value="1"/>', '<sequenceNumber value="2"/>'
    ), encoding="utf-8")

    result = validate_v4_ich_rules(
        message, target_implementation_guide_version="1.7",
        prior_sequence_numbers=[3],
    )

    assert "eCTD4-014" in result.executed_rule_ids
    assert "eCTD4-014" in {finding.rule_id for finding in result.findings}


def test_ectd4_014_accepts_sequence_two_after_sequence_one(tmp_path: Path):
    message = tmp_path / "submissionunit.xml"
    message.write_text(_valid_message().replace(
        '<sequenceNumber value="1"/>', '<sequenceNumber value="2"/>'
    ), encoding="utf-8")

    result = validate_v4_ich_rules(
        message, target_implementation_guide_version="1.7",
        prior_sequence_numbers=[1],
    )

    assert "eCTD4-014" in result.executed_rule_ids
    assert "eCTD4-014" not in {finding.rule_id for finding in result.findings}


def test_ectd4_015_rejects_duplicate_sequence_across_application_history(tmp_path: Path):
    message = tmp_path / "submissionunit.xml"
    message.write_text(_valid_message().replace(
        '<sequenceNumber value="1"/>', '<sequenceNumber value="2"/>'
    ), encoding="utf-8")

    result = validate_v4_ich_rules(
        message, target_implementation_guide_version="1.7",
        prior_sequence_numbers=[1, 2],
    )

    assert "eCTD4-015" in result.executed_rule_ids
    assert "eCTD4-015" in {finding.rule_id for finding in result.findings}


def test_ectd4_014_and_015_remain_skipped_without_explicit_history(tmp_path: Path):
    message = tmp_path / "submissionunit.xml"
    message.write_text(_valid_message(), encoding="utf-8")

    result = validate_v4_ich_rules(
        message, target_implementation_guide_version="1.7"
    )

    assert "eCTD4-014" in result.skipped_rule_ids
    assert "eCTD4-015" in result.skipped_rule_ids


def test_prior_sequence_inventory_rejects_invalid_values(tmp_path: Path):
    message = tmp_path / "submissionunit.xml"
    message.write_text(_valid_message(), encoding="utf-8")

    import pytest
    with pytest.raises(ValueError, match="prior_sequence_numbers"):
        validate_v4_ich_rules(
            message, target_implementation_guide_version="1.7",
            prior_sequence_numbers=[0],
        )



def _message_for_application_history(sequence: int, application_id: str | None = None) -> str:
    xml = _valid_message()
    xml = re.sub(
        r'(<sequenceNumber value=")1("/>)',
        rf'\g<1>{sequence}\g<2>',
        xml,
        count=1,
    )
    if application_id is not None:
        xml = re.sub(
            r'(<application>\s*<id><item root=")[^"]+',
            rf'\g<1>{application_id}',
            xml,
            count=1,
        )
    return xml


def test_xml_application_history_executes_sequence_and_context_history_checks(tmp_path: Path):
    prior_xml = _message_for_application_history(1)
    application_id = re.search(
        r'<application>\s*<id><item root="([^"]+)"', prior_xml
    )
    assert application_id is not None
    current_xml = _message_for_application_history(2, application_id.group(1))
    prior = tmp_path / "prior.xml"
    current = tmp_path / "current.xml"
    prior.write_text(prior_xml, encoding="utf-8")
    current.write_text(current_xml, encoding="utf-8")

    result = validate_v4_ich_rules(
        current,
        target_implementation_guide_version="1.7",
        prior_message_files=(prior,),
    )

    assert {"eCTD4-014", "eCTD4-015", "eCTD4-025", "eCTD4-026",
            "eCTD4-068", "eCTD4-076", "eCTD4-080"} <= set(result.executed_rule_ids)
    assert not any(item.rule_id in {"eCTD4-014", "eCTD4-015",
                                    "eCTD4-025", "eCTD4-026",
                                    "eCTD4-068", "eCTD4-076",
                                    "eCTD4-080"} for item in result.findings)


def test_xml_application_history_detects_duplicate_sequence_and_rejects_mixed_application(tmp_path: Path):
    first_xml = _message_for_application_history(1)
    application_id = re.search(
        r'<application>\s*<id><item root="([^"]+)"', first_xml
    )
    assert application_id is not None
    duplicate_xml = _message_for_application_history(1, application_id.group(1))
    current_xml = _message_for_application_history(2, application_id.group(1))
    first = tmp_path / "first.xml"
    duplicate = tmp_path / "duplicate.xml"
    current = tmp_path / "current.xml"
    first.write_text(first_xml, encoding="utf-8")
    duplicate.write_text(duplicate_xml, encoding="utf-8")
    current.write_text(current_xml, encoding="utf-8")

    result = validate_v4_ich_rules(
        current,
        target_implementation_guide_version="1.7",
        prior_message_files=(first, duplicate),
    )
    assert result.keyword_history_report is None
    assert result.keyword_history_error == "Duplicate sequence numbers are not allowed."
    assert any(item.rule_id == "eCTD4-015" for item in result.findings)

    mixed_application = tmp_path / "mixed.xml"
    mixed_application.write_text(_message_for_application_history(1), encoding="utf-8")
    import pytest
    with pytest.raises(ValueError, match="share one non-empty application identity"):
        validate_v4_ich_rules(
            current,
            target_implementation_guide_version="1.7",
            prior_message_files=(mixed_application,),
        )


def test_xml_application_history_requires_explicit_inventory_and_rejects_conflicting_inputs(tmp_path: Path):
    current = tmp_path / "current.xml"
    current.write_text(_message_for_application_history(1), encoding="utf-8")
    without_history = validate_v4_ich_rules(
        current, target_implementation_guide_version="1.7"
    )
    assert "eCTD4-014" in without_history.skipped_rule_ids

    import pytest
    with pytest.raises(ValueError, match="not both"):
        validate_v4_ich_rules(
            current,
            target_implementation_guide_version="1.7",
            prior_sequence_numbers=(),
            prior_message_files=(),
        )


def test_xml_application_history_exposes_keyword_definition_audit_in_rule_result(tmp_path: Path):
    def with_keyword_definition(xml: str, keyword_type: str, display_name: str) -> str:
        definition = (
            '<component><keywordDefinition>'
            f'<code code="{keyword_type}" codeSystem="1.2.3.4"/>'
            '<value><item code="IND-1" codeSystem="1.2.3.5">'
            f'<displayName value="{display_name}"/>'
            '</item></value></keywordDefinition></component>'
        )
        return xml.replace("</application>", definition + "</application>", 1)

    prior_xml = with_keyword_definition(
        _message_for_application_history(1), "indication-type", "Indication"
    )
    application_id = re.search(
        r'<application>\s*<id><item root="([^"]+)"', prior_xml
    )
    assert application_id is not None
    current_xml = with_keyword_definition(
        _message_for_application_history(2, application_id.group(1)),
        "study-type", "Indication",
    )
    prior = tmp_path / "prior-keyword.xml"
    current = tmp_path / "current-keyword.xml"
    prior.write_text(prior_xml, encoding="utf-8")
    current.write_text(current_xml, encoding="utf-8")

    result = validate_v4_ich_rules(
        current,
        target_implementation_guide_version="1.7",
        prior_message_files=(prior,),
    )

    assert result.keyword_history_report is not None
    assert result.keyword_history_report.history_complete is True
    assert result.keyword_history_report.conflict_count == 1
    assert result.keyword_history_report.events[0].kind == "conflicting_sender_definition"


def test_keyword_history_report_is_absent_without_supplied_message_history(tmp_path: Path):
    message = tmp_path / "single-message.xml"
    message.write_text(_message_for_application_history(1), encoding="utf-8")

    result = validate_v4_ich_rules(
        message, target_implementation_guide_version="1.7"
    )

    assert result.keyword_history_report is None


def _replace_document_identifier(xml: str, replacement_id: str) -> str:
    document_start = xml.index("<component><document>")
    identifier_start = xml.index('<id root="', document_start)
    value_start = identifier_start + len('<id root="')
    value_end = xml.index('"', value_start)
    return xml[:value_start] + replacement_id + xml[value_end:]


def test_ectd4_076_resolves_document_reference_against_supplied_prior_inventory(tmp_path: Path):
    message = tmp_path / "document-reference-history.xml"
    xml = _valid_message()
    reference_id = re.search(r'<documentReference><id root="([^"]+)"', xml)
    assert reference_id is not None
    xml = _replace_document_identifier(xml, str(uuid.uuid4()))
    message.write_text(xml, encoding="utf-8")

    without_history = validate_v4_ich_rules(
        message, target_implementation_guide_version="1.7",
        prior_document_ids=(),
    )
    assert "eCTD4-076" in without_history.executed_rule_ids
    assert any(item.rule_id == "eCTD4-076" for item in without_history.findings)

    with_history = validate_v4_ich_rules(
        message, target_implementation_guide_version="1.7",
        prior_document_ids=(reference_id.group(1),),
    )
    assert "eCTD4-076" in with_history.executed_rule_ids
    assert not any(item.rule_id == "eCTD4-076" for item in with_history.findings)


def test_ectd4_076_preserves_identifier_extension_when_matching_history(tmp_path: Path):
    message = tmp_path / "document-reference-extension.xml"
    xml = _valid_message()
    reference_id = re.search(r'<documentReference><id root="([^"]+)"', xml)
    assert reference_id is not None
    old_root = reference_id.group(1)
    xml = xml.replace(
        f'<documentReference><id root="{old_root}"/></documentReference>',
        f'<documentReference><id root="{old_root}" extension="prior-doc"/></documentReference>',
    )
    xml = _replace_document_identifier(xml, str(uuid.uuid4()))
    message.write_text(xml, encoding="utf-8")

    result = validate_v4_ich_rules(
        message, target_implementation_guide_version="1.7",
        prior_document_ids=(f"{old_root}#prior-doc",),
    )
    assert "eCTD4-076" in result.executed_rule_ids
    assert not any(item.rule_id == "eCTD4-076" for item in result.findings)


def test_ectd4_076_automatically_uses_prior_message_document_inventory(tmp_path: Path):
    prior_xml = _valid_message()
    prior_document = re.search(
        r'<component><document>\s*<id root="([^"]+)"', prior_xml
    )
    prior_application = re.search(
        r'<application>\s*<id><item root="([^"]+)"', prior_xml
    )
    assert prior_document is not None and prior_application is not None

    current_xml = _valid_message()
    current_application = re.search(
        r'<application>\s*<id><item root="([^"]+)"', current_xml
    )
    current_reference = re.search(
        r'<documentReference><id root="([^"]+)"', current_xml
    )
    assert current_application is not None and current_reference is not None
    current_xml = current_xml.replace(
        f'<item root="{current_application.group(1)}"/>',
        f'<item root="{prior_application.group(1)}"/>',
        1,
    )
    current_xml = current_xml.replace(
        f'<documentReference><id root="{current_reference.group(1)}"/>',
        f'<documentReference><id root="{prior_document.group(1)}"/>',
        1,
    )
    current_xml = _replace_document_identifier(current_xml, str(uuid.uuid4()))
    current_xml = current_xml.replace(
        '<sequenceNumber value="1"/>', '<sequenceNumber value="2"/>', 1
    )

    prior = tmp_path / "prior-message.xml"
    current = tmp_path / "current-message.xml"
    prior.write_text(prior_xml, encoding="utf-8")
    current.write_text(current_xml, encoding="utf-8")

    result = validate_v4_ich_rules(
        current,
        target_implementation_guide_version="1.7",
        prior_message_files=(prior,),
    )

    assert "eCTD4-076" in result.executed_rule_ids
    assert not any(item.rule_id == "eCTD4-076" for item in result.findings)
