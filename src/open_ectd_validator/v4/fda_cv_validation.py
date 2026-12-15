"""FDA US-eCTD4-502 Submission Unit Type applicability validation."""
from __future__ import annotations

import io
import zipfile
from dataclasses import dataclass
from pathlib import Path

from lxml import etree
from openpyxl import load_workbook

FDA_SUBMISSION_UNIT_TYPE_OID = "2.16.840.1.113883.3.989.5.1.2.2.1.13.2"
FDA_SUBMISSION_TYPE_OID = "2.16.840.1.113883.3.989.5.1.2.2.1.12.5"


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
    unit_type_labels: dict[str, str]
    submission_type_labels: dict[str, str]
    allowed_units_by_submission_type: dict[str, frozenset[str]]


def _local(node: etree._Element) -> str:
    return etree.QName(node).localname if isinstance(node.tag, str) else ""


def _first(node: etree._Element | None, name: str) -> etree._Element | None:
    return next((child for child in node if _local(child) == name), None) if node is not None else None


def _load_workbook_from_zip(path: Path):
    with zipfile.ZipFile(path) as archive:
        workbook_name = next(
            (name for name in archive.namelist() if name.endswith("USFDA_Regional_CV_eCTD_4_v1_7_202608.xlsx")),
            None,
        )
        unit_name = next(
            (name for name in archive.namelist() if name.endswith("USFDA CL13-submission-unit-type.gc2.xml")),
            None,
        )
        if workbook_name is None or unit_name is None:
            raise ValueError("FDA CV package v1.2 is missing the v1.7 workbook or CL13 Genericode.")
        workbook_bytes = archive.read(workbook_name)
        unit_root = etree.fromstring(archive.read(unit_name))
    return workbook_bytes, unit_root


def load_fda_cv_applicability(package_path: str | Path) -> FDACVApplicability:
    """Read FDA CV v1.2 CL13 codes and the Submission Type compatibility table."""
    path = Path(package_path)
    if not path.is_file():
        raise ValueError(f"FDA Regional CV package was not found: {path}")
    try:
        workbook_bytes, unit_root = _load_workbook_from_zip(path)
    except (OSError, zipfile.BadZipFile, etree.XMLSyntaxError, StopIteration) as exc:
        raise ValueError(f"Could not read FDA Regional CV package: {exc}") from exc

    version = next((n for n in unit_root.iter() if _local(n) == "Version"), None)
    oid = next((n for n in unit_root.iter() if _local(n) == "CanonicalVersionUri"), None)
    if version is None or (version.text or "").strip() != "2":
        raise ValueError("FDA CL13 Genericode must be version 2.")
    if oid is None or (oid.text or "").strip() != FDA_SUBMISSION_UNIT_TYPE_OID:
        raise ValueError("FDA CL13 Genericode has an unexpected code-system OID.")

    unit_labels: dict[str, str] = {}
    for row in unit_root.iter():
        if _local(row) != "Row":
            continue
        values = {
            value.get("ColumnRef"): next((v.text or "").strip() for v in value if _local(v) == "SimpleValue")
            for value in row if _local(value) == "Value"
        }
        if values.get("code") and values.get("status", "").lower() == "active":
            unit_labels[values["code"]] = values.get("description", "")

    try:
        workbook = load_workbook(io.BytesIO(workbook_bytes), read_only=True, data_only=True)
    except Exception as exc:
        raise ValueError(f"Could not open FDA CV workbook: {exc}") from exc
    try:
        if "US Submission Type" not in workbook.sheetnames:
            raise ValueError("FDA CV workbook is missing the US Submission Type sheet.")
        submission_labels: dict[str, str] = {}
        allowed_by_submission: dict[str, frozenset[str]] = {}
        sheet = workbook["US Submission Type"]
        rows = sheet.iter_rows(values_only=True)
        header_found = False
        for row in rows:
            cells = [str(value or "").strip() for value in row]
            if cells and cells[0].casefold() == "code" and len(cells) >= 5:
                header_found = True
                continue
            if not header_found or len(cells) < 5:
                continue
            code, label, allowed, _remarks, status = cells[:5]
            if code and label and status.casefold() == "active" and allowed:
                submission_labels[code] = label
                allowed_by_submission[code] = frozenset(
                    part.strip() for part in allowed.split(",") if part.strip()
                )
        if not header_found:
            raise ValueError("FDA CV workbook US Submission Type table header was not found.")
    finally:
        workbook.close()

    if len(unit_labels) != 7 or len(allowed_by_submission) != 11:
        raise ValueError("FDA CV v1.2 applicability tables are incomplete; US-eCTD4-502 will not execute.")
    return FDACVApplicability(
        package_version="1.2",
        workbook_version="1.7",
        unit_types=frozenset(unit_labels),
        unit_type_labels=unit_labels,
        submission_type_labels=submission_labels,
        allowed_units_by_submission_type=allowed_by_submission,
    )


def validate_us_ectd4_502(
    message_file: str | Path,
    package_path: str | Path,
) -> tuple[FDASubmissionUnitTypeFinding, ...] | None:
    """Check each FDA submission's Submission Unit Type against the CV matrix.

    The FDA application-type to submission-type matrix is deliberately not
    evaluated here; that is a separate FDA criterion (US-eCTD4-508).
    """
    cv = load_fda_cv_applicability(package_path)
    parser = etree.XMLParser(resolve_entities=False, no_network=True, load_dtd=False, recover=False)
    try:
        root = etree.parse(str(message_file), parser).getroot()
    except (OSError, etree.XMLSyntaxError) as exc:
        # Let the profile engine record a failed execution. Returning an empty
        # result here would incorrectly turn malformed input into a zero-finding pass.
        raise ValueError(f"Could not parse FDA submissionunit.xml: {exc}") from exc

    units = [node for node in root.iter() if _local(node) == "submissionUnit"]
    if len(units) != 1:
        raise ValueError(
            "Expected exactly one submissionUnit element in FDA submissionunit.xml; "
            f"found {len(units)}."
        )
    unit = units[0]
    unit_code_node = _first(unit, "code")
    if unit_code_node is None:
        raise ValueError("FDA submissionUnit is missing its Submission Unit Type code element.")
    if (unit_code_node.get("codeSystem") or "").strip() != FDA_SUBMISSION_UNIT_TYPE_OID:
        return None
    unit_code = (unit_code_node.get("code") or "").strip()
    if unit_code not in cv.unit_types:
        return (FDASubmissionUnitTypeFinding(
            "US-eCTD4-502", "High Error",
            f"Submission Unit Type code {unit_code!r} is not an active FDA CL13 code in CV package v1.2.",
            "/submissionUnit/code",
        ),)

    findings: list[FDASubmissionUnitTypeFinding] = []
    submission_codes = []
    for component in (node for node in unit if _local(node) == "componentOf1"):
        submission = _first(component, "submission")
        submission_code_node = _first(submission, "code")
        if submission_code_node is not None and (submission_code_node.get("codeSystem") or "").strip() == FDA_SUBMISSION_TYPE_OID:
            submission_codes.append(submission_code_node)
    if len(submission_codes) != 1:
        return (FDASubmissionUnitTypeFinding(
            "US-eCTD4-502", "High Error",
            "Exactly one FDA Submission Type code is required to establish Submission Unit Type compatibility; "
            f"found {len(submission_codes)}.",
            "/submissionUnit/componentOf1/submission/code",
        ),)
    for submission_code_node in submission_codes:
        submission_code = (submission_code_node.get("code") or "").strip()
        allowed = cv.allowed_units_by_submission_type.get(submission_code)
        if allowed is None:
            findings.append(FDASubmissionUnitTypeFinding(
                "US-eCTD4-502", "High Error",
                f"FDA Submission Type code {submission_code!r} is not present in the active CV v1.2 applicability table; compatibility cannot be established.",
                "/submissionUnit/componentOf1/submission/code",
            ))
            continue
        unit_label = cv.unit_type_labels[unit_code]
        if unit_label not in allowed:
            submission_label = cv.submission_type_labels[submission_code]
            findings.append(FDASubmissionUnitTypeFinding(
                "US-eCTD4-502", "High Error",
                f"Submission Unit Type '{unit_label}' is not allowed for Submission Type '{submission_label}'. Allowed Submission Unit Types: {', '.join(sorted(allowed))}.",
                "/submissionUnit/code",
            ))
    return tuple(findings)
