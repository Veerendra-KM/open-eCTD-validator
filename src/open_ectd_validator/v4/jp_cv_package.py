"""PMDA Japan eCTD v4.0 CV package loader and field-level pre-checks."""
from __future__ import annotations

import hashlib
from datetime import date
import io
import re
import zipfile
from dataclasses import dataclass
from pathlib import Path, PurePosixPath
from typing import Mapping

from lxml import etree
from openpyxl import load_workbook

from .controlled_vocabulary import Vocabulary, V4VocabularyRegistry

PACKAGE_VERSION = "1.6.0.5"
CV_VERSION = "2026-12"
OID_RELEASE = "2026-12-18"
OID_RELEASE_NOTE = (
    "The OID workbook filename/footer indicate 2026-12-18; the package-history "
    "PDF labels the OID list version 2026-11-05. Preserve this source discrepancy."
)
PMDA_CV_CRITERIA = {
    "JP Submission Unit": ("JP-eCTD4-075",),
    "JP Context of Use": ("JP-eCTD4-097",),
    "JP Study Data Category": ("JP-eCTD4-135",),
    "JP Terminology(Tabulation)": ("JP-eCTD4-135",),
    "JP Terminology(Analysis)": ("JP-eCTD4-135",),
    "JP Analysis Type": ("JP-eCTD4-135",),
    "JP Submission": ("JP-eCTD4-178",),
    "JP Substance Name Type": ("JP-eCTD4-221",),
    "JP Product Category": ("JP-eCTD4-239",),
    "JP Application": ("JP-eCTD4-255",),
    "JP Application Reference Reason": ("JP-eCTD4-272",),
    "JP Japanese Character Code": ("JP-eCTD4-295",),
    "JP Category Event": ("JP-eCTD4-345",),
    "JP Initial Submission Type": ("JP-eCTD4-356",),
}


@dataclass(frozen=True, slots=True)
class JapanCodeSet:
    name: str
    vocabulary_id: str
    version: str
    oid: str | None
    xpath: str
    genericode_file: str
    vocabulary: Vocabulary
    keyword_types: tuple[str, ...] = ()
    criterion_ids: tuple[str, ...] = ()


@dataclass(frozen=True, slots=True)
class JapanOIDRegistration:
    """One OID/version row from the PMDA workbook, including application-date scope."""

    code_set_name: str
    version: str
    oid: str
    availability_text: str
    availability_kind: str
    available_from: date | None = None
    available_until: date | None = None


@dataclass(frozen=True, slots=True)
class JapanOIDSelection:
    """Conservative OID selection result for a PMDA application date."""

    code_set_name: str
    application_date: date
    status: str
    registration: JapanOIDRegistration | None = None
    candidates: tuple[JapanOIDRegistration, ...] = ()

    @property
    def oid(self) -> str | None:
        return self.registration.oid if self.registration else None


@dataclass(frozen=True, slots=True)
class JapanCVPackage:
    package_version: str
    cv_version: str
    oid_release: str
    package_sha256: str
    cv_workbook_sha256: str
    oid_workbook_sha256: str
    code_sets: tuple[JapanCodeSet, ...]
    registry: V4VocabularyRegistry
    oid_crosswalk_verified: bool
    context_keyword_matrix: Mapping[str, Mapping[str, bool]]
    oid_registrations: tuple[JapanOIDRegistration, ...] = ()
    label_differences: tuple[tuple[str, str, str, str], ...] = ()

    def by_oid(self) -> Mapping[str, JapanCodeSet]:
        return {item.oid: item for item in self.code_sets if item.oid}

    def manifest(self) -> dict[str, object]:
        return {
            "authority": "PMDA",
            "region": "JP",
            "package_version": self.package_version,
            "cv_version": self.cv_version,
            "oid_release": self.oid_release,
            "oid_release_note": OID_RELEASE_NOTE,
            "package_sha256": self.package_sha256,
            "cv_workbook_sha256": self.cv_workbook_sha256,
            "oid_workbook_sha256": self.oid_workbook_sha256,
            "oid_crosswalk_verified": self.oid_crosswalk_verified,
            "oid_registration_count": len(self.oid_registrations),
            "oid_registrations": [
                {
                    "code_set_name": item.code_set_name,
                    "version": item.version,
                    "oid": item.oid,
                    "availability_text": item.availability_text,
                    "availability_kind": item.availability_kind,
                    "available_from": item.available_from.isoformat() if item.available_from else None,
                    "available_until": item.available_until.isoformat() if item.available_until else None,
                }
                for item in self.oid_registrations
            ],
            "context_keyword_matrix_count": len(self.context_keyword_matrix),
            "label_differences": [
                {"code_set": name, "code": code, "workbook_english": workbook,
                 "genericode_english": genericode}
                for name, code, workbook, genericode in self.label_differences
            ],
            "code_sets": [
                {
                    "name": item.name,
                    "vocabulary_id": item.vocabulary_id,
                    "version": item.version,
                    "oid": item.oid,
                    "xpath": item.xpath,
                    "genericode_file": item.genericode_file,
                    "code_count": len(item.vocabulary.codes),
                    "active_count": sum(
                        1 for code in item.vocabulary.codes
                        if item.vocabulary.statuses.get(code, "Active").casefold() == "active"
                    ),
                    "source_sha256": item.vocabulary.source_sha256,
                    "criterion_ids": list(item.criterion_ids),
                }
                for item in self.code_sets
            ],
        }


@dataclass(frozen=True, slots=True)
class JapanCVFinding:
    rule_id: str
    message: str
    path: str
    severity: str = "error"
    code: str | None = None
    code_system_oid: str | None = None
    vocabulary_id: str | None = None
    vocabulary_version: str | None = None


def _sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _cell(value: object) -> str:
    if value is None:
        return ""
    if isinstance(value, float) and value.is_integer():
        return str(int(value))
    return str(value).strip()


def _safe_archive(archive: zipfile.ZipFile) -> None:
    for item in archive.infolist():
        path = PurePosixPath(item.filename)
        if path.is_absolute() or ".." in path.parts or "\\" in item.filename:
            raise ValueError(f"Unsafe path in PMDA package: {item.filename}")
        if item.flag_bits & 0x1:
            raise ValueError(f"Encrypted PMDA package member is unsupported: {item.filename}")


def _parse_genericode(payload: bytes, source: str):
    parser = etree.XMLParser(resolve_entities=False, no_network=True, load_dtd=False,
                             recover=False, huge_tree=False)
    try:
        root = etree.fromstring(payload, parser)
    except etree.XMLSyntaxError as exc:
        raise ValueError(f"Invalid PMDA Genericode XML {source}: {exc}") from exc
    if etree.QName(root).localname != "CodeList":
        raise ValueError(f"PMDA Genericode source is not a CodeList: {source}")

    def value(expression: str) -> str:
        found = root.xpath(expression)
        return found.strip() if isinstance(found, str) else (_cell(found[0]) if found else "")

    short_name = value("string(.//*[local-name()='Identification']/*[local-name()='ShortName'])")
    version = value("string(.//*[local-name()='Identification']/*[local-name()='Version'])")
    oid = value("string(.//*[local-name()='Identification']/*[local-name()='CanonicalVersionUri'])")
    if not short_name or not version:
        raise ValueError(f"Genericode identity is incomplete: {source}")

    codes: set[str] = set()
    labels: dict[str, str] = {}
    statuses: dict[str, str] = {}
    for row in root.xpath(".//*[local-name()='SimpleCodeList']/*[local-name()='Row']"):
        values: dict[str, str] = {}
        for item in row.xpath("./*[local-name()='Value']"):
            column = item.get("ColumnRef")
            if not column:
                refs = item.xpath("./*[local-name()='ColumnRef']/@Ref")
                column = refs[0] if refs else None
            if column:
                values[str(column)] = str(item.xpath("string(./*[local-name()='SimpleValue'])")).strip()
        code = values.get("code", "")
        if not code:
            continue
        if code in codes:
            raise ValueError(f"Duplicate code {code!r} in {source}")
        codes.add(code)
        label = values.get("description-eng") or values.get("description")
        if label:
            labels[code] = label
        if values.get("status"):
            statuses[code] = values["status"]
    if not codes:
        raise ValueError(f"No code rows found in {source}")
    return short_name, version, oid if oid.casefold() not in {"", "na", "n/a"} else None, codes, labels, statuses


def _latest_oid_rows(workbook) -> dict[str, tuple[str, str, str]]:
    if "JP OID Listing" not in workbook.sheetnames:
        raise ValueError("PMDA OID workbook is missing 'JP OID Listing'.")
    grouped: dict[str, list[tuple[str, str, str]]] = {}
    current_name = ""
    for row in workbook["JP OID Listing"].iter_rows(min_row=4, values_only=True):
        name = _cell(row[0]) if len(row) > 0 else ""
        version = _cell(row[1]) if len(row) > 1 else ""
        oid = _cell(row[2]) if len(row) > 2 else ""
        note = _cell(row[5]) if len(row) > 5 else ""
        availability = _cell(row[3]) if len(row) > 3 else ""
        if name:
            current_name = name
        if current_name and version and oid and re.fullmatch(r"\d+(?:\.\d+)*", version):
            grouped.setdefault(current_name, []).append((version, oid, note or availability))

    def version_key(item: tuple[str, str, str]) -> tuple[int, ...]:
        return tuple(int(part) for part in item[0].split("."))

    return {name: max(items, key=version_key) for name, items in grouped.items()}


def _parse_oid_availability(value: str) -> tuple[str, date | None, date | None]:
    """Parse PMDA's Japanese application-date wording without guessing unknown rows."""
    text = value.strip()
    if text == "-":
        return "unrestricted", None, None
    if not text:
        return "unknown", None, None
    bounded = re.fullmatch(
        r"申請日が(\d{4})年(\d{1,2})月(\d{1,2})日～(\d{4})年(\d{1,2})月(\d{1,2})日(?:の間)?",
        text,
    )
    if bounded:
        start = date(int(bounded.group(1)), int(bounded.group(2)), int(bounded.group(3)))
        end = date(int(bounded.group(4)), int(bounded.group(5)), int(bounded.group(6)))
        if end < start:
            raise ValueError(f"PMDA OID availability range ends before it starts: {text}")
        return "bounded", start, end
    from_date = re.fullmatch(
        r"申請日が(\d{4})年(\d{1,2})月(\d{1,2})日以降",
        text,
    )
    if from_date:
        start = date(int(from_date.group(1)), int(from_date.group(2)), int(from_date.group(3)))
        return "from", start, None
    return "unknown", None, None


def _oid_registrations(workbook) -> tuple[JapanOIDRegistration, ...]:
    if "JP OID Listing" not in workbook.sheetnames:
        raise ValueError("PMDA OID workbook is missing 'JP OID Listing'.")
    rows: list[JapanOIDRegistration] = []
    current_name = ""
    for row in workbook["JP OID Listing"].iter_rows(min_row=4, values_only=True):
        name = _cell(row[0]) if len(row) > 0 else ""
        version = _cell(row[1]) if len(row) > 1 else ""
        oid = _cell(row[2]) if len(row) > 2 else ""
        availability = _cell(row[3]) if len(row) > 3 else ""
        if name:
            current_name = name
        if not current_name or not version or not oid:
            continue
        if not re.fullmatch(r"\d+(?:\.\d+)*", version):
            continue
        if not re.fullmatch(r"\d+(?:\.\d+)*", oid):
            continue
        kind, available_from, available_until = _parse_oid_availability(availability)
        rows.append(JapanOIDRegistration(
            code_set_name=current_name,
            version=version,
            oid=oid,
            availability_text=availability,
            availability_kind=kind,
            available_from=available_from,
            available_until=available_until,
        ))
    return tuple(rows)


def select_pmda_oid_for_application(
    package: JapanCVPackage,
    code_set_name: str,
    application_date: date | str,
) -> JapanOIDSelection:
    """Select the highest-version OID whose published date scope includes the application date.

    Rows with blank or unrecognized availability wording are deliberately not
    treated as unrestricted. A missing or ambiguous match remains unresolved.
    """
    if isinstance(application_date, str):
        try:
            selected_date = date.fromisoformat(application_date)
        except ValueError as exc:
            raise ValueError("application_date must be an ISO date (YYYY-MM-DD).") from exc
    elif isinstance(application_date, date):
        selected_date = application_date
    else:
        raise TypeError("application_date must be a datetime.date or ISO date string.")

    registrations = tuple(
        item for item in package.oid_registrations
        if item.code_set_name == code_set_name
    )
    eligible = tuple(
        item for item in registrations
        if item.availability_kind == "unrestricted"
        or (
            item.availability_kind == "bounded"
            and item.available_from is not None
            and item.available_until is not None
            and item.available_from <= selected_date <= item.available_until
        )
        or (
            item.availability_kind == "from"
            and item.available_from is not None
            and selected_date >= item.available_from
        )
    )
    if not eligible:
        status = "undetermined" if registrations else "not_found"
        return JapanOIDSelection(code_set_name, selected_date, status, candidates=registrations)

    def version_key(item: JapanOIDRegistration) -> tuple[int, ...]:
        return tuple(int(part) for part in item.version.split("."))

    highest = max(version_key(item) for item in eligible)
    winners = tuple(item for item in eligible if version_key(item) == highest)
    if len({item.oid for item in winners}) != 1:
        return JapanOIDSelection(code_set_name, selected_date, "ambiguous", candidates=winners)
    return JapanOIDSelection(code_set_name, selected_date, "selected", winners[0], winners)


def load_pmda_japan_cv_package(package_file: str | Path) -> JapanCVPackage:
    """Load and cross-check PMDA package v1.6.0.5 workbook, OIDs and Genericode."""
    path = Path(package_file).resolve()
    if not path.is_file() or path.suffix.casefold() != ".zip":
        raise ValueError("Select the local PMDA Japan eCTD v4.0 implementation package ZIP.")
    package_bytes = path.read_bytes()
    try:
        archive = zipfile.ZipFile(io.BytesIO(package_bytes))
    except zipfile.BadZipFile as exc:
        raise ValueError("The selected PMDA implementation package is not a valid ZIP.") from exc

    with archive:
        _safe_archive(archive)
        files = {PurePosixPath(name).name: name for name in archive.namelist() if not name.endswith("/")}
        cv_name, oid_name = "JP_eCTDv4_0_CV_2026_12.xlsx", "JP_OID_Listing_261218.xlsx"
        missing = [name for name in (cv_name, oid_name) if name not in files]
        if missing:
            raise ValueError("PMDA package is missing: " + ", ".join(missing))
        cv_bytes, oid_bytes = archive.read(files[cv_name]), archive.read(files[oid_name])
        genericode = {
            PurePosixPath(name).name: archive.read(name)
            for name in archive.namelist()
            if not name.endswith("/") and name.casefold().endswith(".xml")
            and "genericode" in name.casefold()
        }

    try:
        cv_book = load_workbook(io.BytesIO(cv_bytes), read_only=True, data_only=True)
        oid_book = load_workbook(io.BytesIO(oid_bytes), read_only=True, data_only=True)
    except Exception as exc:
        raise ValueError(f"Could not read PMDA CV/OID workbooks: {exc}") from exc

    try:
        if "INDEX" not in cv_book.sheetnames:
            raise ValueError("PMDA CV workbook is missing INDEX worksheet.")
        oid_latest = _latest_oid_rows(oid_book)
        oid_registrations = _oid_registrations(oid_book)
        code_sets: list[JapanCodeSet] = []
        label_differences: list[tuple[str, str, str, str]] = []
        context_keyword_matrix: dict[str, dict[str, bool]] = {}
        seen_ids: set[str] = set()

        for row in cv_book["INDEX"].iter_rows(min_row=2, values_only=True):
            name = _cell(row[1] if len(row) > 1 else None)
            index_oid = _cell(row[2] if len(row) > 2 else None)
            filename = _cell(row[3] if len(row) > 3 else None)
            if not name:
                continue
            if name not in cv_book.sheetnames:
                raise ValueError(f"PMDA CV Index references missing worksheet {name!r}.")
            if filename not in genericode:
                raise ValueError(f"PMDA CV Index references missing Genericode file {filename!r}.")
            sheet = cv_book[name]
            xpath, sheet_oid = _cell(sheet.cell(3, 2).value), _cell(sheet.cell(4, 2).value)
            if not xpath or sheet_oid != index_oid:
                raise ValueError(f"PMDA CV Index and worksheet metadata disagree for {name}.")
            if index_oid.casefold() in {"", "na", "n/a"}:
                index_oid = ""

            gc_id, gc_version, gc_oid, gc_codes, gc_labels, gc_statuses = _parse_genericode(genericode[filename], filename)
            if gc_id in seen_ids:
                raise ValueError(f"Duplicate PMDA Genericode ShortName {gc_id!r}.")
            seen_ids.add(gc_id)
            if gc_oid != (index_oid or None):
                raise ValueError(f"PMDA OID mismatch for {name}: workbook={index_oid or 'n/a'}, Genericode={gc_oid or 'n/a'}.")

            headers = [_cell(value).casefold() for value in next(
                sheet.iter_rows(min_row=6, max_row=6, values_only=True)
            )]
            status_index = headers.index("status") if "status" in headers else None
            codes: set[str] = set()
            labels: dict[str, str] = {}
            statuses: dict[str, str] = {}
            keyword_types: list[str] = []
            for values in sheet.iter_rows(min_row=7, values_only=True):
                code = _cell(values[0] if values else None)
                if not code:
                    continue
                if code in codes:
                    raise ValueError(f"Duplicate code {code!r} in PMDA worksheet {name}.")
                codes.add(code)
                english = _cell(values[1] if len(values) > 1 else None)
                if english:
                    labels[code] = english
                status = _cell(values[status_index]) if status_index is not None and status_index < len(values) else ""
                if status:
                    statuses[code] = status
                if name == "JP Context of Use":
                    matrix_cell = _cell(values[3] if len(values) > 3 else None)
                    keyword_types.append(matrix_cell)
                    context_keyword_matrix[code] = _parse_pmda_keyword_matrix_cell(matrix_cell)

            if codes != gc_codes:
                raise ValueError(f"PMDA workbook and Genericode code inventories differ for {name}.")
            for code, gc_label in gc_labels.items():
                if labels.get(code) and labels[code] != gc_label:
                    label_differences.append((name, code, labels[code], gc_label))
            for code, gc_status in gc_statuses.items():
                if statuses.get(code, "").casefold() != gc_status.casefold():
                    raise ValueError(f"PMDA workbook and Genericode status values differ for {name}/{code}.")

            if index_oid:
                if name not in oid_latest:
                    raise ValueError(f"PMDA OID workbook has no registration for {name}.")
                oid_version, oid_value, oid_note = oid_latest[name]
                if oid_value != index_oid or oid_version != gc_version:
                    raise ValueError(f"PMDA OID workbook and CV release disagree for {name}.")
                if oid_note == "廃止":
                    raise ValueError(f"PMDA current OID entry is marked discontinued for {name}.")

            vocab = Vocabulary(
                vocabulary_id=gc_id, version=gc_version, codes=frozenset(codes),
                labels=labels, source_file=filename,
                source_sha256=_sha256(genericode[filename]),
                code_system_oid=index_oid or None, statuses=statuses,
            )
            code_sets.append(JapanCodeSet(
                name=name, vocabulary_id=gc_id, version=gc_version,
                oid=index_oid or None, xpath=xpath, genericode_file=filename,
                vocabulary=vocab, keyword_types=tuple(keyword_types),
                criterion_ids=PMDA_CV_CRITERIA.get(name, ()),
            ))

        if not code_sets:
            raise ValueError("No PMDA Japan vocabularies were loaded.")
        registry = V4VocabularyRegistry(item.vocabulary for item in code_sets)
        return JapanCVPackage(
            package_version=PACKAGE_VERSION, cv_version=CV_VERSION,
            oid_release=OID_RELEASE, package_sha256=_sha256(package_bytes),
            cv_workbook_sha256=_sha256(cv_bytes), oid_workbook_sha256=_sha256(oid_bytes),
            code_sets=tuple(code_sets), registry=registry,
            oid_crosswalk_verified=True, context_keyword_matrix=context_keyword_matrix,
            oid_registrations=oid_registrations,
            label_differences=tuple(label_differences),
        )
    finally:
        cv_book.close()
        oid_book.close()


def _xpath_for_attribute(source_xpath: str) -> str:
    parts = [part for part in source_xpath.strip().split("/") if part]
    if not parts:
        raise ValueError("PMDA CV mapping XPath is empty.")
    result = []
    for part in parts:
        if "@" in part:
            element, attribute = part.split("@", 1)
            if element:
                result.append(f"*[local-name()='{element}']")
            result.append(f"@{attribute}")
        else:
            result.append(f"*[local-name()='{part}']")
    return "/" + "/".join(result)


def validate_pmda_japan_cv_message(
    xml_file: str | Path,
    package: JapanCVPackage,
    application_date: date | str | None = None,
) -> tuple[JapanCVFinding, ...]:
    """Run the PMDA workbook-declared code/OID and Japanese-charset pre-checks.

    This does not implement the full domestic checklist or PMDA's submission
    system validation manual. Unrecognized non-PMDA OIDs are left to their
    corresponding authority/profile validator.
    """
    parser = etree.XMLParser(resolve_entities=False, no_network=True, load_dtd=False,
                             recover=False, huge_tree=False)
    try:
        root = etree.parse(str(Path(xml_file).resolve()), parser).getroot()
    except (OSError, etree.XMLSyntaxError) as exc:
        raise ValueError(f"Could not parse PMDA eCTD v4.0 message: {exc}") from exc

    findings: list[JapanCVFinding] = []
    latest_by_oid = package.by_oid()
    selected_by_name: dict[str, JapanOIDSelection] = {}
    if application_date is not None:
        for item in package.code_sets:
            if item.oid:
                expression = _xpath_for_attribute(item.xpath)
                present_values = root.xpath(expression)
                if not present_values:
                    continue
                selected_by_name[item.name] = select_pmda_oid_for_application(
                    package, item.name, application_date
                )

    expected_by_name: dict[str, str] = {}
    for item in package.code_sets:
        if not item.oid:
            continue
        selection = selected_by_name.get(item.name)
        if selection is None:
            expected_by_name[item.name] = item.oid
        elif selection.status == "selected" and selection.oid:
            expected_by_name[item.name] = selection.oid
        else:
            findings.append(JapanCVFinding(
                "JP-ECTD4-OID-DATE-001",
                f"PMDA OID for {item.name} could not be selected for application date "
                f"{selection.application_date.isoformat()} (selection status: {selection.status}). "
                "The date-effective OID check is not evaluable for this code set.",
                item.xpath, severity="warning", vocabulary_id=item.vocabulary_id,
                vocabulary_version=item.version,
            ))

    path_oids: dict[str, set[str]] = {}
    registrations_by_name: dict[str, set[str]] = {}
    for item in package.code_sets:
        expected_oid = expected_by_name.get(item.name)
        if expected_oid:
            path_oids.setdefault(item.xpath, set()).add(expected_oid)
        registrations_by_name[item.name] = {
            registration.oid for registration in package.oid_registrations
            if registration.code_set_name == item.name
        } | ({item.oid} if item.oid else set())

    for item in package.code_sets:
        expression = _xpath_for_attribute(item.xpath)
        parents, attributes = root.xpath(expression.rsplit("/@", 1)[0]), root.xpath(expression)
        if len(parents) != len(attributes):
            raise ValueError(f"PMDA XPath parent/attribute cardinality mismatch for {item.xpath}.")
        expected_oid = expected_by_name.get(item.name)
        known_for_field = registrations_by_name.get(item.name, set())
        for attribute, parent in zip(attributes, parents):
            actual_oid = (parent.get("codeSystem") or "").strip()
            if expected_oid is not None and actual_oid and known_for_field and actual_oid in known_for_field and actual_oid != expected_oid:
                findings.append(JapanCVFinding(
                    "JP-ECTD4-CV-OID-001",
                    f"PMDA code-system OID {actual_oid} is not effective for {item.name} "
                    f"on the supplied application date; expected {expected_oid or 'an unresolved OID'}.",
                    item.xpath, code=str(attribute).strip(), code_system_oid=actual_oid,
                    vocabulary_id=item.vocabulary_id, vocabulary_version=item.version,
                ))
            elif expected_oid is not None and actual_oid in latest_by_oid and actual_oid not in path_oids.get(item.xpath, set()):
                other = latest_by_oid[actual_oid]
                findings.append(JapanCVFinding(
                    "JP-ECTD4-CV-OID-001",
                    f"PMDA code-system OID {actual_oid} is assigned to {other.name}, not {item.name}.",
                    item.xpath, code=str(attribute).strip(), code_system_oid=actual_oid,
                    vocabulary_id=other.vocabulary_id, vocabulary_version=other.version,
                ))

    historical_warned: set[str] = set()
    for item in package.code_sets:
        expression = _xpath_for_attribute(item.xpath)
        values, parents = root.xpath(expression), root.xpath(expression.rsplit("/@", 1)[0])
        if len(values) != len(parents):
            raise ValueError(f"PMDA XPath parent/attribute cardinality mismatch for {item.name}.")
        expected_oid = expected_by_name.get(item.name)
        historical_cv_unavailable = bool(
            application_date is not None and expected_oid and item.oid
            and expected_oid != item.oid
        )
        for raw_code, parent in zip(values, parents):
            if not isinstance(raw_code, str) or not raw_code.strip():
                continue
            code = raw_code.strip()
            actual_oid = (parent.get("codeSystem") or "").strip() if item.oid else None
            if item.oid and actual_oid != expected_oid:
                continue
            if historical_cv_unavailable:
                if item.name not in historical_warned:
                    findings.append(JapanCVFinding(
                        "JP-ECTD4-CV-HIST-001",
                        f"The application date selects historical OID {expected_oid} for {item.name}, "
                        f"but the supplied package contains CV {item.version} for current OID {item.oid}. "
                        "Historical code membership is not evaluated without the matching historical CV artifact.",
                        item.xpath, severity="warning", code_system_oid=actual_oid,
                        vocabulary_id=item.vocabulary_id, vocabulary_version=item.version,
                    ))
                    historical_warned.add(item.name)
                continue
            criterion_id = item.criterion_ids[0] if item.criterion_ids else "JP-ECTD4-CV-UNMAPPED"
            status = item.vocabulary.statuses.get(code, "").strip().casefold()
            if code not in item.vocabulary.codes:
                findings.append(JapanCVFinding(
                    criterion_id,
                    f"Value {code!r} is not in PMDA vocabulary {item.vocabulary_id} version {item.version}.",
                    item.xpath, code=code, code_system_oid=actual_oid,
                    vocabulary_id=item.vocabulary_id, vocabulary_version=item.version,
                ))
            elif code == "jp_other":
                findings.append(JapanCVFinding(
                    criterion_id,
                    "The PMDA CV marks jp_other for use only in unavoidable circumstances after consulting the authority.",
                    item.xpath, severity="warning", code=code,
                    code_system_oid=actual_oid, vocabulary_id=item.vocabulary_id,
                    vocabulary_version=item.version,
                ))
            elif status and status != "active":
                findings.append(JapanCVFinding(
                    criterion_id,
                    f"Value {code!r} is present but status is {item.vocabulary.statuses[code]!r}.",
                    item.xpath, code=code, code_system_oid=actual_oid,
                    vocabulary_id=item.vocabulary_id, vocabulary_version=item.version,
                ))
    return tuple(findings)


_PMDA_KEYWORD_TYPE_LABELS = {
    "group title": "ich_keyword_type_11",
    "study id study title": "ich_keyword_type_8",
    "study group order": "ich-study-group-order",
    "site-id": "ich_keyword_type_10",
    "site id": "ich_keyword_type_10",
    "document type": "ich-document",
    "excipient": "ich_keyword_type_6",
}
_PMDA_SPECIAL_DATA_KEYWORD_TYPES = {
    "jp-study-data-category",
    "jp-analysis-type",
    "jp-terminology(tabulation)",
    "jp-terminology(analysis)",
}


def _normalise_keyword_type_label(value: str) -> str:
    return " ".join(value.strip().lower().replace("_", " ").split())


def _parse_pmda_keyword_matrix_cell(cell: str) -> dict[str, bool]:
    import re

    matrix: dict[str, bool] = {}
    for label, requirement in re.findall(r"([^,]+?)\s*\(([RO])\)", cell, flags=re.IGNORECASE):
        normalised = _normalise_keyword_type_label(label)
        keyword_type = _PMDA_KEYWORD_TYPE_LABELS.get(normalised)
        if keyword_type is None:
            raise ValueError(f"Unmapped PMDA Context of Use keyword type {label.strip()!r}.")
        matrix[keyword_type] = requirement.upper() == "R"
    if cell and not matrix:
        raise ValueError(f"Could not parse PMDA Context of Use keyword matrix cell {cell!r}.")
    return matrix

def _sender_defined_keyword_type_pairs(root: etree._Element, ich_package) -> dict[tuple[str, str], str]:
    type_vocab = next(
        (item for item in ich_package.vocabularies
         if item.vocabulary_id == "ich-keyword-definition-type"),
        None,
    )
    type_oid = type_vocab.code_system_oid if type_vocab else None
    candidates: dict[tuple[str, str], set[str]] = {}
    if not type_oid:
        return {}
    for definition in root.iter():
        if not isinstance(definition.tag, str) or etree.QName(definition).localname != "keywordDefinition":
            continue
        type_node = next(
            (node for node in definition if isinstance(node.tag, str)
             and etree.QName(node).localname == "code"),
            None,
        )
        if type_node is None or (type_node.get("codeSystem") or "").strip() != type_oid:
            continue
        type_code = (type_node.get("code") or "").strip()
        if type_code not in ich_package.keyword_type_by_code:
            continue
        value_node = next(
            (node for node in definition if isinstance(node.tag, str)
             and etree.QName(node).localname == "value"),
            None,
        )
        if value_node is None:
            continue
        for item in value_node:
            if not isinstance(item.tag, str) or etree.QName(item).localname != "item":
                continue
            pair = ((item.get("code") or "").strip(), (item.get("codeSystem") or "").strip())
            if all(pair):
                candidates.setdefault(pair, set()).add(type_code)
    return {
        pair: next(iter(types))
        for pair, types in candidates.items()
        if len(types) == 1
    }


def _context_document_nodes(root: etree._Element, context: etree._Element) -> tuple[etree._Element, ...]:
    derived = next(
        (node for node in context if isinstance(node.tag, str)
         and etree.QName(node).localname == "derivedFrom"),
        None,
    )
    document_reference = next(
        (node for node in derived if isinstance(node.tag, str)
         and etree.QName(node).localname == "documentReference"),
        None,
    ) if derived is not None else None
    identifier = next(
        (node for node in document_reference if isinstance(node.tag, str)
         and etree.QName(node).localname == "id"),
        None,
    ) if document_reference is not None else None
    document_id = (identifier.get("root") or "").strip() if identifier is not None else ""
    if not document_id:
        return ()
    return tuple(
        document for document in root.iter()
        if isinstance(document.tag, str)
        and etree.QName(document).localname == "document"
        and any(
            isinstance(node.tag, str) and etree.QName(node).localname == "id"
            and (node.get("root") or "").strip() == document_id
            for node in document
        )
    )


def _context_document_paths(root: etree._Element, context: etree._Element) -> tuple[str, ...]:
    paths: list[str] = []
    for document in _context_document_nodes(root, context):
        text_node = next(
            (node for node in document if isinstance(node.tag, str)
             and etree.QName(node).localname == "text"),
            None,
        )
        if text_node is None:
            continue
        for reference in text_node:
            if isinstance(reference.tag, str) and etree.QName(reference).localname == "reference":
                value = (reference.get("value") or "").strip()
                if value:
                    paths.append(value.replace("\\", "/"))
    return tuple(paths)


def validate_pmda_context_keyword_matrix(
    root: etree._Element,
    package: JapanCVPackage,
    ich_package,
    *,
    ectd_type: str | None = None,
) -> tuple[JapanCVFinding, ...]:
    """Execute scoped PMDA CoU keyword matrix checks from JP CV v1.6.0.5.

    The workbook matrix defines permitted keyword types for each JP Context of
    Use code. ICH-controlled keyword types are resolved by the ICH CV package;
    sender-defined keyword lists are resolved through their Keyword Definition.
    Unknown/non-PMDA regional OIDs remain the responsibility of other profiles.
    """
    if ectd_type not in {None, "a", "b", "c"}:
        raise ValueError("jp_ectd_type must be one of 'a', 'b', 'c', or None.")
    context_set = next(
        (item for item in package.code_sets if item.name == "JP Context of Use"),
        None,
    )
    if context_set is None or not context_set.oid:
        return ()
    sender_types = _sender_defined_keyword_type_pairs(root, ich_package)
    findings: list[JapanCVFinding] = []
    special_oids = {
        item.oid: item.vocabulary_id
        for item in package.code_sets
        if item.oid and item.vocabulary_id in _PMDA_SPECIAL_DATA_KEYWORD_TYPES
    }

    # JP Study Data Category applicability is defined by submission type
    # for Contexts of Use generally, including those using ICH Context of Use
    # codes. Evaluate -145/-146 before the JP-specific matrix filter below.
    if ectd_type in {"b", "c"}:
        for context in root.iter():
            if not isinstance(context.tag, str) or etree.QName(context).localname != "contextOfUse":
                continue
            context_code_node = next(
                (node for node in context if isinstance(node.tag, str)
                 and etree.QName(node).localname == "code"),
                None,
            )
            context_code = (
                (context_code_node.get("code") or "").strip()
                if context_code_node is not None else ""
            )
            context_oid = (
                (context_code_node.get("codeSystem") or "").strip()
                if context_code_node is not None else ""
            )
            category_pairs: list[tuple[str, str]] = []
            for referenced_by in context:
                if not isinstance(referenced_by.tag, str) or etree.QName(referenced_by).localname != "referencedBy":
                    continue
                for keyword in referenced_by:
                    if not isinstance(keyword.tag, str) or etree.QName(keyword).localname != "keyword":
                        continue
                    keyword_code = next(
                        (node for node in keyword if isinstance(node.tag, str)
                         and etree.QName(node).localname == "code"),
                        None,
                    )
                    if keyword_code is None:
                        continue
                    pair = (
                        (keyword_code.get("code") or "").strip(),
                        (keyword_code.get("codeSystem") or "").strip(),
                    )
                    if not all(pair):
                        continue
                    resolved = (
                        ich_package.keyword_type_by_oid.get(pair[1])
                        or sender_types.get(pair)
                        or special_oids.get(pair[1])
                    )
                    if resolved == "jp-study-data-category":
                        category_pairs.append(pair)

            if ectd_type == "b" and not category_pairs:
                findings.append(JapanCVFinding(
                    "JP-eCTD4-145",
                    "eCTD type b Context of Use requires a JP Study Data Category Keyword.",
                    "/contextOfUse/referencedBy/keyword/code",
                    code=context_code or None, code_system_oid=context_oid or None,
                    vocabulary_id="JP Study Data Category",
                ))
            elif ectd_type == "c" and category_pairs:
                findings.append(JapanCVFinding(
                    "JP-eCTD4-146",
                    "A JP Study Data Category Keyword must not be assigned to a Context of Use in eCTD type c.",
                    "/contextOfUse/referencedBy/keyword/code",
                    code=category_pairs[0][0], code_system_oid=category_pairs[0][1],
                    vocabulary_id="JP Study Data Category",
                ))

    for context in root.iter():
        if not isinstance(context.tag, str) or etree.QName(context).localname != "contextOfUse":
            continue
        code_node = next(
            (node for node in context if isinstance(node.tag, str)
             and etree.QName(node).localname == "code"),
            None,
        )
        if code_node is None or (code_node.get("codeSystem") or "").strip() != context_set.oid:
            continue
        context_code = (code_node.get("code") or "").strip()
        matrix_item = next(
            (item for item in package.code_sets
             if item.name == "JP Context of Use"),
            None,
        )
        if matrix_item is None or context_code not in matrix_item.vocabulary.codes:
            continue
        row_matrix = package.context_keyword_matrix.get(context_code)
        if row_matrix is None:
            continue
        allowed = set(row_matrix)
        required = {keyword_type for keyword_type, is_required in row_matrix.items() if is_required}

        observed: dict[str, list[tuple[str, str]]] = {}
        for referenced_by in context:
            if not isinstance(referenced_by.tag, str) or etree.QName(referenced_by).localname != "referencedBy":
                continue
            for keyword in referenced_by:
                if not isinstance(keyword.tag, str) or etree.QName(keyword).localname != "keyword":
                    continue
                keyword_code = next(
                    (node for node in keyword if isinstance(node.tag, str)
                     and etree.QName(node).localname == "code"),
                    None,
                )
                if keyword_code is None:
                    continue
                pair = (
                    (keyword_code.get("code") or "").strip(),
                    (keyword_code.get("codeSystem") or "").strip(),
                )
                if not all(pair):
                    continue
                resolved = ich_package.keyword_type_by_oid.get(pair[1]) or sender_types.get(pair)
                if resolved is None:
                    resolved = special_oids.get(pair[1])
                if resolved is not None:
                    observed.setdefault(resolved, []).append(pair)

        paths = _context_document_paths(root, context)
        document_nodes = _context_document_nodes(root, context)
        is_electronic_data = any(
            re.search(r"(?:^|/)m5/datasets(?:/|$)", value, flags=re.IGNORECASE)
            for value in paths
        )
        is_sdtm_dataset = any(
            re.search(r"(?:^|/)tabulation/sdtm(?:_j)?(?:/|$)", value, flags=re.IGNORECASE)
            for value in paths
        )
        is_adam_dataset = any(
            re.search(r"(?:^|/)analysis/adam(?:_j)?(?:/|$)", value, flags=re.IGNORECASE)
            for value in paths
        )

        # The checklist applies these three study-data rules only to eCTD
        # types a) and b). Never guess the submission type from XML content.
        if ectd_type in {"a", "c"} and not is_electronic_data:
            for keyword_type in sorted(_PMDA_SPECIAL_DATA_KEYWORD_TYPES):
                pairs = observed.get(keyword_type, [])
                if pairs:
                    findings.append(JapanCVFinding(
                        "JP-eCTD4-144",
                        f"Keyword type {keyword_type} must not be assigned to a Context of Use that does not reference electronic study data.",
                        "/contextOfUse/referencedBy/keyword/code",
                        code=pairs[0][0], code_system_oid=pairs[0][1],
                        vocabulary_id="PMDA electronic study-data keyword restriction",
                    ))

        if ectd_type in {"a", "b"}:
            if is_electronic_data:
                # JP-eCTD4-150 compares the study identifier encoded in the
                # sender-defined study_id_study_title keyword with the
                # directory immediately below m5/datasets.
                study_keyword_pairs = observed.get("ich_keyword_type_8", [])
                if study_keyword_pairs:
                    study_folders: set[str] = set()
                    for path_value in paths:
                        match = re.search(
                            r"(?:^|/)m5/datasets/([^/]+)/",
                            path_value.replace("\\", "/"),
                            flags=re.IGNORECASE,
                        )
                        if match and match.group(1).casefold() not in {
                            "tabulation", "analysis", "iss", "ise"
                        }:
                            study_folders.add(match.group(1))
                    for study_keyword_code, study_keyword_oid in study_keyword_pairs:
                        study_id = study_keyword_code.split("_", 1)[0].strip()
                        if not study_id:
                            findings.append(JapanCVFinding(
                                "JP-eCTD4-150",
                                "not_evaluable: study_id_study_title Keyword does not contain a study ID before the first underscore.",
                                "/contextOfUse/referencedBy/keyword/code",
                                severity="warning",
                                code=study_keyword_code, code_system_oid=study_keyword_oid,
                                vocabulary_id="study id_study title",
                            ))
                        elif not study_folders:
                            findings.append(JapanCVFinding(
                                "JP-eCTD4-150",
                                "not_evaluable: no unambiguous study ID folder was found immediately below m5/datasets for the referenced electronic study data.",
                                "/document/text/reference/@value",
                                severity="warning",
                                code=study_keyword_code, code_system_oid=study_keyword_oid,
                                vocabulary_id="study id_study title",
                            ))
                        else:
                            for study_folder in sorted(study_folders):
                                if study_id.casefold() != study_folder.casefold():
                                    findings.append(JapanCVFinding(
                                        "JP-eCTD4-150",
                                        f"Study ID {study_id!r} in study_id_study_title Keyword does not match study ID folder {study_folder!r}.",
                                        "/contextOfUse/referencedBy/keyword/code",
                                        code=study_keyword_code, code_system_oid=study_keyword_oid,
                                        vocabulary_id="study id_study title",
                                    ))

                for required_type in ("jp-study-data-category", "jp-analysis-type"):
                    if required_type not in observed:
                        findings.append(JapanCVFinding(
                            "JP-eCTD4-143",
                            f"Electronic study data Context of Use {context_code} is missing required keyword type {required_type}.",
                            "/contextOfUse/referencedBy/keyword/code",
                            code=context_code, code_system_oid=context_set.oid,
                            vocabulary_id="JP Context of Use", vocabulary_version=context_set.version,
                        ))

            for analysis_code, analysis_oid in observed.get("jp-analysis-type", []):
                if analysis_code == "jp_non_cp":
                    continue
                if len(document_nodes) != 1:
                    findings.append(JapanCVFinding(
                        "JP-eCTD4-147",
                        "not_evaluable: JP-eCTD4-147 requires exactly one Document resolved from the Context of Use documentReference; "
                        f"found {len(document_nodes)} matching Documents.",
                        "/contextOfUse/derivedFrom/documentReference/id",
                        severity="warning",
                        code=analysis_code, code_system_oid=analysis_oid,
                        vocabulary_id="JP Analysis Type",
                    ))
                    continue
                document = document_nodes[0]
                text_node = next(
                    (node for node in document if isinstance(node.tag, str)
                     and etree.QName(node).localname == "text"),
                    None,
                )
                description = next(
                    (node for node in text_node if isinstance(node.tag, str)
                     and etree.QName(node).localname == "description"),
                    None,
                ) if text_node is not None else None
                description_value = (
                    (description.get("value") or "").strip()
                    if description is not None else ""
                )
                if not description_value:
                    findings.append(JapanCVFinding(
                        "JP-eCTD4-147",
                        "A non-jp_non_cp JP Analysis Type Keyword requires the referenced Document text.description@value.",
                        "/document/text/description/@value",
                        code=analysis_code, code_system_oid=analysis_oid,
                        vocabulary_id="JP Analysis Type",
                    ))

            if is_sdtm_dataset and "jp-terminology(tabulation)" not in observed:
                findings.append(JapanCVFinding(
                    "JP-eCTD4-148",
                    "A Context of Use referencing a file under tabulation/sdtm or tabulation/sdtm_j requires a JP Terminology(Tabulation) Keyword.",
                    "/contextOfUse/referencedBy/keyword/code",
                    code=context_code, code_system_oid=context_set.oid,
                    vocabulary_id="JP Terminology(Tabulation)",
                ))

            if is_adam_dataset and "jp-terminology(analysis)" not in observed:
                findings.append(JapanCVFinding(
                    "JP-eCTD4-149",
                    "A Context of Use referencing a file under analysis/adam or analysis/adam_j requires a JP Terminology(Analysis) Keyword.",
                    "/contextOfUse/referencedBy/keyword/code",
                    code=context_code, code_system_oid=context_set.oid,
                    vocabulary_id="JP Terminology(Analysis)",
                ))
        elif ectd_type is None and (
            is_electronic_data or is_sdtm_dataset or is_adam_dataset or bool(paths and observed)
            or any(keyword_type in observed for keyword_type in _PMDA_SPECIAL_DATA_KEYWORD_TYPES)
        ):
            findings.append(JapanCVFinding(
                "JP-ECTD4-TYPE-001",
                "Study-data checklist rules JP-eCTD4-143, -147, -148 and -149 were not evaluated because the Japan eCTD type (a, b or c) was not supplied.",
                "/controlActProcess/subject/submissionUnit",
                severity="warning",
                code=context_code, code_system_oid=context_set.oid,
                vocabulary_id="JP Context of Use", vocabulary_version=context_set.version,
            ))

        if paths:
            permitted = set(allowed)
            if is_electronic_data:
                permitted.update(_PMDA_SPECIAL_DATA_KEYWORD_TYPES)
            permission_rule_applies = (
                (is_electronic_data and ectd_type in {"a", "b"})
                or (not is_electronic_data and ectd_type in {"a", "c"})
            )
            if permission_rule_applies:
                for keyword_type, pairs in observed.items():
                    if keyword_type not in permitted:
                        rule_id = "JP-eCTD4-140" if is_electronic_data else "JP-eCTD4-139"
                        findings.append(JapanCVFinding(
                            rule_id,
                            f"Keyword type {keyword_type} is not permitted for JP Context of Use {context_code} in this document scope.",
                            "/contextOfUse/referencedBy/keyword/code",
                            code=pairs[0][0], code_system_oid=pairs[0][1],
                            vocabulary_id="JP Context of Use", vocabulary_version=context_set.version,
                        ))

        for keyword_type, pairs in observed.items():
            if len(pairs) > 1:
                findings.append(JapanCVFinding(
                    "JP-eCTD4-141",
                    f"Keyword type {keyword_type} is used more than once in the same Context of Use.",
                    "/contextOfUse/referencedBy/keyword/code",
                    code=pairs[-1][0], code_system_oid=pairs[-1][1],
                    vocabulary_id="JP Context of Use", vocabulary_version=context_set.version,
                ))

        for keyword_type in sorted(required - set(observed)):
            findings.append(JapanCVFinding(
                "JP-eCTD4-138",
                f"Required keyword type {keyword_type} is missing for JP Context of Use {context_code}.",
                "/contextOfUse",
                code=context_code, code_system_oid=context_set.oid,
                vocabulary_id="JP Context of Use", vocabulary_version=context_set.version,
            ))

        if "ich-study-group-order" in observed and "ich_keyword_type_8" not in observed:
            findings.append(JapanCVFinding(
                "JP-eCTD4-142",
                "ICH Study Group Order Keyword requires a study id_study title Keyword.",
                "/contextOfUse/referencedBy/keyword/code",
                code=context_code, code_system_oid=context_set.oid,
                vocabulary_id="JP Context of Use", vocabulary_version=context_set.version,
            ))
    return tuple(findings)
