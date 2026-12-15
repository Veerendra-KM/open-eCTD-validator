"""FDA US-eCTD4-502 contextual Submission Unit Type applicability check.

The compatibility relationships are loaded from the FDA Regional CV package
workbook, not inferred from labels or hard-coded assumptions.
"""
from __future__ import annotations

import io
import zipfile
from dataclasses import dataclass
from pathlib import Path

from lxml import etree
from openpyxl import load_workbook

FDA_SUBMISSION_UNIT_TYPE_OID = "2.16.840.1.113883.3.989.5.1.2.2.1.13.2"
FDA_SUBMISSION_TYPE_OID = "2.16.840.1.113883.3.989.5.1.2.2.1.12.5"
FDA_APPLICATION_TYPE_OID = "2.16.840.1.113883.3.989.5.1.2.2.1.1.4"


@dataclass(frozen=True, slots=True)
class FDASubmissionUnitTypeFinding:
    rule_id: str
    severity: str
    message: str
    path: str


@dataclass(frozen=True, slots=True)
class FDACVApplicability:
    package_version: str
    workbook_version: str
    unit_types: frozenset[str]
    submission_types: dict[str, frozenset[str]]
    application_submission_types: dict[str, frozenset[str]]


def _local(node: etree._Element) -> str:
    return etree.QName(node).localname if isinstance(node.tag, str) else ""


def _first(node: etree._Element | None, name: str) -> etree._Element | None:
    if node is None:
        return None
    return next((child for child in node if _local(child) == name), None)


def _code(node: etree._Element | None, expected_oid: str) -> str | None:
    if node is None or (node.get("codeSystem") or "").strip() != expected_oid:
        return None
    return (node.get("code") or "").strip() or None


def _read_sheet_rows(workbook, sheet_name: str) -> list[tuple]:
    if sheet_name not in workbook.sheetnames:
        raise ValueError(f"FDA CV workbook is missing sheet {sheet_name!r}.")
    rows = list(workbook[sheet_name].iter_rows(values_only=True))
    return rows


def load_fda_cv_applicability(package_path: str | Path) -> FDACVApplicability:
    """Load the application/submission/unit compatibility matrix from FDA CV ZIP v1.2."""
    path = Path(package_path)
    if not path.is_file():
        raise ValueError(f"FDA Regional CV package was not found: {path}")
    try:
        with zipfile.ZipFile(path) as archive:
            names = archive.namelist()
            workbook_name = next(
                (name for name in names if name.endswith("USFDA_Regional_CV_eCTD_4_v1_7_202608.xlsx")),
                None,
            )
            unit_xml_name = next(
                (name for name in names if name.endswith("USFDA CL13-submission-unit-type.gc2.xml")),
                None,
            )
            if workbook_name is None or unit_xml_name is None:
                raise ValueError("FDA CV package must contain the v1.7 workbook and CL13 Submission Unit Type Genericode.")
            workbook_bytes = archive.read(workbook_name)
            unit_xml = etree.fromstring(archive.read(unit_xml_name))
    except (OSError, zipfile.BadZipFile, KeyError, etree.XMLSyntaxError) as exc:
        raise ValueError(f"Could not read FDA Regional CV package: {exc}") from exc

    version_node = next((n for n in unit_xml.iter() if _local(n) == "Version"), None)
    if version_node is None or (version_node.text or "").strip() != "2":
        raise ValueError("FDA CL13 Submission Unit Type Genericode must be version 2.")
    oid_node = next((n for n in unit_xml.iter() if _local(n) == "CanonicalVersionUri"), None)
    if oid_node is None or (oid_node.text or "").strip() != FDA_SUBMISSION_UNIT_TYPE_OID:
        raise ValueError("FDA CL13 Submission Unit Type OID does not match the expected FDA regional OID.")

    unit_types = frozenset(
        (row.findtext(".//{*}SimpleValue") or "").strip()
        for row in unit_xml.iter()
        if _local(row) == "Row"
        and any(_local(v) == "Value" and v.get("ColumnRef") == "code" for v in row)
    )
    if not unit_types:
        raise ValueError("FDA CL13 Submission Unit Type Genericode contains no codes.")

    try:
        workbook = load_workbook(io.BytesIO(workbook_bytes), read_only=True, data_only=True)
    except Exception as exc:
        raise ValueError(f"Could not open FDA CV workbook: {exc}") from exc

    try:
        submission_rows = _read_sheet_rows(workbook, "US Submission Type")
        application_rows = _read_sheet_rows(workbook, "US Application Type")
        # Workbook rows 6 onward contain the code, label, and applicability columns.
        submission_types: dict[str, frozenset[str]] = {}
        for row in submission_rows[5:]:
            code = str(row[0] or "").strip()
            allowed = str(row[2] or "").strip()
            if code and allowed:
                submission_types[code] = frozenset(x.strip() for x in allowed.split(",") if x.strip())

        application_submission_types: dict[str, frozenset[str]] = {}
        for row in application_rows[5:]:
            code = str(row[0] or "").strip()
            allowed = str(row[2] or "").strip()
            if code and allowed:
                application_submission_types[code] = frozenset(x.strip() for x in allowed.split(",") if x.strip())
    finally:
        workbook.close()

    if len(submission_types) != 11 or len(application_submission_types) < 6:
        raise ValueError("FDA CV applicability tables appear incomplete; refusing to run US-eCTD4-502.")
    return FDACVApplicability(
        package_version="1.2",
        workbook_version="1.7",
        unit_types=unit_types,
        submission_types=submission_types,
        application_submission_types=application_submission_types,
    )


def validate_us_ectd4_502(
    message_file: str | Path,
    package_path: str | Path,
) -> tuple[FDASubmissionUnitTypeFinding, ...]:
    """Check FDA application -> submission -> submission-unit compatibility.

    Missing or non-FDA message codes are left unevaluated here; the FDA profile's
    message/schema checks must report structural and OID problems separately.
    """
    cv = load_fda_cv_applicability(package_path)
    parser = etree.XMLParser(resolve_entities=False, no_network=True, load_dtd=False, recover=False)
    try:
        root = etree.parse(str(message_file), parser).getroot()
    except (OSError, etree.XMLSyntaxError):
        return ()

    findings: list[FDASubmissionUnitTypeFinding] = []
    units = [n for n in root.iter() if _local(n) == "submissionUnit"]
    if len(units) != 1:
        return ()
    unit = units[0]
    unit_code_node = _first(unit, "code")
    unit_code = _code(unit_code_node, FDA_SUBMISSION_UNIT_TYPE_OID)
    if unit_code is None:
        return ()
    if unit_code not in cv.unit_types:
        findings.append(FDASubmissionUnitTypeFinding(
            "US-eCTD4-502", "High Error",
            f"Submission Unit Type code {unit_code!r} is not an active code in FDA Regional CV package v1.2 (CL13).",
            "/submissionUnit/code",
        ))
        return tuple(findings)

    for component in (n for n in unit if _local(n) == "componentOf1"):
        submission = _first(component, "submission")
        submission_code_node = _first(submission, "code")
        submission_code = _code(submission_code_node, FDA_SUBMISSION_TYPE_OID)
        if submission_code is None:
            continue
        allowed_units = cv.submission_types.get(submission_code)
        if allowed_units is None:
            continue
        unit_label = next((label for code, label in (
            ("us_submission_unit_type_1", "Original"),
            ("us_submission_unit_type_2", "Presubmission"),
            ("us_submission_unit_type_3", "Application"),
            ("us_submission_unit_type_4", "Amendment"),
            ("us_submission_unit_type_5", "Resubmission"),
            ("us_submission_unit_type_6", "Report"),
            ("us_submission_unit_type_7", "Correspondence"),
        ) if code == unit_code), unit_code)
        if unit_label not in allowed_units:
            findings.append(FDASubmissionUnitTypeFinding(
                "US-eCTD4-502", "High Error",
                f"Submission Unit Type {unit_label!r} is not allowed for FDA Submission Type {submission_code!r}; allowed values: {', '.join(sorted(allowed_units))}.",
                "/submissionUnit/code",
            ))

        application = next((n for n in submission.iter() if _local(n) == "application"), None) if submission is not None else None
        application_code_node = _first(application, "code")
        application_code = _code(application_code_node, FDA_APPLICATION_TYPE_OID)
        if application_code is None:
            continue
        allowed_submissions = cv.application_submission_types.get(application_code)
        if allowed_submissions is not None:
            # Match the official workbook's human-readable submission type
            # description to the label column in the US Submission Type sheet.
            label_by_code = {
                str(row[0]).strip(): str(row[1]).strip()
                for row in _read_sheet_rows_from_package(package_path, "US Submission Type")
                if row and row[0] and row[1]
            }
            submission_label = label_by_code.get(submission_code)
            if submission_label and submission_label not in allowed_submissions:
                findings.append(FDASubmissionUnitTypeFinding(
                    "US-eCTD4-502", "High Error",
                    f"FDA Submission Type {submission_label!r} is not allowed for Application Type {application_code!r}; allowed values: {', '.join(sorted(allowed_submissions))}.",
                    "/submissionUnit/componentOf1/submission/code",
                ))
    return tuple(findings)


def _read_sheet_rows_from_package(package_path: str | Path, sheet_name: str) -> list[tuple]:
    with zipfile.ZipFile(package_path) as archive:
        workbook_name = next(name for name in archive.namelist() if name.endswith("USFDA_Regional_CV_eCTD_4_v1_7_202608.xlsx"))
        workbook = load_workbook(io.BytesIO(archive.read(workbook_name)), read_only=True, data_only=True)
        try:
            return list(workbook[sheet_name].iter_rows(values_only=True))
        finally:
            workbook.close()
