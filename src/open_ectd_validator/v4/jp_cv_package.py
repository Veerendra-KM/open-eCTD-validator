"""PMDA Japan eCTD v4.0 CV package loader and field-level pre-checks."""
from __future__ import annotations

import hashlib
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
        code_sets: list[JapanCodeSet] = []
        label_differences: list[tuple[str, str, str, str]] = []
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
                    keyword_types.append(_cell(values[3] if len(values) > 3 else None))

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
            oid_crosswalk_verified=True, label_differences=tuple(label_differences),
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
    xml_file: str | Path, package: JapanCVPackage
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
    known_oids = package.by_oid()
    path_oids: dict[str, set[str]] = {}
    for item in package.code_sets:
        if item.oid:
            path_oids.setdefault(item.xpath, set()).add(item.oid)

    for xpath, allowed_oids in path_oids.items():
        expression = _xpath_for_attribute(xpath)
        parents, attributes = root.xpath(expression.rsplit("/@", 1)[0]), root.xpath(expression)
        if len(parents) != len(attributes):
            raise ValueError(f"PMDA XPath parent/attribute cardinality mismatch for {xpath}.")
        for attribute, parent in zip(attributes, parents):
            actual_oid = (parent.get("codeSystem") or "").strip()
            if actual_oid in known_oids and actual_oid not in allowed_oids:
                findings.append(JapanCVFinding(
                    "JP-ECTD4-CV-OID-001",
                    f"PMDA code-system OID {actual_oid} is not assigned to this field by the v1.6.0.5 CV workbook.",
                    xpath, code=str(attribute).strip(), code_system_oid=actual_oid,
                    vocabulary_id=known_oids[actual_oid].vocabulary_id,
                    vocabulary_version=known_oids[actual_oid].version,
                ))

    for item in package.code_sets:
        expression = _xpath_for_attribute(item.xpath)
        values, parents = root.xpath(expression), root.xpath(expression.rsplit("/@", 1)[0])
        if len(values) != len(parents):
            raise ValueError(f"PMDA XPath parent/attribute cardinality mismatch for {item.name}.")
        for raw_code, parent in zip(values, parents):
            if not isinstance(raw_code, str) or not raw_code.strip():
                continue
            code = raw_code.strip()
            actual_oid = (parent.get("codeSystem") or "").strip() if item.oid else None
            if item.oid and actual_oid != item.oid:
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
