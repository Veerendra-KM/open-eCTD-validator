from __future__ import annotations

import io
import zipfile
from pathlib import Path

import pytest
from openpyxl import Workbook

from open_ectd_validator.v4.jp_cv_package import (
    load_pmda_japan_cv_package,
    validate_pmda_japan_cv_message,
)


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
    assert len(package.code_sets) == 3
    submission = next(item for item in package.code_sets if item.name == "JP Submission Unit")
    assert submission.vocabulary.codes == frozenset({"jp_ctd", "jp_other"})
    assert submission.oid == "2.16.840.1.113883.3.989.5.1.3.3.1.1.3"
    charset = next(item for item in package.code_sets if item.name == "JP Japanese Character Code")
    assert charset.oid is None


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
