from __future__ import annotations

import io
import os
import zipfile
from pathlib import Path

import pytest
from lxml import etree
from openpyxl import Workbook

from open_ectd_validator.v4.ich_cv_package import (
    EXPECTED_CODE_LISTS,
    load_ich_cv_package,
    validate_ich_context_keyword_matrix,
    validate_ich_cv_message,
    validate_ich_keyword_type_uniqueness,
)
from open_ectd_validator.v4.rule_engine import validate_v4_ich_rules


OIDS = {
    "ich-context-of-use": "2.16.840.1.113883.3.989.2.2.1.1.6",
    "ich-context-of-use-status": "na",
    "ich-document": "2.16.840.1.113883.3.989.2.2.1.3.4",
    "ich-duration": "2.16.840.1.113883.3.989.2.2.1.4.2",
    "ich-keyword-definition-type": "2.16.840.1.113883.3.989.2.2.1.5.4",
    "ich-route-of-administration-for-non-clinical-study": "2.16.840.1.113883.3.989.2.2.1.6.2",
    "ich-species-for-non-clinical-study": "2.16.840.1.113883.3.989.2.2.1.7.2",
    "ich-type-of-control": "2.16.840.1.113883.3.989.2.2.1.10.2",
    "ich-study-group-order": "2.16.840.1.113883.3.989.2.2.1.12.2",
    "ich-xml-types": "na",
}


def _genericode(short_name: str, oid: str) -> bytes:
    code = "ich_keyword_type_1" if short_name == "ich-keyword-definition-type" else "known"
    extra_row = (
        '<Row><Value ColumnRef="code"><SimpleValue>ich_keyword_type_8</SimpleValue></Value>'
        '<Value ColumnRef="status"><SimpleValue>Active</SimpleValue></Value></Row>'
        if short_name == "ich-keyword-definition-type" else ""
    )
    retired = "retired"
    return f'''<CodeList xmlns="http://docs.oasis-open.org/codelist/ns/genericode/1.0/">
      <Identification>
        <ShortName>{short_name}</ShortName><Version>2</Version>
        <CanonicalVersionUri>{oid}</CanonicalVersionUri>
      </Identification>
      <ColumnSet>
        <Column Id="code"/><Column Id="description"/><Column Id="status"/>
      </ColumnSet>
      <SimpleCodeList>
        <Row>
          <Value ColumnRef="code"><SimpleValue>{code}</SimpleValue></Value>
          <Value ColumnRef="description"><SimpleValue>Known</SimpleValue></Value>
          <Value ColumnRef="status"><SimpleValue>Active</SimpleValue></Value>
        </Row>
        {extra_row}
        <Row>
          <Value ColumnRef="code"><SimpleValue>{retired}</SimpleValue></Value>
          <Value ColumnRef="description"><SimpleValue>Retired</SimpleValue></Value>
          <Value ColumnRef="status"><SimpleValue>Retired</SimpleValue></Value>
        </Row>
      </SimpleCodeList>
    </CodeList>'''.encode()


def _package(tmp_path: Path) -> Path:
    workbook = Workbook()
    sheet = workbook.active
    sheet.title = "ICH Context of Use"
    sheet.append(["Code", "Description", "Keyword Type", "Remarks", "Status"])
    for _ in range(7):
        sheet.append([None, None, None, None, None])
    sheet.append(["ich_5.3.5.1", "Clinical study reports", "study id_study title (R), document type (R), indication (R), type of control (R), site-id (O), study group order (O), group title (O)", None, "Active"])
    sheet.append(["known", "Synthetic heading", "indication (R)", None, "Active"])
    sheet.append(["unknown", "Synthetic heading", "indication (R)", None, "Active"])
    for index in range(139):
        sheet.append([f"synthetic_{index}", "Synthetic heading", None, None, "Active"])
    workbook_bytes = io.BytesIO()
    workbook.save(workbook_bytes)
    nested = io.BytesIO()
    with zipfile.ZipFile(nested, "w", zipfile.ZIP_DEFLATED) as z:
        for index, (name, oid) in enumerate(OIDS.items()):
            z.writestr(f"Genericode/{index:02d}-{name}.xml", _genericode(name, oid))
    target = tmp_path / "ich-cv.zip"
    with zipfile.ZipFile(target, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("package/ICH_eCTDv4_0_CV_v7.xlsx", workbook_bytes.getvalue())
        z.writestr("package/Genericode.zip", nested.getvalue())
        z.writestr("package/ReadMe_eCTD v4_0_CV_Package_v1.0.3.pdf", b"readme-placeholder")
    return target

def test_imports_all_ich_vocabulary_lists_and_preserves_status(tmp_path: Path) -> None:
    package = load_ich_cv_package(str(_package(tmp_path)))

    assert {item.vocabulary_id for item in package.vocabularies} == EXPECTED_CODE_LISTS
    assert package.package_version == "1.0.3"
    assert package.workbook_version == "7.0"
    assert len(package.package_sha256) == 64
    assert len(package.by_oid) == 8
    assert len(package.context_keyword_matrix) == 142
    assert package.context_keyword_matrix["ich_5.3.5.1"]["ich_keyword_type_1"] is True
    assert package.context_keyword_matrix["ich_5.3.5.1"]["ich_keyword_type_10"] is False
    retired = package.registry.validate("ich-context-of-use", "retired", "2")
    assert retired is not None
    assert "Retired" in retired.message


def test_ich_message_checks_context_keyword_definition_and_active_status(tmp_path: Path) -> None:
    package = load_ich_cv_package(str(_package(tmp_path)))
    xml = etree.fromstring(f'''<message>
      <submissionUnit>
        <component>
          <contextOfUse>
            <code code="unknown" codeSystem="{OIDS["ich-context-of-use"]}"/>
            <statusCode code="active"/>
          </contextOfUse>
        </component>
        <componentOf><submission><componentOf><application>
          <referencedBy><keywordDefinition>
            <code code="unknown-type" codeSystem="{OIDS["ich-keyword-definition-type"]}"/>
            <value><item><code code="unknown-value" codeSystem="{OIDS["ich-document"]}"/></item></value>
          </keywordDefinition></referencedBy>
        </application></componentOf></submission></componentOf>
      </submissionUnit>
    </message>''')

    findings = validate_ich_cv_message(xml, package)
    assert {item.rule_id for item in findings} >= {
        "eCTD4-075", "eCTD4-053", "eCTD4-055"
    }


def test_ich_message_flags_retired_code_and_wrong_field_oid(tmp_path: Path) -> None:
    package = load_ich_cv_package(str(_package(tmp_path)))
    xml = etree.fromstring(f'''<message><submissionUnit><component><contextOfUse>
      <code code="retired" codeSystem="{OIDS["ich-context-of-use"]}"/>
      <statusCode code="active"/>
    </contextOfUse></component></submissionUnit></message>''')
    findings = validate_ich_cv_message(xml, package)
    assert any(item.rule_id == "eCTD4-079" for item in findings)

    wrong_oid_xml = etree.fromstring(f'''<message><submissionUnit><component><contextOfUse>
      <code code="known" codeSystem="{OIDS["ich-document"]}"/>
    </contextOfUse></component></submissionUnit></message>''')
    wrong_oid_findings = validate_ich_cv_message(wrong_oid_xml, package)
    assert any(item.rule_id == "eCTD4-081" for item in wrong_oid_findings)

    unknown_oid_xml = etree.fromstring('''<message><submissionUnit><component><contextOfUse>
      <code code="known" codeSystem="1.2.3.4"/>
    </contextOfUse></component></submissionUnit></message>''')
    unknown_oid_findings = validate_ich_cv_message(unknown_oid_xml, package)
    assert not any(item.rule_id == "eCTD4-081" for item in unknown_oid_findings)



def test_study_group_order_oid_requires_study_id_title_keyword(tmp_path: Path) -> None:
    package = load_ich_cv_package(str(_package(tmp_path)))
    study_oid = OIDS["ich-study-group-order"]
    keyword_oid = OIDS["ich-keyword-definition-type"]
    without_keyword = etree.fromstring(f'''<message><submissionUnit><component><contextOfUse>
      <code code="known" codeSystem="{study_oid}"/>
    </contextOfUse></component></submissionUnit></message>''')
    assert any(item.rule_id == "eCTD4-081" for item in validate_ich_cv_message(without_keyword, package))

    with_keyword = etree.fromstring(f'''<message><submissionUnit>
      <component><contextOfUse><code code="known" codeSystem="{study_oid}"/></contextOfUse></component>
      <componentOf1><submission><componentOf><application><referencedBy><keywordDefinition>
        <code code="ich_keyword_type_8" codeSystem="{keyword_oid}"/>
      </keywordDefinition></referencedBy></application></componentOf></submission></componentOf1>
    </submissionUnit></message>''')
    assert not any(item.rule_id == "eCTD4-081" for item in validate_ich_cv_message(with_keyword, package))

def test_context_keyword_matrix_resolves_sender_defined_and_controlled_keywords(tmp_path: Path) -> None:
    package = load_ich_cv_package(str(_package(tmp_path)))
    xml = etree.fromstring(f'''<message><submissionUnit>
      <component><contextOfUse>
        <code code="ich_5.3.5.1" codeSystem="{OIDS['ich-context-of-use']}"/>
        <referencedBy><keyword><code code="IND1" codeSystem="1.2.3.4"/></keyword></referencedBy>
        <referencedBy><keyword><code code="STUDY1" codeSystem="1.2.3.5"/></keyword></referencedBy>
        <referencedBy><keyword><code code="known" codeSystem="{OIDS['ich-document']}"/></keyword></referencedBy>
        <referencedBy><keyword><code code="known" codeSystem="{OIDS['ich-type-of-control']}"/></keyword></referencedBy>
        <referencedBy><keyword><code code="known" codeSystem="{OIDS['ich-duration']}"/></keyword></referencedBy>
      </contextOfUse></component>
      <componentOf1><submission><componentOf><application><referencedBy><keywordDefinition>
        <code code="ich_keyword_type_1" codeSystem="{OIDS['ich-keyword-definition-type']}"/>
        <value><item code="IND1" codeSystem="1.2.3.4"/></value>
      </keywordDefinition></referencedBy><referencedBy><keywordDefinition>
        <code code="ich_keyword_type_8" codeSystem="{OIDS['ich-keyword-definition-type']}"/>
        <value><item code="STUDY1" codeSystem="1.2.3.5"/></value>
      </keywordDefinition></referencedBy></application></componentOf></submission></componentOf1>
    </submissionUnit></message>''')
    findings = validate_ich_context_keyword_matrix(xml, package)
    assert any(item.rule_id == "eCTD4-071" and "ich-duration" in item.message for item in findings)
    assert not any(item.rule_id == "eCTD4-070" for item in findings)


def test_context_keyword_matrix_reports_missing_required_keyword(tmp_path: Path) -> None:
    package = load_ich_cv_package(str(_package(tmp_path)))
    xml = etree.fromstring(f'''<message><submissionUnit><component><contextOfUse>
      <code code="ich_5.3.5.1" codeSystem="{OIDS['ich-context-of-use']}"/>
      <referencedBy><keyword><code code="known" codeSystem="{OIDS['ich-type-of-control']}"/></keyword></referencedBy>
    </contextOfUse></component></submissionUnit></message>''')
    findings = validate_ich_context_keyword_matrix(xml, package)
    assert any(item.rule_id == "eCTD4-070" and "ich_keyword_type_1" in item.message for item in findings)


def test_official_ich_cv_v103_package_when_configured() -> None:
    package_path = os.environ.get("OPEN_ECTD_ICH_V4_CV_PACKAGE")
    if not package_path:
        pytest.skip("Official ICH CV v1.0.3 package is not mounted in this CI environment.")
    package = load_ich_cv_package(package_path)
    assert package.package_version == "1.0.3"
    assert package.workbook_version == "7.0"
    assert len(package.vocabularies) == 10


def test_keyword_matrix_rules_are_skipped_without_official_cv_package(tmp_path: Path) -> None:
    message = tmp_path / "submissionunit.xml"
    message.write_text("<message><submissionUnit/></message>", encoding="utf-8")
    result = validate_v4_ich_rules(message, target_implementation_guide_version="1.7")
    assert "eCTD4-053" in result.skipped_rule_ids
    assert "eCTD4-053" not in result.executed_rule_ids
    assert "eCTD4-070" in result.skipped_rule_ids
    assert "eCTD4-071" in result.skipped_rule_ids
    assert "eCTD4-072" in result.skipped_rule_ids

def test_rule_engine_executes_ich_cv_checks_when_package_is_supplied(tmp_path: Path) -> None:
    package_path = _package(tmp_path)
    message = tmp_path / "submissionunit.xml"
    message.write_text(f'''<message><submissionUnit>
      <component><contextOfUse>
        <code code="unknown" codeSystem="{OIDS["ich-context-of-use"]}"/>
        <statusCode code="active"/>
      </contextOfUse></component>
    </submissionUnit></message>''', encoding="utf-8")

    result = validate_v4_ich_rules(
        message,
        target_implementation_guide_version="1.7",
        cv_package_file=package_path,
    )

    assert result.cv_package_version == "1.0.3"
    assert len(result.cv_package_sha256 or "") == 64
    assert "eCTD4-075" in result.executed_rule_ids
    assert "eCTD4-070" in result.executed_rule_ids
    assert "eCTD4-071" in result.executed_rule_ids
    assert "eCTD4-072" in result.executed_rule_ids
    assert "eCTD4-070" in result.partial_rule_ids
    assert "eCTD4-075" not in result.skipped_rule_ids
    assert any(item.rule_id == "eCTD4-075" for item in result.findings)


def test_keyword_type_uniqueness_detects_distinct_sender_values_of_same_type(tmp_path: Path) -> None:
    package = load_ich_cv_package(str(_package(tmp_path)))
    xml = etree.fromstring(f'''<message><submissionUnit><component><contextOfUse>
      <code code="known" codeSystem="{OIDS['ich-context-of-use']}"/>
      <referencedBy><keyword><code code="IND1" codeSystem="1.2.3.4"/></keyword></referencedBy>
      <referencedBy><keyword><code code="IND2" codeSystem="1.2.3.4"/></keyword></referencedBy>
    </contextOfUse></component><componentOf1><submission><componentOf><application><referencedBy>
      <keywordDefinition><code code="ich_keyword_type_1" codeSystem="{OIDS['ich-keyword-definition-type']}"/>
        <value><item code="IND1" codeSystem="1.2.3.4"/><item code="IND2" codeSystem="1.2.3.4"/></value>
      </keywordDefinition>
    </referencedBy></application></componentOf></submission></componentOf1></submissionUnit></message>''')
    findings = validate_ich_keyword_type_uniqueness(xml, package)
    assert len(findings) == 1
    assert findings[0].rule_id == "eCTD4-072"


def test_keyword_type_uniqueness_allows_different_types_and_separate_contexts(tmp_path: Path) -> None:
    package = load_ich_cv_package(str(_package(tmp_path)))
    xml = etree.fromstring(f'''<message><submissionUnit>
      <component><contextOfUse>
        <code code="known" codeSystem="{OIDS['ich-context-of-use']}"/>
        <referencedBy><keyword><code code="IND1" codeSystem="1.2.3.4"/></keyword></referencedBy>
        <referencedBy><keyword><code code="STUDY1" codeSystem="1.2.3.5"/></keyword></referencedBy>
      </contextOfUse></component>
      <component><contextOfUse>
        <code code="known" codeSystem="{OIDS['ich-context-of-use']}"/>
        <referencedBy><keyword><code code="IND2" codeSystem="1.2.3.4"/></keyword></referencedBy>
      </contextOfUse></component>
      <componentOf1><submission><componentOf><application><referencedBy>
        <keywordDefinition><code code="ich_keyword_type_1" codeSystem="{OIDS['ich-keyword-definition-type']}"/>
          <value><item code="IND1" codeSystem="1.2.3.4"/><item code="IND2" codeSystem="1.2.3.4"/></value>
        </keywordDefinition>
        <keywordDefinition><code code="ich_keyword_type_8" codeSystem="{OIDS['ich-keyword-definition-type']}"/>
          <value><item code="STUDY1" codeSystem="1.2.3.5"/></value>
        </keywordDefinition>
      </referencedBy></application></componentOf></submission></componentOf1>
    </submissionUnit></message>''')
    assert validate_ich_keyword_type_uniqueness(xml, package) == ()


def test_keyword_type_uniqueness_ignores_unresolved_regional_oids(tmp_path: Path) -> None:
    package = load_ich_cv_package(str(_package(tmp_path)))
    xml = etree.fromstring('''<message><submissionUnit><component><contextOfUse>
      <referencedBy><keyword><code code="A" codeSystem="9.8.7.6"/></keyword></referencedBy>
      <referencedBy><keyword><code code="B" codeSystem="9.8.7.6"/></keyword></referencedBy>
    </contextOfUse></component></submissionUnit></message>''')
    assert validate_ich_keyword_type_uniqueness(xml, package) == ()


def test_keyword_type_uniqueness_detects_repeated_ich_controlled_type(tmp_path: Path) -> None:
    package = load_ich_cv_package(str(_package(tmp_path)))
    oid = OIDS["ich-document"]
    xml = etree.fromstring(f'''<message><submissionUnit><component><contextOfUse>
      <referencedBy><keyword><code code="known" codeSystem="{oid}"/></keyword></referencedBy>
      <referencedBy><keyword><code code="another" codeSystem="{oid}"/></keyword></referencedBy>
    </contextOfUse></component></submissionUnit></message>''')
    findings = validate_ich_keyword_type_uniqueness(xml, package)
    assert len(findings) == 1
    assert findings[0].rule_id == "eCTD4-072"



def test_keyword_definition_type_and_value_accept_active_codes(tmp_path: Path) -> None:
    package = load_ich_cv_package(str(_package(tmp_path)))
    xml = etree.fromstring(f'''<message><submissionUnit><componentOf><submission><componentOf><application>
      <referencedBy><keywordDefinition>
        <code code="ich_keyword_type_1" codeSystem="{OIDS["ich-keyword-definition-type"]}"/>
        <value><item><code code="known" codeSystem="{OIDS["ich-document"]}"/></item></value>
      </keywordDefinition></referencedBy>
    </application></componentOf></submission></componentOf></submissionUnit></message>''')

    findings = validate_ich_cv_message(xml, package)
    assert not any(item.rule_id in {"eCTD4-053", "eCTD4-055"} for item in findings)



def test_conflicting_sender_keyword_definitions_are_not_resolved_by_xml_order(tmp_path: Path) -> None:
    package = load_ich_cv_package(str(_package(tmp_path)))
    xml = etree.fromstring(f'''<message><submissionUnit><component><contextOfUse>
      <code code="known" codeSystem="{OIDS["ich-context-of-use"]}"/>
      <referencedBy><keyword><code code="IND1" codeSystem="1.2.3.4"/></keyword></referencedBy>
    </contextOfUse></component><componentOf1><submission><componentOf><application>
      <referencedBy><keywordDefinition>
        <code code="ich_keyword_type_1" codeSystem="{OIDS["ich-keyword-definition-type"]}"/>
        <value><item code="IND1" codeSystem="1.2.3.4"/></value>
      </keywordDefinition></referencedBy>
      <referencedBy><keywordDefinition>
        <code code="ich_keyword_type_8" codeSystem="{OIDS["ich-keyword-definition-type"]}"/>
        <value><item code="IND1" codeSystem="1.2.3.4"/></value>
      </keywordDefinition></referencedBy>
    </application></componentOf></submission></componentOf1></submissionUnit></message>''')
    findings = validate_ich_context_keyword_matrix(xml, package)
    assert any(item.rule_id == "eCTD4-070" and "ich_keyword_type_1" in item.message
               for item in findings)


def test_conflicting_sender_keyword_definitions_do_not_create_false_uniqueness_mapping(tmp_path: Path) -> None:
    package = load_ich_cv_package(str(_package(tmp_path)))
    xml = etree.fromstring(f'''<message><submissionUnit><component><contextOfUse>
      <referencedBy><keyword><code code="IND1" codeSystem="1.2.3.4"/></keyword></referencedBy>
      <referencedBy><keyword><code code="IND1" codeSystem="1.2.3.4"/></keyword></referencedBy>
    </contextOfUse></component><componentOf1><submission><componentOf><application>
      <referencedBy><keywordDefinition>
        <code code="ich_keyword_type_1" codeSystem="{OIDS["ich-keyword-definition-type"]}"/>
        <value><item code="IND1" codeSystem="1.2.3.4"/></value>
      </keywordDefinition></referencedBy>
      <referencedBy><keywordDefinition>
        <code code="ich_keyword_type_8" codeSystem="{OIDS["ich-keyword-definition-type"]}"/>
        <value><item code="IND1" codeSystem="1.2.3.4"/></value>
      </keywordDefinition></referencedBy>
    </application></componentOf></submission></componentOf1></submissionUnit></message>''')
    assert validate_ich_keyword_type_uniqueness(xml, package) == ()



def test_conflicting_sender_keyword_definitions_are_order_independent(tmp_path: Path) -> None:
    package = load_ich_cv_package(str(_package(tmp_path)))

    def build_xml(type_codes: list[str]):
        definitions = "".join(
            f'''<referencedBy><keywordDefinition>
              <code code="{type_code}" codeSystem="{OIDS["ich-keyword-definition-type"]}"/>
              <value><item code="IND1" codeSystem="1.2.3.4"/></value>
            </keywordDefinition></referencedBy>'''
            for type_code in type_codes
        )
        return etree.fromstring(f'''<message><submissionUnit><component><contextOfUse>
          <code code="known" codeSystem="{OIDS["ich-context-of-use"]}"/>
          <referencedBy><keyword><code code="IND1" codeSystem="1.2.3.4"/></keyword></referencedBy>
        </contextOfUse></component><componentOf1><submission><componentOf><application>
          {definitions}
        </application></componentOf></submission></componentOf1></submissionUnit></message>''')

    forward = validate_ich_context_keyword_matrix(
        build_xml(["ich_keyword_type_1", "ich_keyword_type_8"]), package
    )
    reverse = validate_ich_context_keyword_matrix(
        build_xml(["ich_keyword_type_8", "ich_keyword_type_1"]), package
    )
    assert [(item.rule_id, item.message) for item in forward] == [
        (item.rule_id, item.message) for item in reverse
    ]


def test_rule_engine_executes_eCTD4_053_with_selected_ich_cv_package(tmp_path: Path) -> None:
    package_path = _package(tmp_path)

    def run(code: str):
        message = tmp_path / f"keyword-type-{code}.xml"
        message.write_text(f'''<message><submissionUnit>
          <componentOf><submission><componentOf><application>
            <referencedBy><keywordDefinition>
              <code code="{code}" codeSystem="{OIDS["ich-keyword-definition-type"]}"/>
              <value><item code="known" codeSystem="{OIDS["ich-document"]}"/></value>
            </keywordDefinition></referencedBy>
          </application></componentOf></submission></componentOf>
        </submissionUnit></message>''', encoding="utf-8")
        return validate_v4_ich_rules(
            message,
            target_implementation_guide_version="1.7",
            cv_package_file=package_path,
        )

    valid = run("ich_keyword_type_1")
    assert "eCTD4-053" in valid.executed_rule_ids
    assert "eCTD4-053" not in valid.partial_rule_ids
    assert not any(item.rule_id == "eCTD4-053" for item in valid.findings)

    invalid = run("not-an-ich-keyword-type")
    assert "eCTD4-053" in invalid.executed_rule_ids
    assert any(item.rule_id == "eCTD4-053" for item in invalid.findings)
    assert any("ich-keyword-definition-type" in item.message for item in invalid.findings
               if item.rule_id == "eCTD4-053")


def test_keyword_definition_value_code_validity_is_scoped_to_ich_oid(tmp_path: Path) -> None:
    package = load_ich_cv_package(str(_package(tmp_path)))
    ich_oid = OIDS["ich-document"]
    type_oid = OIDS["ich-keyword-definition-type"]

    valid_xml = etree.fromstring(f'''<message><submissionUnit>
      <componentOf><submission><componentOf><application>
        <referencedBy><keywordDefinition>
          <code code="ich_keyword_type_1" codeSystem="{type_oid}"/>
          <value><item><code code="known" codeSystem="{ich_oid}"/></item></value>
        </keywordDefinition></referencedBy>
      </application></componentOf></submission></componentOf>
    </submissionUnit></message>''')
    valid_findings = validate_ich_cv_message(valid_xml, package)
    assert not any(item.rule_id == "eCTD4-055" for item in valid_findings)

    invalid_xml = etree.fromstring(f'''<message><submissionUnit>
      <componentOf><submission><componentOf><application>
        <referencedBy><keywordDefinition>
          <code code="ich_keyword_type_1" codeSystem="{type_oid}"/>
          <value><item><code code="not-in-ich-list" codeSystem="{ich_oid}"/></item></value>
        </keywordDefinition></referencedBy>
      </application></componentOf></submission></componentOf>
    </submissionUnit></message>''')
    invalid_findings = validate_ich_cv_message(invalid_xml, package)
    assert any(item.rule_id == "eCTD4-055" for item in invalid_findings)

    unknown_oid_xml = etree.fromstring('''<message><submissionUnit>
      <componentOf><submission><componentOf><application>
        <referencedBy><keywordDefinition>
          <code code="ich_keyword_type_1" codeSystem="1.2.3.4"/>
          <value><item><code code="unknown" codeSystem="1.2.3.4"/></item></value>
        </keywordDefinition></referencedBy>
      </application></componentOf></submission></componentOf>
    </submissionUnit></message>''')
    unknown_oid_findings = validate_ich_cv_message(unknown_oid_xml, package)
    assert not any(item.rule_id == "eCTD4-055" for item in unknown_oid_findings)


def test_rule_engine_skips_eCTD4_055_without_official_cv_package(tmp_path: Path) -> None:
    message = tmp_path / "no-cv-keyword-value.xml"
    message.write_text("<message><submissionUnit/></message>", encoding="utf-8")
    result = validate_v4_ich_rules(message, target_implementation_guide_version="1.7")
    assert "eCTD4-055" in result.skipped_rule_ids
    assert "eCTD4-055" not in result.executed_rule_ids


def test_rule_engine_executes_eCTD4_055_with_selected_ich_cv_package(tmp_path: Path) -> None:
    package_path = _package(tmp_path)
    message = tmp_path / "keyword-value-invalid.xml"
    message.write_text(f'''<message><submissionUnit>
      <componentOf><submission><componentOf><application>
        <referencedBy><keywordDefinition>
          <code code="ich_keyword_type_1" codeSystem="{OIDS["ich-keyword-definition-type"]}"/>
          <value><item><code code="not-in-ich-list" codeSystem="{OIDS["ich-document"]}"/></item></value>
        </keywordDefinition></referencedBy>
      </application></componentOf></submission></componentOf>
    </submissionUnit></message>''', encoding="utf-8")
    result = validate_v4_ich_rules(
        message,
        target_implementation_guide_version="1.7",
        cv_package_file=package_path,
    )
    assert "eCTD4-055" in result.executed_rule_ids
    assert "eCTD4-055" not in result.partial_rule_ids
    assert any(item.rule_id == "eCTD4-055" for item in result.findings)
