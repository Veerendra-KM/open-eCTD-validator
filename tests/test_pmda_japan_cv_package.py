from __future__ import annotations

import io
from dataclasses import replace
import zipfile
from pathlib import Path

import pytest
from openpyxl import Workbook
from lxml import etree

from types import SimpleNamespace

from open_ectd_validator.v4.controlled_vocabulary import Vocabulary
from open_ectd_validator.v4.jp_cv_package import (
    load_pmda_japan_cv_package,
    validate_pmda_japan_cv_message,
    validate_pmda_context_keyword_matrix,
    select_pmda_oid_for_application,
    JapanOIDRegistration,
    JapanCodeSet,
)
from open_ectd_validator.validator import validate_submission


def _genericode(short_name: str, version: str, oid: str, rows: list[tuple[str, str]]) -> str:
    entries = []
    for code, label in rows:
        entries.append(
            f"<Row><Value ColumnRef='code'><SimpleValue>{code}</SimpleValue></Value>"
            f"<Value ColumnRef='description-eng'><SimpleValue>{label}</SimpleValue></Value>"
            f"<Value ColumnRef='description-jpn'><SimpleValue>{label}</SimpleValue></Value>"
            f"<Value ColumnRef='status'><SimpleValue>Active</SimpleValue></Value></Row>"
        )
    return (
        "<?xml version='1.0' encoding='UTF-8'?>"
        "<gc:CodeList xmlns:gc='http://docs.oasis-open.org/codelist/ns/genericode/1.0/'>"
        f"<gc:Identification><gc:ShortName>{short_name}</gc:ShortName>"
        f"<gc:Version>{version}</gc:Version><gc:CanonicalVersionUri>{oid}</gc:CanonicalVersionUri></gc:Identification>"
        f"<gc:SimpleCodeList>{''.join(entries)}</gc:SimpleCodeList></gc:CodeList>"
    )


def _build_package(path: Path) -> Path:
    workbook = Workbook()
    index = workbook.active
    index.title = "INDEX"
    index.append(["Type", "Code Set Name", "OID", "Genericode Filename"])
    index.append(["JP", "JP Submission Unit", "2.16.840.1.113883.3.989.5.1.3.3.1.1.3", "JP_CL1.xml"])
    index.append(["JP", "JP Japanese Character Code", "n/a", "jp-japanese-character-code.gc.xml"])
    index.append(["JP", "JP Category Event", "2.16.840.1.113883.3.989.5.1.3.3.1.2.5", "JP_CL2.xml"])
    index.append(["JP", "JP Context of Use", "2.16.840.1.113883.3.989.5.1.3.3.1.4.5", "JP_CL4.xml"])

    submission = workbook.create_sheet("JP Submission Unit")
    submission["B3"] = "/PORP_IN000001UV/controlActProcess/subject/submissionUnit/code/@code"
    submission["B4"] = "2.16.840.1.113883.3.989.5.1.3.3.1.1.3"
    for col, value in enumerate(["Code", "Description (English)", "Description (Japanese)", "Status"], 1):
        submission.cell(6, col, value)
    for row_num, row_values in enumerate([
        ["jp_ctd", "Submission of eCTD", "eCTD提出", "Active"],
        ["jp_other", "Other", "その他", "Active"],
    ], 7):
        for col, value in enumerate(row_values, 1):
            submission.cell(row_num, col, value)

    category = workbook.create_sheet("JP Category Event")
    category["B3"] = "/PORP_IN000001UV/controlActProcess/subject/submissionUnit/componentOf2/categoryEvent/code/@code"
    category["B4"] = "2.16.840.1.113883.3.989.5.1.3.3.1.2.5"
    for col, value in enumerate(["Code", "Description (English)", "Description (Japanese)", "Status"], 1):
        category.cell(6, col, value)
    for col, value in enumerate(["jp_initial", "Initial submission", "初版提出", "Active"], 1):
        category.cell(7, col, value)

    context = workbook.create_sheet("JP Context of Use")
    context["B3"] = "/PORP_IN000001UV/controlActProcess/subject/submissionUnit/component/contextOfUse/code/@code"
    context["B4"] = "2.16.840.1.113883.3.989.5.1.3.3.1.4.5"
    for col, value in enumerate(["Code", "Description (English)", "Description (Japanese)", "Keyword Type that can be applied to this CoU", "Remarks", "Status"], 1):
        context.cell(6, col, value)
    for row_num, row_values in enumerate([
        ["jp_m1.1", "Module 1.1", "第1.1部", "group title (O)", "", "Active"],
        ["jp_m5.3.7.1", "Clinical study reports", "臨床試験報告書", "study id_study title (O), study group order (O), site-id (O), document type (O), group title (O)", "", "Active"],
    ], 7):
        for col, value in enumerate(row_values, 1):
            context.cell(row_num, col, value)

    charset = workbook.create_sheet("JP Japanese Character Code")
    charset["B3"] = "/PORP_IN000001UV/controlActProcess/subject/submissionUnit/componentOf1/submission/componentOf/application/component/document/text@charset"
    charset["B4"] = "n/a"
    for col, value in enumerate(["Code", "Description (English)", "Description (Japanese)", "Status"], 1):
        charset.cell(6, col, value)
    for col, value in enumerate(["jp_utf8", "UTF-8", "UTF-8", "Active"], 1):
        charset.cell(7, col, value)

    cv_buffer = io.BytesIO()
    workbook.save(cv_buffer)

    oid_workbook = Workbook()
    oid_sheet = oid_workbook.active
    oid_sheet.title = "JP OID Listing"
    oid_sheet.append(["名前", "Ver.", "OID", "利用可能な申請", "説明", "備考"])
    oid_sheet.append([])
    oid_sheet.append(["ICH M8 OID List", None, None, None, None, None])
    oid_sheet.append([
        "JP Submission Unit", 3, "2.16.840.1.113883.3.989.5.1.3.3.1.1.3",
        "申請日が2022年4月1日以降", "JP Submission Unit", None
    ])
    oid_sheet.append([
        "JP Category Event", 5, "2.16.840.1.113883.3.989.5.1.3.3.1.2.5",
        "申請日が2022年4月1日以降", "JP Category Event", None
    ])
    oid_sheet.append([
        "JP Context of Use", 5, "2.16.840.1.113883.3.989.5.1.3.3.1.4.5",
        "申請日が2022年4月1日以降", "JP Context of Use", None
    ])
    oid_buffer = io.BytesIO()
    oid_workbook.save(oid_buffer)

    members = {
        "JP_eCTDv4_0_Implementation_Package_v1_6_0_5/JP_eCTDv4_0_CV_2026_12.xlsx": cv_buffer.getvalue(),
        "JP_eCTDv4_0_Implementation_Package_v1_6_0_5/JP_OID_Listing_261218.xlsx": oid_buffer.getvalue(),
        "JP_eCTDv4_0_Implementation_Package_v1_6_0_5/JP_Genericode/JP_CL1.xml": _genericode(
            "jp-submission-unit", "3", "2.16.840.1.113883.3.989.5.1.3.3.1.1.3",
            [("jp_ctd", "Submission of eCTD"), ("jp_other", "Other")]
        ).encode(),
        "JP_eCTDv4_0_Implementation_Package_v1_6_0_5/JP_Genericode/JP_CL2.xml": _genericode(
            "jp-category-event", "5", "2.16.840.1.113883.3.989.5.1.3.3.1.2.5",
            [("jp_initial", "Initial submission")]
        ).encode(),
        "JP_eCTDv4_0_Implementation_Package_v1_6_0_5/JP_Genericode/JP_CL4.xml": _genericode(
            "jp-context-of-use", "5", "2.16.840.1.113883.3.989.5.1.3.3.1.4.5",
            [("jp_m1.1", "Module 1.1"), ("jp_m5.3.7.1", "Clinical study reports")]
        ).encode(),
        "JP_eCTDv4_0_Implementation_Package_v1_6_0_5/JP_Genericode/jp-japanese-character-code.gc.xml": _genericode(
            "jp-japanese-character-code", "4", "n/a", [("jp_utf8", "UTF-8")]
        ).encode(),
    }
    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as archive:
        for name, payload in members.items():
            archive.writestr(name, payload)
    return path


@pytest.fixture
def pmda_package(tmp_path: Path) -> Path:
    return _build_package(tmp_path / "pmda-v1.6.0.5.zip")


def test_loads_japan_cv_and_cross_checks_workbook_genericode_and_oid(pmda_package: Path) -> None:
    package = load_pmda_japan_cv_package(pmda_package)

    assert package.package_version == "1.6.0.5"
    assert package.cv_version == "2026-12"
    assert package.oid_release == "2026-12-18"
    assert package.oid_crosswalk_verified is True
    assert len(package.code_sets) == 4
    submission = next(item for item in package.code_sets if item.name == "JP Submission Unit")
    assert submission.vocabulary.codes == frozenset({"jp_ctd", "jp_other"})
    assert submission.oid == "2.16.840.1.113883.3.989.5.1.3.3.1.1.3"
    charset = next(item for item in package.code_sets if item.name == "JP Japanese Character Code")
    assert charset.oid is None
    assert package.context_keyword_matrix["jp_m1.1"] == {"ich_keyword_type_11": False}
    assert package.context_keyword_matrix["jp_m5.3.7.1"]["ich-study-group-order"] is False


def test_validates_pmda_code_and_oid_pair(pmda_package: Path, tmp_path: Path) -> None:
    package = load_pmda_japan_cv_package(pmda_package)
    message = tmp_path / "message.xml"
    message.write_text(
        """<PORP_IN000001UV><controlActProcess><subject><submissionUnit>
        <code code="jp_ctd" codeSystem="2.16.840.1.113883.3.989.5.1.3.3.1.1.3"/>
        </submissionUnit></subject></controlActProcess></PORP_IN000001UV>""",
        encoding="utf-8",
    )
    assert validate_pmda_japan_cv_message(message, package) == ()


def test_pmda_oid_selection_uses_application_date_boundaries(pmda_package: Path) -> None:
    package = load_pmda_japan_cv_package(pmda_package)

    before_effective_date = select_pmda_oid_for_application(
        package, "JP Submission Unit", "2022-03-31"
    )
    on_effective_date = select_pmda_oid_for_application(
        package, "JP Submission Unit", "2022-04-01"
    )

    assert before_effective_date.status == "undetermined"
    assert on_effective_date.status == "selected"
    assert on_effective_date.oid == "2.16.840.1.113883.3.989.5.1.3.3.1.1.3"


def test_unresolved_pmda_oid_date_is_not_misreported_as_an_oid_mismatch(
    pmda_package: Path, tmp_path: Path
) -> None:
    package = load_pmda_japan_cv_package(pmda_package)
    message = tmp_path / "before-effective-date.xml"
    message.write_text(
        """<PORP_IN000001UV><controlActProcess><subject><submissionUnit>
        <code code="jp_ctd" codeSystem="2.16.840.1.113883.3.989.5.1.3.3.1.1.3"/>
        </submissionUnit></subject></controlActProcess></PORP_IN000001UV>""",
        encoding="utf-8",
    )

    findings = validate_pmda_japan_cv_message(
        message, package, application_date="2022-03-31"
    )

    assert len(findings) == 1
    assert findings[0].rule_id == "JP-ECTD4-OID-DATE-001"
    assert findings[0].severity == "warning"
    assert "not evaluable" in findings[0].message


def test_date_aware_pmda_validation_flags_oid_not_effective_for_application_date(
    pmda_package: Path, tmp_path: Path
) -> None:
    package = load_pmda_japan_cv_package(pmda_package)
    message = tmp_path / "message.xml"
    message.write_text(
        """<PORP_IN000001UV><controlActProcess><subject><submissionUnit>
        <code code="jp_ctd" codeSystem="2.16.840.1.113883.3.989.5.1.3.3.1.2.5"/>
        </submissionUnit></subject></controlActProcess></PORP_IN000001UV>""",
        encoding="utf-8",
    )

    findings = validate_pmda_japan_cv_message(
        message, package, application_date="2026-12-22"
    )

    assert len(findings) == 1
    assert findings[0].rule_id == "JP-ECTD4-CV-OID-001"
    assert "assigned to JP Category Event, not JP Submission Unit" in findings[0].message


def test_historical_oid_selection_does_not_apply_current_cv_membership(
    pmda_package: Path, tmp_path: Path
) -> None:
    package = load_pmda_japan_cv_package(pmda_package)
    current = next(
        item for item in package.oid_registrations
        if item.code_set_name == "JP Submission Unit"
    )
    historical_oid = "2.16.840.1.113883.3.989.5.1.3.3.1.1.99"
    package = replace(
        package,
        oid_registrations=(
            *package.oid_registrations,
            JapanOIDRegistration(
                code_set_name="JP Submission Unit",
                version="2",
                oid=historical_oid,
                availability_text="申請日が2020年4月1日以降",
                availability_kind="from",
                available_from=__import__("datetime").date(2020, 4, 1),
            ),
        ),
    )
    message = tmp_path / "historical.xml"
    message.write_text(
        f"""<PORP_IN000001UV><controlActProcess><subject><submissionUnit>
        <code code="not-in-current-cv" codeSystem="{historical_oid}"/>
        </submissionUnit></subject></controlActProcess></PORP_IN000001UV>""",
        encoding="utf-8",
    )

    findings = validate_pmda_japan_cv_message(
        message, package, application_date="2021-06-01"
    )

    assert len(findings) == 1
    assert findings[0].rule_id == "JP-ECTD4-CV-HIST-001"
    assert "Historical code membership is not evaluated" in findings[0].message


def test_reports_unknown_code_for_matching_pmda_oid(pmda_package: Path, tmp_path: Path) -> None:
    package = load_pmda_japan_cv_package(pmda_package)
    message = tmp_path / "message.xml"
    message.write_text(
        """<PORP_IN000001UV><controlActProcess><subject><submissionUnit>
        <code code="not-in-pmda" codeSystem="2.16.840.1.113883.3.989.5.1.3.3.1.1.3"/>
        </submissionUnit></subject></controlActProcess></PORP_IN000001UV>""",
        encoding="utf-8",
    )
    findings = validate_pmda_japan_cv_message(message, package)
    assert len(findings) == 1
    assert findings[0].rule_id == "JP-eCTD4-075"
    assert findings[0].code == "not-in-pmda"


def test_rejects_workbook_genericode_code_inventory_mismatch(pmda_package: Path, tmp_path: Path) -> None:
    with zipfile.ZipFile(pmda_package) as original:
        replacement = tmp_path / "tampered.zip"
        with zipfile.ZipFile(replacement, "w", zipfile.ZIP_DEFLATED) as target:
            for name in original.namelist():
                data = original.read(name)
                if name.endswith("JP_CL1.xml"):
                    data = data.replace(b"jp_ctd", b"jp_bad")
                target.writestr(name, data)
    with pytest.raises(ValueError, match="code inventories differ"):
        load_pmda_japan_cv_package(replacement)


def test_rejects_unsafe_archive_path(tmp_path: Path) -> None:
    source = tmp_path / "unsafe.zip"
    with zipfile.ZipFile(source, "w") as archive:
        archive.writestr("../escape.txt", "not allowed")
    with pytest.raises(ValueError, match="Unsafe path"):
        load_pmda_japan_cv_package(source)


def test_reports_wrong_known_pmda_oid_for_field(pmda_package: Path, tmp_path: Path) -> None:
    package = load_pmda_japan_cv_package(pmda_package)
    message = tmp_path / "message.xml"
    message.write_text(
        """<PORP_IN000001UV><controlActProcess><subject><submissionUnit>
        <code code="jp_ctd" codeSystem="2.16.840.1.113883.3.989.5.1.3.3.1.2.5"/>
        </submissionUnit></subject></controlActProcess></PORP_IN000001UV>""",
        encoding="utf-8",
    )
    findings = validate_pmda_japan_cv_message(message, package)
    assert len(findings) == 1
    assert findings[0].rule_id == "JP-ECTD4-CV-OID-001"


def test_warns_when_pmda_jp_other_is_used(pmda_package: Path, tmp_path: Path) -> None:
    package = load_pmda_japan_cv_package(pmda_package)
    message = tmp_path / "message.xml"
    message.write_text(
        """<PORP_IN000001UV><controlActProcess><subject><submissionUnit>
        <code code="jp_other" codeSystem="2.16.840.1.113883.3.989.5.1.3.3.1.1.3"/>
        </submissionUnit></subject></controlActProcess></PORP_IN000001UV>""",
        encoding="utf-8",
    )
    findings = validate_pmda_japan_cv_message(message, package)
    assert len(findings) == 1
    assert findings[0].severity == "warning"
    assert findings[0].rule_id == "JP-eCTD4-075"


def _ich_keyword_package():
    keyword_oid = "2.16.840.1.113883.3.989.2.2.1.5.4"
    document_oid = "2.16.840.1.113883.3.989.2.2.1.3.4"
    study_order_oid = "2.16.840.1.113883.3.989.2.2.1.12.2"
    vocabulary = Vocabulary(
        vocabulary_id="ich-keyword-definition-type",
        version="7",
        codes=frozenset({"ich_keyword_type_8", "ich_keyword_type_11"}),
        code_system_oid=keyword_oid,
    )
    return SimpleNamespace(
        vocabularies=(vocabulary,),
        keyword_type_by_oid={
            document_oid: "ich-document",
            study_order_oid: "ich-study-group-order",
            "2.16.840.1.113883.3.989.2.2.1.4.2": "ich-duration",
        },
        keyword_type_by_code={
            "ich_keyword_type_8": "ich_keyword_type_8",
            "ich_keyword_type_11": "ich_keyword_type_11",
        },
    )


def _context_message(context_code: str, keywords: str, definitions: str, document_path: str) -> etree._Element:
    return etree.fromstring(
        f"""<message><submissionUnit>
        <component><contextOfUse>
          <code code="{context_code}" codeSystem="2.16.840.1.113883.3.989.5.1.3.3.1.4.5"/>
          <derivedFrom><documentReference><id root="doc-1"/></documentReference></derivedFrom>
          {keywords}
        </contextOfUse></component>
        <componentOf1><submission><componentOf><application><referencedBy>
          {definitions}
        </referencedBy></application></componentOf></submission></componentOf1>
        </submissionUnit>
        <document><id root="doc-1"/><text><reference value="{document_path}"/></text></document>
        </message>"""
    )


def test_pmda_context_keyword_matrix_allows_declared_sender_keyword_type(pmda_package: Path) -> None:
    package = load_pmda_japan_cv_package(pmda_package)
    ich = _ich_keyword_package()
    keywords = '<referencedBy><keyword><code code="GT-1" codeSystem="list-group"/></keyword></referencedBy>'
    definitions = f'''<keywordDefinition>
      <code code="ich_keyword_type_11" codeSystem="{ich.keyword_type_by_code and "2.16.840.1.113883.3.989.2.2.1.5.4"}"/>
      <value><item code="GT-1" codeSystem="list-group"/></value>
    </keywordDefinition>'''
    root = _context_message("jp_m1.1", keywords, definitions, "m1/11/1.pdf")

    findings = validate_pmda_context_keyword_matrix(root, package, ich, ectd_type="a")

    assert findings == ()


def test_pmda_context_keyword_matrix_rejects_unpermitted_keyword_type(pmda_package: Path) -> None:
    package = load_pmda_japan_cv_package(pmda_package)
    ich = _ich_keyword_package()
    keywords = '<referencedBy><keyword><code code="DT-1" codeSystem="2.16.840.1.113883.3.989.2.2.1.3.4"/></keyword></referencedBy>'
    root = _context_message("jp_m1.1", keywords, "", "m1/11/1.pdf")

    findings = validate_pmda_context_keyword_matrix(root, package, ich, ectd_type="a")

    assert len(findings) == 1
    assert findings[0].rule_id == "JP-eCTD4-139"


def test_pmda_context_keyword_matrix_detects_duplicate_types(pmda_package: Path) -> None:
    package = load_pmda_japan_cv_package(pmda_package)
    ich = _ich_keyword_package()
    keywords = (
        '<referencedBy><keyword><code code="GT-1" codeSystem="list-a"/></keyword></referencedBy>'
        '<referencedBy><keyword><code code="GT-2" codeSystem="list-b"/></keyword></referencedBy>'
    )
    definitions = f'''<keywordDefinition>
      <code code="ich_keyword_type_11" codeSystem="2.16.840.1.113883.3.989.2.2.1.5.4"/>
      <value><item code="GT-1" codeSystem="list-a"/></value>
    </keywordDefinition>
    <keywordDefinition>
      <code code="ich_keyword_type_11" codeSystem="2.16.840.1.113883.3.989.2.2.1.5.4"/>
      <value><item code="GT-2" codeSystem="list-b"/></value>
    </keywordDefinition>'''
    root = _context_message("jp_m1.1", keywords, definitions, "m1/11/1.pdf")

    findings = validate_pmda_context_keyword_matrix(root, package, ich, ectd_type="a")

    assert len(findings) == 1
    assert findings[0].rule_id == "JP-eCTD4-141"


def test_pmda_context_keyword_matrix_requires_study_id_with_study_group_order(pmda_package: Path) -> None:
    package = load_pmda_japan_cv_package(pmda_package)
    ich = _ich_keyword_package()
    keywords = '<referencedBy><keyword><code code="1" codeSystem="2.16.840.1.113883.3.989.2.2.1.12.2"/></keyword></referencedBy>'
    root = _context_message("jp_m5.3.7.1", keywords, "", "m5/3/7/1/report.pdf")

    findings = validate_pmda_context_keyword_matrix(root, package, ich, ectd_type="a")

    assert len(findings) == 1
    assert findings[0].rule_id == "JP-eCTD4-142"


def test_pmda_context_keyword_matrix_checks_electronic_data_scope(pmda_package: Path) -> None:
    package = _package_with_study_data_keyword_sets(load_pmda_japan_cv_package(pmda_package))
    ich = _ich_keyword_package()
    keywords = (
        '<referencedBy><keyword><code code="P1Y" codeSystem="2.16.840.1.113883.3.989.2.2.1.4.2"/></keyword></referencedBy>'
        + _special_keyword("category-1", "2.16.840.1.113883.3.989.5.1.3.3.1.20.1")
        + _special_keyword("jp_non_cp", "2.16.840.1.113883.3.989.5.1.3.3.1.21.1")
    )
    root = _context_message("jp_m5.3.7.1", keywords, "", "m5/datasets/tabulation/sdtm/file.xpt")

    findings = validate_pmda_context_keyword_matrix(root, package, ich, ectd_type="a")

    assert any(item.rule_id == "JP-eCTD4-140" for item in findings)
    assert not any(item.rule_id == "JP-eCTD4-143" for item in findings)


def test_pmda_context_keyword_matrix_enforces_required_flag_when_present(pmda_package: Path) -> None:
    package = load_pmda_japan_cv_package(pmda_package)
    ich = _ich_keyword_package()
    matrix = dict(package.context_keyword_matrix)
    matrix["jp_m1.1"] = {"ich_keyword_type_11": True}
    package = replace(package, context_keyword_matrix=matrix)
    root = _context_message("jp_m1.1", "", "", "m1/11/1.pdf")

    findings = validate_pmda_context_keyword_matrix(root, package, ich)

    assert len(findings) == 1
    assert findings[0].rule_id == "JP-eCTD4-138"


_ICH_OIDS = {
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


def _build_ich_cv_package(path: Path) -> Path:
    workbook = Workbook()
    sheet = workbook.active
    sheet.title = "ICH Context of Use"
    sheet.append(["Code", "Description", "Keyword Type", "Remarks", "Status"])
    for _ in range(7):
        sheet.append([None, None, None, None, None])
    sheet.append([
        "ich_5.3.5.1", "Clinical study reports",
        "study id_study title (R), document type (R), indication (R), "
        "type of control (R), site-id (O), study group order (O), group title (O)",
        None, "Active",
    ])
    sheet.append(["known", "Synthetic heading", "indication (R)", None, "Active"])
    for index in range(140):
        sheet.append([f"synthetic_{index}", "Synthetic heading", None, None, "Active"])
    workbook_bytes = io.BytesIO()
    workbook.save(workbook_bytes)

    def genericode(name: str, oid: str) -> bytes:
        codes = (
            ["ich_keyword_type_1", "ich_keyword_type_8", "ich_keyword_type_11"]
            if name == "ich-keyword-definition-type" else ["known"]
        )
        rows = "".join(
            f"<Row><Value ColumnRef='code'><SimpleValue>{code}</SimpleValue></Value>"
            "<Value ColumnRef='status'><SimpleValue>Active</SimpleValue></Value></Row>"
            for code in codes
        )
        return (
            "<CodeList xmlns='http://docs.oasis-open.org/codelist/ns/genericode/1.0/'>"
            f"<Identification><ShortName>{name}</ShortName><Version>7</Version>"
            f"<CanonicalVersionUri>{oid}</CanonicalVersionUri></Identification>"
            "<ColumnSet><Column Id='code'/><Column Id='status'/></ColumnSet>"
            f"<SimpleCodeList>{rows}</SimpleCodeList></CodeList>"
        ).encode()

    nested = io.BytesIO()
    with zipfile.ZipFile(nested, "w", zipfile.ZIP_DEFLATED) as archive:
        for index, (name, oid) in enumerate(_ICH_OIDS.items()):
            archive.writestr(f"Genericode/{index:02d}-{name}.xml", genericode(name, oid))
    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as archive:
        archive.writestr("package/ICH_eCTDv4_0_CV_v7.xlsx", workbook_bytes.getvalue())
        archive.writestr("package/Genericode.zip", nested.getvalue())
        archive.writestr("package/ReadMe_eCTD v4_0_CV_Package_v1.0.3.pdf", b"readme-placeholder")
    return path


def test_pmda_validation_mode_all_vs_latest_only_scopes_sequence_cv_checks(
    pmda_package: Path, tmp_path: Path
) -> None:
    ich_package = _build_ich_cv_package(tmp_path / "ich-cv-mode.zip")
    root = tmp_path / "receipt-123"
    first = root / "1"
    latest = root / "2"
    first.mkdir(parents=True)
    latest.mkdir(parents=True)
    (first / "submissionunit.xml").write_text(
        """<PORP_IN000001UV><controlActProcess><subject><submissionUnit>
        <code code="not-in-pmda" codeSystem="2.16.840.1.113883.3.989.5.1.3.3.1.1.3"/>
        </submissionUnit></subject></controlActProcess></PORP_IN000001UV>""",
        encoding="utf-8",
    )
    (latest / "submissionunit.xml").write_text(
        """<PORP_IN000001UV><controlActProcess><subject><submissionUnit>
        <code code="jp_ctd" codeSystem="2.16.840.1.113883.3.989.5.1.3.3.1.1.3"/>
        </submissionUnit></subject></controlActProcess></PORP_IN000001UV>""",
        encoding="utf-8",
    )
    profile = Path(__file__).resolve().parents[1] / "profiles" / "japan_ectd_4_0.yaml"
    all_log: list[dict] = []
    latest_log: list[dict] = []

    validate_submission(
        root, profile_path=profile, jp_cv_package_path=pmda_package,
        ich_cv_package_path=ich_package, jp_application_date="2026-12-22",
        jp_validation_mode="all", execution_log=all_log,
    )
    validate_submission(
        root, profile_path=profile, jp_cv_package_path=pmda_package,
        ich_cv_package_path=ich_package, jp_application_date="2026-12-22",
        jp_validation_mode="latest", execution_log=latest_log,
    )

    all_execution = next(x for x in all_log if x["rule_id"] == "JP-ECTD4-CV-PRECHECK")
    latest_execution = next(x for x in latest_log if x["rule_id"] == "JP-ECTD4-CV-PRECHECK")
    assert all_execution["status"] == "executed"
    assert all_execution["finding_count"] == 1
    assert latest_execution["status"] == "executed"
    assert latest_execution["finding_count"] == 0


def test_pmda_validation_mode_rejects_unknown_mode_as_not_evaluable(
    pmda_package: Path, tmp_path: Path
) -> None:
    ich_package = _build_ich_cv_package(tmp_path / "ich-cv-invalid-mode.zip")
    sequence = tmp_path / "receipt-123" / "1"
    sequence.mkdir(parents=True)
    (sequence / "submissionunit.xml").write_text(
        """<PORP_IN000001UV><controlActProcess><subject><submissionUnit>
        <code code="jp_ctd" codeSystem="2.16.840.1.113883.3.989.5.1.3.3.1.1.3"/>
        </submissionUnit></subject></controlActProcess></PORP_IN000001UV>""",
        encoding="utf-8",
    )
    profile = Path(__file__).resolve().parents[1] / "profiles" / "japan_ectd_4_0.yaml"
    execution_log: list[dict] = []

    validate_submission(
        sequence.parent, profile_path=profile, jp_cv_package_path=pmda_package,
        ich_cv_package_path=ich_package, jp_validation_mode="newest",
        execution_log=execution_log,
    )

    execution = next(x for x in execution_log if x["rule_id"] == "JP-ECTD4-CV-PRECHECK")
    assert execution["status"] == "not_evaluable"
    assert "jp_validation_mode must be 'all' or 'latest'" in execution["detail"]


def test_validate_submission_runs_pmda_cv_wrapper_with_both_official_package_inputs(
    pmda_package: Path, tmp_path: Path
) -> None:
    ich_package = _build_ich_cv_package(tmp_path / "ich-cv.zip")
    sequence = tmp_path / "receipt-123" / "1"
    sequence.mkdir(parents=True)
    (sequence / "submissionunit.xml").write_text(
        """<PORP_IN000001UV><controlActProcess><subject><submissionUnit>
        <code code="jp_ctd" codeSystem="2.16.840.1.113883.3.989.5.1.3.3.1.1.3"/>
        </submissionUnit></subject></controlActProcess></PORP_IN000001UV>""",
        encoding="utf-8",
    )
    profile = Path(__file__).resolve().parents[1] / "profiles" / "japan_ectd_4_0.yaml"
    execution_log = []

    validate_submission(
        sequence.parent,
        profile_path=profile,
        jp_cv_package_path=pmda_package,
        ich_cv_package_path=ich_package,
        jp_application_date="2026-12-22",
        jp_ectd_type="a",
        execution_log=execution_log,
    )

    execution = next(
        item for item in execution_log
        if item["rule_id"] == "JP-ECTD4-CV-PRECHECK"
    )
    assert execution["status"] == "executed"
    assert execution["finding_count"] == 0


def _package_with_study_data_keyword_sets(package: JapanCVPackage):
    special = (
        ("JP Study Data Category", "jp-study-data-category", "2.16.840.1.113883.3.989.5.1.3.3.1.20.1"),
        ("JP Analysis Type", "jp-analysis-type", "2.16.840.1.113883.3.989.5.1.3.3.1.21.1"),
        ("JP Terminology(Tabulation)", "jp-terminology(tabulation)", "2.16.840.1.113883.3.989.5.1.3.3.1.22.1"),
        ("JP Terminology(Analysis)", "jp-terminology(analysis)", "2.16.840.1.113883.3.989.5.1.3.3.1.15.14"),
    )
    additions = tuple(
        JapanCodeSet(
            name=name, vocabulary_id=vocabulary_id, version="1", oid=oid,
            xpath="/message/keyword/@code", genericode_file=f"{vocabulary_id}.xml",
            vocabulary=Vocabulary(
                vocabulary_id=vocabulary_id, version="1",
                codes=frozenset({"jp_non_cp", "jp_cp"}),
                code_system_oid=oid,
            ),
        )
        for name, vocabulary_id, oid in special
    )
    return replace(package, code_sets=(*package.code_sets, *additions))


def _special_keyword(code: str, oid: str) -> str:
    return (
        f'<referencedBy><keyword><code code="{code}" codeSystem="{oid}"/>'
        '</keyword></referencedBy>'
    )


def test_pmda_rule_143_requires_study_category_and_analysis_type_for_type_a(
    pmda_package: Path,
) -> None:
    package = _package_with_study_data_keyword_sets(load_pmda_japan_cv_package(pmda_package))
    root = _context_message("jp_m5.3.7.1", "", "", "m5/datasets/tabulation/sdtm/file.xpt")

    findings = validate_pmda_context_keyword_matrix(root, package, _ich_keyword_package(), ectd_type="a")

    assert {item.rule_id for item in findings} >= {"JP-eCTD4-143"}


def test_pmda_rule_147_requires_document_description_for_non_jp_non_cp_analysis_type(
    pmda_package: Path,
) -> None:
    package = _package_with_study_data_keyword_sets(load_pmda_japan_cv_package(pmda_package))
    analysis_oid = "2.16.840.1.113883.3.989.5.1.3.3.1.21.1"
    root = _context_message(
        "jp_m5.3.7.1",
        _special_keyword("jp_cp", analysis_oid),
        "",
        "m5/datasets/tabulation/sdtm/file.xpt",
    )

    findings = validate_pmda_context_keyword_matrix(root, package, _ich_keyword_package(), ectd_type="a")

    assert any(item.rule_id == "JP-eCTD4-147" for item in findings)


def test_pmda_rule_147_accepts_description_and_exempts_jp_non_cp(
    pmda_package: Path,
) -> None:
    package = _package_with_study_data_keyword_sets(load_pmda_japan_cv_package(pmda_package))
    analysis_oid = "2.16.840.1.113883.3.989.5.1.3.3.1.21.1"
    root = _context_message(
        "jp_m5.3.7.1",
        _special_keyword("jp_non_cp", analysis_oid),
        "",
        "m5/datasets/tabulation/sdtm/file.xpt",
    )
    text_node = root.xpath(".//*[local-name()='document']/*[local-name()='text']")[0]
    etree.SubElement(text_node, "description", value="Clinical pharmacology dataset")

    findings = validate_pmda_context_keyword_matrix(root, package, _ich_keyword_package(), ectd_type="a")

    assert not any(item.rule_id == "JP-eCTD4-147" for item in findings)


def test_pmda_rule_148_requires_tabulation_terminology_for_sdtm_path(
    pmda_package: Path,
) -> None:
    package = _package_with_study_data_keyword_sets(load_pmda_japan_cv_package(pmda_package))
    root = _context_message("jp_m5.3.7.1", "", "", "m5/datasets/tabulation/sdtm/file.xpt")

    findings = validate_pmda_context_keyword_matrix(root, package, _ich_keyword_package(), ectd_type="b")

    assert any(item.rule_id == "JP-eCTD4-148" for item in findings)


def test_pmda_rule_149_requires_analysis_terminology_for_adam_paths(
    pmda_package: Path,
) -> None:
    package = _package_with_study_data_keyword_sets(load_pmda_japan_cv_package(pmda_package))
    root = _context_message("jp_m5.3.7.1", "", "", "m5/datasets/analysis/adam/file.xpt")

    findings = validate_pmda_context_keyword_matrix(
        root, package, _ich_keyword_package(), ectd_type="b"
    )

    assert any(item.rule_id == "JP-eCTD4-149" for item in findings)


def test_pmda_rule_149_accepts_analysis_terminology_for_adam_j_path(
    pmda_package: Path,
) -> None:
    package = _package_with_study_data_keyword_sets(load_pmda_japan_cv_package(pmda_package))
    analysis_oid = "2.16.840.1.113883.3.989.5.1.3.3.1.15.14"
    root = _context_message(
        "jp_m5.3.7.1",
        _special_keyword("jp_adam_20260925", analysis_oid),
        "",
        "m5/datasets/analysis/adam_j/file.xpt",
    )

    findings = validate_pmda_context_keyword_matrix(
        root, package, _ich_keyword_package(), ectd_type="a"
    )

    assert not any(item.rule_id == "JP-eCTD4-149" for item in findings)


def test_pmda_rule_149_uses_directory_boundaries_and_type_scope(
    pmda_package: Path,
) -> None:
    package = _package_with_study_data_keyword_sets(load_pmda_japan_cv_package(pmda_package))
    root = _context_message("jp_m5.3.7.1", "", "", "m5/datasets/analysis/adam_extra/file.xpt")

    type_a = validate_pmda_context_keyword_matrix(
        root, package, _ich_keyword_package(), ectd_type="a"
    )
    type_c = validate_pmda_context_keyword_matrix(
        root, package, _ich_keyword_package(), ectd_type="c"
    )

    assert not any(item.rule_id == "JP-eCTD4-149" for item in type_a)
    assert not any(item.rule_id == "JP-eCTD4-149" for item in type_c)


def test_pmda_study_data_rules_are_not_guessed_without_submission_type(
    pmda_package: Path,
) -> None:
    package = _package_with_study_data_keyword_sets(load_pmda_japan_cv_package(pmda_package))
    root = _context_message("jp_m5.3.7.1", "", "", "m5/datasets/tabulation/sdtm_j/file.xpt")

    findings = validate_pmda_context_keyword_matrix(root, package, _ich_keyword_package())

    assert any(item.rule_id == "JP-ECTD4-TYPE-001" and item.severity == "warning" for item in findings)
    assert not any(item.rule_id in {"JP-eCTD4-143", "JP-eCTD4-147", "JP-eCTD4-148", "JP-eCTD4-149"} for item in findings)


def test_pmda_rule_144_prohibits_study_data_keywords_on_non_study_document_for_types_a_and_c(
    pmda_package: Path,
) -> None:
    package = _package_with_study_data_keyword_sets(load_pmda_japan_cv_package(pmda_package))
    study_category_oid = "2.16.840.1.113883.3.989.5.1.3.3.1.20.1"
    root = _context_message(
        "jp_m1.1",
        _special_keyword("category-1", study_category_oid),
        "",
        "m1/11/1.pdf",
    )

    type_a = validate_pmda_context_keyword_matrix(
        root, package, _ich_keyword_package(), ectd_type="a"
    )
    type_c = validate_pmda_context_keyword_matrix(
        root, package, _ich_keyword_package(), ectd_type="c"
    )
    type_b = validate_pmda_context_keyword_matrix(
        root, package, _ich_keyword_package(), ectd_type="b"
    )

    assert any(item.rule_id == "JP-eCTD4-144" for item in type_a)
    assert any(item.rule_id == "JP-eCTD4-144" for item in type_c)
    assert not any(item.rule_id == "JP-eCTD4-144" for item in type_b)


def test_pmda_rule_145_requires_study_data_category_for_every_type_b_context(
    pmda_package: Path,
) -> None:
    package = _package_with_study_data_keyword_sets(load_pmda_japan_cv_package(pmda_package))
    root = _context_message("jp_m1.1", "", "", "m1/11/1.pdf")

    findings = validate_pmda_context_keyword_matrix(
        root, package, _ich_keyword_package(), ectd_type="b"
    )

    assert any(item.rule_id == "JP-eCTD4-145" for item in findings)
    assert not any(item.rule_id == "JP-eCTD4-146" for item in findings)


def test_pmda_rule_145_accepts_study_data_category_for_type_b_context(
    pmda_package: Path,
) -> None:
    package = _package_with_study_data_keyword_sets(load_pmda_japan_cv_package(pmda_package))
    category_oid = "2.16.840.1.113883.3.989.5.1.3.3.1.20.1"
    root = _context_message(
        "jp_m1.1",
        _special_keyword("category-1", category_oid),
        "",
        "m1/11/1.pdf",
    )

    findings = validate_pmda_context_keyword_matrix(
        root, package, _ich_keyword_package(), ectd_type="b"
    )

    assert not any(item.rule_id == "JP-eCTD4-145" for item in findings)


def test_pmda_rule_146_prohibits_study_data_category_for_type_c(
    pmda_package: Path,
) -> None:
    package = _package_with_study_data_keyword_sets(load_pmda_japan_cv_package(pmda_package))
    category_oid = "2.16.840.1.113883.3.989.5.1.3.3.1.20.1"
    root = _context_message(
        "jp_m5.3.7.1",
        _special_keyword("category-1", category_oid),
        "",
        "m5/datasets/study-1/data.xpt",
    )

    type_c = validate_pmda_context_keyword_matrix(
        root, package, _ich_keyword_package(), ectd_type="c"
    )
    type_a = validate_pmda_context_keyword_matrix(
        root, package, _ich_keyword_package(), ectd_type="a"
    )
    type_b = validate_pmda_context_keyword_matrix(
        root, package, _ich_keyword_package(), ectd_type="b"
    )

    assert any(item.rule_id == "JP-eCTD4-146" for item in type_c)
    assert not any(item.rule_id == "JP-eCTD4-146" for item in type_a)
    assert not any(item.rule_id == "JP-eCTD4-146" for item in type_b)


def test_pmda_rule_145_applies_to_ich_context_of_use_codes_for_type_b(
    pmda_package: Path,
) -> None:
    package = _package_with_study_data_keyword_sets(load_pmda_japan_cv_package(pmda_package))
    root = _context_message("jp_m1.1", "", "", "m1/11/1.pdf")
    context_code = root.xpath(".//*[local-name()='contextOfUse']/*[local-name()='code']")[0]
    context_code.set("code", "ich_m5.3.7.1")
    context_code.set("codeSystem", "2.16.840.1.113883.3.989.2.2.1.1.6")

    findings = validate_pmda_context_keyword_matrix(
        root, package, _ich_keyword_package(), ectd_type="b"
    )

    assert any(item.rule_id == "JP-eCTD4-145" for item in findings)


def test_pmda_rule_146_applies_to_ich_context_of_use_codes_for_type_c(
    pmda_package: Path,
) -> None:
    package = _package_with_study_data_keyword_sets(load_pmda_japan_cv_package(pmda_package))
    category_oid = "2.16.840.1.113883.3.989.5.1.3.3.1.20.1"
    root = _context_message(
        "jp_m1.1",
        _special_keyword("category-1", category_oid),
        "",
        "m1/11/1.pdf",
    )
    context_code = root.xpath(".//*[local-name()='contextOfUse']/*[local-name()='code']")[0]
    context_code.set("code", "ich_m5.3.7.1")
    context_code.set("codeSystem", "2.16.840.1.113883.3.989.2.2.1.1.6")

    findings = validate_pmda_context_keyword_matrix(
        root, package, _ich_keyword_package(), ectd_type="c"
    )

    assert any(item.rule_id == "JP-eCTD4-146" for item in findings)

def test_pmda_rule_147_is_not_evaluable_when_document_reference_is_unresolved(
    pmda_package: Path,
) -> None:
    package = _package_with_study_data_keyword_sets(load_pmda_japan_cv_package(pmda_package))
    analysis_oid = "2.16.840.1.113883.3.989.5.1.3.3.1.21.1"
    root = _context_message(
        "jp_m5.3.7.1",
        _special_keyword("jp_cp", analysis_oid),
        "",
        "m5/datasets/tabulation/sdtm/file.xpt",
    )
    root.xpath(".//*[local-name()='documentReference']/*[local-name()='id']")[0].set("root", "missing-doc")

    findings = validate_pmda_context_keyword_matrix(
        root, package, _ich_keyword_package(), ectd_type="a"
    )

    not_evaluable = [
        item for item in findings
        if item.rule_id == "JP-eCTD4-147" and item.severity == "warning"
    ]
    assert len(not_evaluable) == 1
    assert "not_evaluable" in not_evaluable[0].message


def test_pmda_rule_147_treats_duplicate_document_ids_as_ambiguous(
    pmda_package: Path,
) -> None:
    package = _package_with_study_data_keyword_sets(load_pmda_japan_cv_package(pmda_package))
    analysis_oid = "2.16.840.1.113883.3.989.5.1.3.3.1.21.1"
    root = _context_message(
        "jp_m5.3.7.1",
        _special_keyword("jp_cp", analysis_oid),
        "",
        "m5/datasets/tabulation/sdtm/file.xpt",
    )
    duplicate = etree.fromstring(
        '<document><id root="doc-1"/><text><description value="Duplicate"/></text></document>'
    )
    root.append(duplicate)

    findings = validate_pmda_context_keyword_matrix(
        root, package, _ich_keyword_package(), ectd_type="a"
    )

    not_evaluable = [
        item for item in findings
        if item.rule_id == "JP-eCTD4-147" and item.severity == "warning"
    ]
    assert len(not_evaluable) == 1
    assert "2 matching Documents" in not_evaluable[0].message


def test_pmda_study_data_rules_are_excluded_for_type_c(
    pmda_package: Path,
) -> None:
    package = _package_with_study_data_keyword_sets(load_pmda_japan_cv_package(pmda_package))
    analysis_oid = "2.16.840.1.113883.3.989.5.1.3.3.1.21.1"
    root = _context_message(
        "jp_m5.3.7.1",
        _special_keyword("jp_cp", analysis_oid),
        "",
        "m5/datasets/tabulation/sdtm/file.xpt",
    )

    findings = validate_pmda_context_keyword_matrix(
        root, package, _ich_keyword_package(), ectd_type="c"
    )

    assert not any(
        item.rule_id in {"JP-eCTD4-143", "JP-eCTD4-147", "JP-eCTD4-148"}
        for item in findings
    )


def test_pmda_study_data_path_matching_rejects_near_miss_directories(
    pmda_package: Path,
) -> None:
    package = _package_with_study_data_keyword_sets(load_pmda_japan_cv_package(pmda_package))
    root = _context_message(
        "jp_m5.3.7.1",
        "",
        "",
        "m5/datasets-old/tabulation/sdtm_extra/file.xpt",
    )

    findings = validate_pmda_context_keyword_matrix(
        root, package, _ich_keyword_package(), ectd_type="a"
    )

    assert not any(
        item.rule_id in {"JP-eCTD4-143", "JP-eCTD4-147", "JP-eCTD4-148"}
        for item in findings
    )


def _study_id_keyword(code: str) -> tuple[str, str]:
    oid = "2.16.840.1.113883.3.989.2.2.1.5.4"
    keyword = (
        '<referencedBy><keyword><code '
        f'code="{code}" codeSystem="study-id-list"/>'
        '</keyword></referencedBy>'
    )
    definition = (
        '<keywordDefinition>'
        f'<code code="ich_keyword_type_8" codeSystem="{oid}"/>'
        '<value><item code="' + code + '" codeSystem="study-id-list"/>'
        '</value></keywordDefinition>'
    )
    return keyword, definition


def test_pmda_rule_150_matches_study_id_folder_case_insensitively(pmda_package: Path) -> None:
    package = _package_with_study_data_keyword_sets(load_pmda_japan_cv_package(pmda_package))
    keyword, definition = _study_id_keyword("abc-123_Study title")
    root = _context_message(
        "jp_m5.3.7.1", keyword, definition,
        "m5/datasets/ABC-123/tabulation/sdtm/data.xpt",
    )

    findings = validate_pmda_context_keyword_matrix(
        root, package, _ich_keyword_package(), ectd_type="a"
    )

    assert not any(item.rule_id == "JP-eCTD4-150" for item in findings)


def test_pmda_rule_150_reports_study_id_folder_mismatch(pmda_package: Path) -> None:
    package = _package_with_study_data_keyword_sets(load_pmda_japan_cv_package(pmda_package))
    keyword, definition = _study_id_keyword("study-001_Study title")
    root = _context_message(
        "jp_m5.3.7.1", keyword, definition,
        "m5/datasets/study-002/analysis/adam/data.xpt",
    )

    findings = validate_pmda_context_keyword_matrix(
        root, package, _ich_keyword_package(), ectd_type="b"
    )

    assert any(item.rule_id == "JP-eCTD4-150" and "study-002" in item.message for item in findings)


def test_pmda_rule_150_is_not_evaluable_without_study_id_folder(pmda_package: Path) -> None:
    package = _package_with_study_data_keyword_sets(load_pmda_japan_cv_package(pmda_package))
    keyword, definition = _study_id_keyword("study-001_Study title")
    root = _context_message(
        "jp_m5.3.7.1", keyword, definition,
        "m5/datasets/tabulation/sdtm/data.xpt",
    )

    findings = validate_pmda_context_keyword_matrix(
        root, package, _ich_keyword_package(), ectd_type="a"
    )

    assert any(
        item.rule_id == "JP-eCTD4-150" and item.severity == "warning"
        and "not_evaluable" in item.message
        for item in findings
    )


def test_pmda_rule_150_is_excluded_for_type_c(pmda_package: Path) -> None:
    package = _package_with_study_data_keyword_sets(load_pmda_japan_cv_package(pmda_package))
    keyword, definition = _study_id_keyword("study-001_Study title")
    root = _context_message(
        "jp_m5.3.7.1", keyword, definition,
        "m5/datasets/study-002/tabulation/sdtm/data.xpt",
    )

    findings = validate_pmda_context_keyword_matrix(
        root, package, _ich_keyword_package(), ectd_type="c"
    )

    assert not any(item.rule_id == "JP-eCTD4-150" for item in findings)
