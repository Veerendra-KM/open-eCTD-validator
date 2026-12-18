"""FDA US-eCTD4-502 Submission Unit Type applicability validation."""
from __future__ import annotations

import io
import zipfile
from dataclasses import dataclass
from pathlib import Path

from lxml import etree

from ..rule_engine import RuleHandlerOutcome
from openpyxl import load_workbook

FDA_SUBMISSION_UNIT_TYPE_OID = "2.16.840.1.113883.3.989.5.1.2.2.1.13.2"
FDA_SUBMISSION_TYPE_OID = "2.16.840.1.113883.3.989.5.1.2.2.1.12.5"
FDA_APPLICATION_TYPE_OID = "2.16.840.1.113883.3.989.5.1.2.2.1.1.2"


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
    application_type_oid: str | None
    application_type_labels: dict[str, str]
    allowed_applications_by_submission_type: dict[str, frozenset[str]]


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



def _application_type_code_list(path: Path) -> tuple[str | None, dict[str, str]]:
    """Find the FDA Application Type Genericode list by its code values."""
    with zipfile.ZipFile(path) as archive:
        for name in archive.namelist():
            if not name.lower().endswith(".xml"):
                continue
            try:
                root = etree.fromstring(archive.read(name))
            except (etree.XMLSyntaxError, KeyError):
                continue
            labels: dict[str, str] = {}
            for row in root.iter():
                if _local(row) != "Row":
                    continue
                values = {
                    value.get("ColumnRef"): next(
                        (child.text or "").strip() for child in value if _local(child) == "SimpleValue"
                    )
                    for value in row if _local(value) == "Value"
                }
                code = values.get("code", "")
                label = values.get("description") or values.get("label") or values.get("name") or ""
                status = values.get("status", "active").casefold()
                if code.startswith("us_application_type_") and label and status == "active":
                    labels[code] = label
            if labels:
                uri = next((n.text or "" for n in root.iter() if _local(n) == "CanonicalVersionUri"), "").strip()
                if uri.startswith("urn:oid:"):
                    uri = uri.removeprefix("urn:oid:")
                return uri or None, labels
    return None, {}


def _canonical_application_type(label: str) -> str | None:
    normalized = label.strip().upper()
    for code in ("ANDA", "NDA", "BLA", "IND", "MF", "EUA"):
        if normalized == code or f"({code})" in normalized or normalized.endswith(f" {code}"):
            return code
    aliases = {
        "NEW DRUG APPLICATION": "NDA",
        "ABBREVIATED NEW DRUG APPLICATION": "ANDA",
        "BIOLOGICS LICENSE APPLICATION": "BLA",
        "INVESTIGATIONAL NEW DRUG": "IND",
        "MASTER FILE": "MF",
        "EMERGENCY USE AUTHORIZATION": "EUA",
    }
    return aliases.get(normalized)


def _canonical_submission_type(label: str) -> str | None:
    normalized = " ".join(label.strip().casefold().split())
    for canonical in FDA_ALLOWED_APPLICATIONS_BY_SUBMISSION_TYPE:
        if canonical.casefold() in normalized:
            return canonical
    if "periodic safety report" in normalized:
        return "Periodic Safety Reports"
    if "promotional" in normalized and "advertising" in normalized:
        return "Promotional Labeling Advertising"
    if "postmarketing" in normalized and ("requirement" in normalized or "commitment" in normalized):
        return "Postmarketing Requirements or Postmarketing Commitments"
    if "chemistry manufacturing controls" in normalized:
        return "Chemistry Manufacturing Controls Supplement"
    return None


FDA_ALLOWED_APPLICATIONS_BY_SUBMISSION_TYPE = {
    "Original Application": frozenset({"IND", "NDA", "ANDA", "BLA", "MF", "EUA"}),
    "Efficacy Supplement": frozenset({"NDA", "BLA"}),
    "Chemistry Manufacturing Controls Supplement": frozenset({"NDA", "ANDA", "BLA"}),
    "Labeling Supplement": frozenset({"NDA", "ANDA", "BLA"}),
    "Annual Report": frozenset({"IND", "NDA", "ANDA", "BLA", "MF"}),
    "Product Correspondence": frozenset({"IND", "NDA", "ANDA", "BLA", "MF"}),
    "Postmarketing Requirements or Postmarketing Commitments": frozenset({"NDA", "BLA"}),
    "Promotional Labeling Advertising": frozenset({"NDA", "ANDA", "BLA", "EUA"}),
    "IND Safety Reports": frozenset({"IND"}),
    "Periodic Safety Reports": frozenset({"NDA", "ANDA", "BLA"}),
    "REMS Supplement": frozenset({"NDA", "ANDA", "BLA"}),
}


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
    app_oid, raw_application_labels = _application_type_code_list(path)
    application_labels = {
        code: canonical
        for code, label in raw_application_labels.items()
        if (canonical := _canonical_application_type(label)) is not None
    }
    allowed_applications = {
        code: FDA_ALLOWED_APPLICATIONS_BY_SUBMISSION_TYPE[canonical]
        for code, label in submission_labels.items()
        if (canonical := _canonical_submission_type(label)) is not None
    }
    return FDACVApplicability(
        package_version="1.2",
        workbook_version="1.7",
        unit_types=frozenset(unit_labels),
        unit_type_labels=unit_labels,
        submission_type_labels=submission_labels,
        allowed_units_by_submission_type=allowed_by_submission,
        application_type_oid=app_oid,
        application_type_labels=application_labels,
        allowed_applications_by_submission_type=allowed_applications,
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

def validate_us_ectd4_508(
    message_file: str | Path,
    package_path: str | Path,
) -> tuple[FDASubmissionUnitTypeFinding, ...] | None | RuleHandlerOutcome:
    """Check FDA Submission Type against the linked Application Type (US-eCTD4-508)."""
    cv = load_fda_cv_applicability(package_path)
    if not cv.application_type_oid or not cv.application_type_labels or len(cv.allowed_applications_by_submission_type) != 11:
        return RuleHandlerOutcome(
            "not_evaluable",
            detail="The FDA CV package does not expose the complete Application Type code list and 11-row compatibility matrix.",
        )
    parser = etree.XMLParser(resolve_entities=False, no_network=True, load_dtd=False, recover=False)
    try:
        root = etree.parse(str(message_file), parser).getroot()
    except (OSError, etree.XMLSyntaxError) as exc:
        raise ValueError(f"Could not parse FDA submissionunit.xml for US-eCTD4-508: {exc}") from exc
    units = [node for node in root.iter() if _local(node) == "submissionUnit"]
    if len(units) != 1:
        return RuleHandlerOutcome("not_evaluable", detail=f"Expected one submissionUnit; found {len(units)}.")
    findings: list[FDASubmissionUnitTypeFinding] = []
    applicable = False
    for component in (node for node in units[0] if _local(node) == "componentOf1"):
        submissions = [node for node in component if _local(node) == "submission"]
        if len(submissions) != 1:
            return RuleHandlerOutcome("not_evaluable", findings=tuple(findings), detail="Each componentOf1 must contain exactly one Submission.")
        submission = submissions[0]
        submission_codes = [node for node in submission if _local(node) == "code"]
        if len(submission_codes) != 1:
            return RuleHandlerOutcome("not_evaluable", findings=tuple(findings), detail="Each FDA Submission must contain exactly one code element.")
        submission_code_node = submission_codes[0]
        if (submission_code_node.get("codeSystem") or "").strip() != FDA_SUBMISSION_TYPE_OID:
            continue
        applicable = True
        submission_code = (submission_code_node.get("code") or "").strip()
        submission_label = cv.submission_type_labels.get(submission_code)
        allowed = cv.allowed_applications_by_submission_type.get(submission_code)
        if submission_label is None or allowed is None:
            return RuleHandlerOutcome("not_evaluable", findings=tuple(findings), detail=f"Submission Type {submission_code!r} is not present in the active FDA CV matrix.")
        linked = [node for node in submission if _local(node) == "componentOf"]
        applications = [app for link in linked for app in link if _local(app) == "application"]
        if len(applications) != 1:
            return RuleHandlerOutcome("not_evaluable", findings=tuple(findings), detail=f"Submission {submission_code!r} must reference exactly one Application.")
        app_codes = [node for node in applications[0] if _local(node) == "code"]
        if len(app_codes) != 1:
            return RuleHandlerOutcome("not_evaluable", findings=tuple(findings), detail=f"Application for Submission {submission_code!r} must contain exactly one code element.")
        app_code_node = app_codes[0]
        if (app_code_node.get("codeSystem") or "").strip() != cv.application_type_oid:
            return RuleHandlerOutcome("not_evaluable", findings=tuple(findings), detail="Application Type codeSystem does not match the active FDA Application Type Genericode OID.")
        app_code = (app_code_node.get("code") or "").strip()
        app_label = cv.application_type_labels.get(app_code)
        if app_label is None:
            return RuleHandlerOutcome("not_evaluable", findings=tuple(findings), detail=f"Application Type {app_code!r} is not present in the active FDA vocabulary.")
        if app_label not in allowed:
            findings.append(FDASubmissionUnitTypeFinding(
                "US-eCTD4-508", "High Error",
                f"FDA Submission Type '{submission_label}' is not allowed for Application Type '{app_label}'. Allowed Application Types: {', '.join(sorted(allowed))}.",
                "/submissionUnit/componentOf1/submission/code",
            ))
    return tuple(findings) if applicable else None
