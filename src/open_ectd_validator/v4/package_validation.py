"""ICH eCTD v4.0 submission-package checks from Appendix 2."""
from __future__ import annotations

import hashlib
import re
from dataclasses import dataclass
from pathlib import Path, PurePosixPath
from typing import Any, Iterable

from ..diagnostic_enrichment import enrich_finding_record_with_knowledge

from lxml import etree


@dataclass(frozen=True, slots=True)
class V4PackageFinding:
    rule_id: str
    severity: str
    category: str
    message: str
    path: str | None = None

    @property
    def issue_record(self) -> dict[str, Any]:
        \"\"\"Return a serializable diagnostic record enriched by exact rule-ID lookup.

        Regulatory rule IDs are not assumed to be internal diagnostic codes.
        Unmapped records remain explicitly marked as such, and the original
        rule ID, severity, category, message and path are preserved.
        \"\"\"
        return enrich_finding_record_with_knowledge({
            \"rule_id\": self.rule_id,
            \"severity\": self.severity,
            \"category\": self.category,
            \"message\": self.message,
            \"path\": self.path,
        })


def _parser() -> etree.XMLParser:
    return etree.XMLParser(
        resolve_entities=False, no_network=True, load_dtd=False,
        recover=False, huge_tree=False, remove_comments=True,
    )


def _local(node: etree._Element) -> str:
    return etree.QName(node).localname if isinstance(node.tag, str) else ""


def _desc(root: etree._Element, name: str) -> list[etree._Element]:
    return [node for node in root.iter() if node is not root and _local(node) == name]


def _attr(node: etree._Element | None, name: str) -> str | None:
    if node is None:
        return None
    return (node.get(name) or "").strip() or None


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def validate_v4_submission_package(
    submission_root: str | Path,
    message_file: str | Path,
    *,
    allowed_package_files: Iterable[str] = (),
) -> tuple[V4PackageFinding, ...]:
    """Validate selected ICH Appendix 2 package rules against a local package root.

    The package root is the region-specific folder containing the sequence
    folder. The message is expected at <package-root>/<sequence>/submissionunit.xml.
    """
    raw_root = Path(submission_root)
    raw_message = Path(message_file)
    if raw_root.is_symlink() or raw_message.is_symlink():
        return (V4PackageFinding(
            "eCTD4-063", "error", "Business Rule",
            "The selected package root and submissionunit.xml must not be symbolic links.",
            str(raw_message),
        ),)
    root = raw_root.resolve()
    message = raw_message.resolve()
    findings: list[V4PackageFinding] = []

    def fail(rule_id: str, message_text: str, path: Path | None = None) -> None:
        findings.append(V4PackageFinding(
            rule_id, "error", "Business Rule", message_text,
            str(path) if path is not None else None,
        ))

    try:
        message.relative_to(root)
    except ValueError:
        fail("eCTD4-063", "submissionunit.xml must be located inside the selected package root.", message)
        return tuple(findings)

    if message.name != "submissionunit.xml" or not message.is_file() or message.is_symlink():
        fail("eCTD4-059", "A regular file named exactly submissionunit.xml is required.", message)

    try:
        xml_root = etree.parse(str(message), _parser()).getroot()
    except (OSError, etree.XMLSyntaxError):
        # The message rule engine reports XML well-formedness. Package checks
        # that require message structure cannot run without a parsed message.
        return tuple(findings)

    units = _desc(xml_root, "submissionUnit")
    unit = units[0] if len(units) == 1 else None
    component_of1 = next((child for child in unit if _local(child) == "componentOf1"), None) if unit is not None else None
    sequence = next(iter(_desc(component_of1, "sequenceNumber")), None) if component_of1 is not None else None
    raw_sequence = _attr(sequence, "value")
    try:
        sequence_number = int(raw_sequence or "")
    except ValueError:
        sequence_number = None

    if unit is None or sequence_number is None:
        fail("eCTD4-063", "A single submissionUnit with a valid sequence number is required to verify package placement.", message)
        return tuple(findings)

    if message.parent.name != str(sequence_number):
        fail(
            "eCTD4-063",
            f"submissionunit.xml must be placed in the sequence-number folder named {sequence_number}.",
            message,
        )

    sequence_folder = message.parent
    checksum_file = sequence_folder / "sha256.txt"
    if not checksum_file.is_file() or checksum_file.is_symlink():
        fail("eCTD4-060", "A regular sha256.txt checksum file is required beside submissionunit.xml.", checksum_file)

    candidates = [
        path for path in root.rglob("*")
        if path.is_file() and not path.is_symlink() and path.name.lower() == "submissionunit.xml"
        and not any(parent.is_symlink() for parent in path.parents if parent != root.parent)
    ]
    if len(candidates) != 1:
        fail("eCTD4-061", f"Exactly one submissionunit.xml is allowed in the selected package; found {len(candidates)}.", root)

    if checksum_file.is_file() and not checksum_file.is_symlink() and message.is_file():
        try:
            lines = [line.strip() for line in checksum_file.read_text(encoding="utf-8").splitlines() if line.strip()]
        except (OSError, UnicodeError):
            lines = []
        expected = None
        if len(lines) == 1:
            match = re.fullmatch(r"([0-9a-fA-F]{64})(?:\s+\*?submissionunit\.xml)?", lines[0])
            if match:
                expected = match.group(1).lower()
        if expected is None or expected != _sha256(message):
            fail("eCTD4-062", "sha256.txt must contain the matching SHA-256 checksum for submissionunit.xml.", checksum_file)

    # eCTD4-069 is evaluated against the complete selected package root.
    # Regional implementation packages may contain legitimate support files,
    # so callers must supply their region's explicit allow-list.
    referenced_files: set[str] = {message.relative_to(root).as_posix()}
    if checksum_file.is_file() and not checksum_file.is_symlink():
        referenced_files.add(checksum_file.relative_to(root).as_posix())
    for document in _desc(xml_root, "document"):
        text_node = next((child for child in document if _local(child) == "text"), None)
        reference = next((child for child in text_node if _local(child) == "reference"), None) if text_node is not None else None
        raw_path = _attr(reference, "value")
        if raw_path:
            candidate = (sequence_folder / Path(raw_path)).resolve()
            try:
                referenced_files.add(candidate.relative_to(root).as_posix())
            except ValueError:
                pass
    allowed_files: set[str] = set()
    for item in allowed_package_files:
        # Allow-list entries are package-root-relative, never parent-relative.
        raw_item = str(item).strip()
        if not raw_item or "\\" in raw_item:
            continue
        allow_path = PurePosixPath(raw_item)
        if allow_path.is_absolute() or any(part == ".." for part in allow_path.parts):
            continue
        normalized = PurePosixPath(*(part for part in allow_path.parts if part not in {"", "."}))
        if normalized.parts:
            allowed_files.add(normalized.as_posix())
    for candidate in root.rglob("*"):
        if not candidate.is_file() or candidate.is_symlink():
            continue
        if any(parent.is_symlink() for parent in candidate.parents if parent != root.parent):
            continue
        relative_name = candidate.relative_to(root).as_posix()
        # A bare filename is a sequence-folder exception. This supports
        # regional companion files such as TGA warnings.xml without a
        # sequence-number-specific allow-list entry. Nested files are not
        # exempted by a bare filename.
        sequence_folder_name_match = (
            candidate.parent == sequence_folder
            and candidate.name in allowed_files
        )
        if (
            relative_name not in referenced_files
            and relative_name not in allowed_files
            and not sequence_folder_name_match
        ):
            fail(
                "eCTD4-069",
                "Unassociated package file is not referenced by a Document and is not present in the selected regional allow-list: "
                f"{relative_name}.",
                candidate,
            )

    for document in _desc(xml_root, "document"):
        text_node = next((child for child in document if _local(child) == "text"), None)
        if text_node is None:
            continue
        reference = next((child for child in text_node if _local(child) == "reference"), None)
        raw_path = _attr(reference, "value")
        if not raw_path:
            continue
        # ICH IG 1.7 section 5.2.1 permits ASCII alphanumerics and the
        # listed special characters. Forward slash separates path segments.
        # A period is retained only in the final filename component for its
        # file extension; asterisk and other URI-reserved characters are not
        # part of the ICH allowable-special-character table.
        allowed_special = set("$-_+!'()")
        path_parts = raw_path.split("/")
        invalid = []
        for index, part in enumerate(path_parts):
            for char in part:
                if char.isascii() and char.isalnum():
                    continue
                if char in allowed_special:
                    continue
                if char == "." and index == len(path_parts) - 1:
                    continue
                invalid.append(char)
        if invalid:
            invalid_display = "".join(sorted(set(invalid)))
            fail(
                "eCTD4-074",
                f"Document path contains characters outside the ICH allowable set: {invalid_display}.",
                reference,
            )
        relative = Path(raw_path)
        unresolved = sequence_folder / relative
        cursor = sequence_folder
        symlinked = False
        for part in relative.parts:
            if part in {"", "."}:
                continue
            cursor = cursor / part
            if cursor.is_symlink():
                symlinked = True
                break
        resolved = unresolved.resolve()
        try:
            resolved.relative_to(root)
        except ValueError:
            fail("eCTD4-051", "Document path escapes the selected package root.", reference)
            continue
        if symlinked or not resolved.is_file():
            fail("eCTD4-051", f"Referenced document file is missing or traverses a symbolic link: {raw_path}.", reference)
            continue

        filename = relative.name
        if len(filename) > 64:
            fail("eCTD4-065", f"Document filename exceeds the 64-character limit: {filename}.", reference)
        package_relative = resolved.relative_to(root)
        for part in package_relative.parts[:-1]:
            if len(part) > 64:
                fail("eCTD4-066", f"Folder name exceeds the 64-character limit: {part}.", reference)
        # ICH IG 1.7 section 5.2.2 measures the referenced path including
        # its first-level folder. The sequence-folder prefix is not part of
        # text.reference@value and must not be counted a second time.
        reference_path = PurePosixPath(raw_path).as_posix()
        if len(reference_path) > 180:
            fail("eCTD4-067", f"Folder path exceeds the 180-character limit: {reference_path}.", reference)


        algorithm = (_attr(text_node, "integrityCheckAlgorithm") or "").upper()
        integrity = next((child for child in text_node if _local(child) == "integrityCheck"), None)
        expected_checksum = (
            (integrity.get("value") or "".join(integrity.itertext())).strip()
            if integrity is not None else ""
        )
        if algorithm != "SHA256":
            fail("eCTD4-064", f"Document integrityCheckAlgorithm must be SHA256 for ICH package checksum verification: {raw_path}.", reference)
        elif not expected_checksum:
            fail("eCTD4-064", f"Document integrityCheck checksum is missing: {raw_path}.", reference)
        elif expected_checksum.lower() != _sha256(resolved):
            fail("eCTD4-064", f"Document SHA-256 checksum does not match the referenced file: {raw_path}.", reference)

    return tuple(findings)


def validate_pmda_jp_v4_package(
    submission_root: str | Path,
    message_file: str | Path,
) -> tuple[V4PackageFinding, ...]:
    """Evaluate 22 scoped PMDA JP package checklist pre-checks.

    The implementation follows the PMDA JP Check Items List v1.6.0.0.
    The English list is provisional; confirm the Japanese original before
    production qualification. The selected root is the receipt-number folder
    containing the numeric sequence folder and submissionunit.xml.
    """
    from pypdf import PdfReader

    raw_root = Path(submission_root)
    raw_message = Path(message_file)
    if raw_root.is_symlink() or raw_message.is_symlink():
        return (V4PackageFinding(
            "JP-eCTD4-030", "error", "PMDA JP Package",
            "The selected package root and submissionunit.xml must not be symbolic links.",
            str(raw_message),
        ),)
    root = raw_root.resolve()
    message = raw_message.resolve()
    findings: list[V4PackageFinding] = []

    def fail(
        rule_id: str,
        text: str,
        path: Path | None = None,
        *,
        severity: str = "error",
    ) -> None:
        findings.append(V4PackageFinding(
            rule_id, severity, "PMDA JP Package", text,
            str(path) if path is not None else None,
        ))

    try:
        message.relative_to(root)
    except ValueError:
        fail("JP-eCTD4-030", "submissionunit.xml must be inside the selected receipt-number folder.", message)
        return tuple(findings)
    if message.name != "submissionunit.xml":
        fail("JP-eCTD4-003", "The required message filename is submissionunit.xml.", message)
        return tuple(findings)
    if not message.is_file():
        fail("JP-eCTD4-003", "submissionunit.xml must exist directly under the sequence folder.", message)
        fail("JP-eCTD4-030", "The submissionunit.xml checksum cannot be verified because the message file is missing.", message)
        return tuple(findings)

    sequence_folder = message.parent
    checksum_file = sequence_folder / "sha256.txt"
    try:
        xml_root = etree.parse(str(message), _parser()).getroot()
    except (OSError, etree.XMLSyntaxError) as exc:
        fail(
            "PMDA-PKG-SETUP-001",
            f"PMDA package checks could not run because submissionunit.xml is unreadable or malformed: {type(exc).__name__}.",
            message,
        )
        return tuple(findings)

    module_entries: list[Path] = []
    module_files: list[Path] = []
    dossier_entries: list[Path] = []
    dossier_files: list[Path] = []
    study_data_entries: list[Path] = []
    study_data_files: list[Path] = []
    for module in ("m1", "m2", "m3", "m4", "m5"):
        module_root = sequence_folder / module
        if not module_root.exists() or module_root.is_symlink():
            continue
        module_entries.append(module_root)
        dossier_entries.append(module_root)
        for candidate in module_root.rglob("*"):
            if candidate.is_symlink() or not (candidate.is_file() or candidate.is_dir()):
                continue
            try:
                candidate.resolve().relative_to(root)
            except (OSError, ValueError):
                continue
            module_entries.append(candidate)
            relative_to_module = candidate.relative_to(module_root)
            is_study_data = module == "m5" and relative_to_module.parts[:1] == ("datasets",)
            if is_study_data:
                study_data_entries.append(candidate)
            else:
                dossier_entries.append(candidate)
            if not candidate.is_file():
                continue
            module_files.append(candidate)
            if is_study_data:
                study_data_files.append(candidate)
                continue
            if tuple(part.lower() for part in candidate.relative_to(sequence_folder).parts) == (
                "m1", "jp", "cover.pdf"
            ):
                continue
            dossier_files.append(candidate)

    # JP-eCTD4-003: the sequence folder contains only the required message,
    # checksum file and CTD module folders.
    allowed_sequence_items = {
        "submissionunit.xml", "sha256.txt", "m1", "m2", "m3", "m4", "m5",
    }
    try:
        sequence_children = tuple(sequence_folder.iterdir())
    except OSError:
        sequence_children = ()
    for child in sequence_children:
        if child.name not in allowed_sequence_items:
            fail(
                "JP-eCTD4-003",
                "The sequence folder contains an item other than submissionunit.xml, sha256.txt or m1-m5.",
                child,
            )
            continue
        if child.name in {"m1", "m2", "m3", "m4", "m5"} and not child.is_dir():
            fail("JP-eCTD4-003", f"{child.name} must be a folder.", child)
        if child.name in {"submissionunit.xml", "sha256.txt"} and not child.is_file():
            fail("JP-eCTD4-003", f"{child.name} must be a regular file.", child)
    if not checksum_file.is_file() or checksum_file.is_symlink():
        fail("JP-eCTD4-003", "sha256.txt must exist directly under the sequence folder.", checksum_file)

    # JP-eCTD4-004: at most six folder levels below the sequence folder,
    # excluding electronic study-data paths.
    for entry in dossier_entries:
        if entry.is_dir() and len(entry.relative_to(sequence_folder).parts) > 6:
            fail(
                "JP-eCTD4-004",
                "The folder hierarchy must not exceed six levels below the sequence folder.",
                entry,
            )

    # JP-eCTD4-005: no empty folders at the third level or below.
    for entry in module_entries:
        if entry.is_dir():
            try:
                is_empty = not any(entry.iterdir())
            except OSError:
                is_empty = True
            if is_empty:
                fail(
                    "JP-eCTD4-005",
                    "Empty folders are not permitted at the third level or below.",
                    entry,
                )

    # JP-eCTD4-007: the Japanese regional m1/jp folder must exist.
    m1_root = sequence_folder / "m1"
    m1_jp_root = m1_root / "jp"
    if not m1_jp_root.is_dir() or m1_jp_root.is_symlink():
        fail("JP-eCTD4-007", "The m1/jp folder must exist as a regular directory.", m1_jp_root)

    # JP-eCTD4-008: CTD Module 1 files must be placed under m1/jp.
    if m1_root.is_dir() and not m1_root.is_symlink():
        for candidate in m1_root.rglob("*"):
            if not candidate.is_file() or candidate.is_symlink():
                continue
            relative = candidate.relative_to(m1_root)
            if not relative.parts or relative.parts[0].lower() != "jp":
                fail(
                    "JP-eCTD4-008",
                    "CTD Module 1 files must be placed under m1/jp.",
                    candidate,
                )

    # JP-eCTD4-002: the sequence directory must match the message sequence number.
    units = _desc(xml_root, "submissionUnit")
    unit = units[0] if len(units) == 1 else None
    component_of1 = next(
        (child for child in unit if _local(child) == "componentOf1"),
        None,
    ) if unit is not None else None
    sequence_node = next(
        iter(_desc(component_of1, "sequenceNumber")),
        None,
    ) if component_of1 is not None else None
    raw_sequence = (
        sequence_node.get("value") or "".join(sequence_node.itertext()).strip()
        if sequence_node is not None else None
    )
    try:
        sequence_number = int(raw_sequence or "")
    except ValueError:
        sequence_number = None
    if sequence_number is None or sequence_number < 1:
        fail(
            "JP-eCTD4-002",
            "The submission sequence number could not be read from submissionunit.xml.",
            message,
        )
    elif not sequence_folder.name.isdigit() or int(sequence_folder.name) != sequence_number:
        fail(
            "JP-eCTD4-002",
            f"The sequence folder name must equal the submission sequence number {sequence_number}.",
            sequence_folder,
        )

    # JP-eCTD4-016: non-study-data names use the PMDA character set and lowercase.
    allowed_special = set("$-_+!'()")
    for entry in dossier_entries:
        if entry.is_dir():
            name = entry.name
            if name != name.lower() or any(
                not (char.isascii() and char.isalnum()) and char not in allowed_special
                for char in name
            ):
                fail(
                    "JP-eCTD4-016",
                    "Folder names must be lowercase and use only ASCII alphanumerics or $ - _ + ! ' ( ).",
                    entry,
                )
            continue
        name = entry.name
        stem, extension = name.rsplit(".", 1) if "." in name else (name, "")
        invalid = any(
            not (char.isascii() and char.isalnum()) and char not in allowed_special
            for char in stem
        ) or any(not (char.isascii() and char.isalnum()) for char in extension)
        if name != name.lower() or invalid:
            fail(
                "JP-eCTD4-016",
                "File names must be lowercase and use only ASCII alphanumerics or $ - _ + ! ' ( ), with a single file extension.",
                entry,
            )

    # JP-eCTD4-017: study-data folder/file stems are restricted to a-z, 0-9, hyphen and underscore.
    for entry in study_data_entries:
        name = entry.name
        stem = name.rsplit(".", 1)[0] if entry.is_file() and "." in name else name
        if not re.fullmatch(r"[a-z0-9_-]+", stem):
            fail(
                "JP-eCTD4-017",
                "Electronic study-data folder and file names must use only lowercase a-z, 0-9, hyphen and underscore (excluding the extension).",
                entry,
            )

    # JP-eCTD4-018: non-study-data paths are limited to 180 characters from the receipt folder.
    for entry in dossier_entries:
        relative = entry.relative_to(root)
        full_path = PurePosixPath(root.name, *relative.parts).as_posix()
        if len(full_path) > 180:
            fail(
                "JP-eCTD4-018",
                "The path from the first-level receipt-number folder must not exceed 180 characters.",
                entry,
            )

    # JP-eCTD4-019: electronic study-data paths are limited to 160 characters from m5.
    m5_root = sequence_folder / "m5"
    for entry in study_data_entries:
        try:
            relative = entry.relative_to(m5_root)
        except ValueError:
            continue
        if len(PurePosixPath(*relative.parts).as_posix()) > 160:
            fail(
                "JP-eCTD4-019",
                "The electronic study-data path from the m5 folder must not exceed 160 characters.",
                entry,
            )

    # JP-eCTD4-020 and -021: folder-name length limits.
    for entry in dossier_entries:
        if entry.is_dir() and len(entry.name) > 64:
            fail(
                "JP-eCTD4-020",
                "Non-study-data folder names must not exceed 64 characters.",
                entry,
            )
    for entry in study_data_entries:
        if entry.is_dir() and len(entry.name) > 32:
            fail(
                "JP-eCTD4-021",
                "Electronic study-data folder names must not exceed 32 characters.",
                entry,
            )

    # JP-eCTD4-022 and -023: filename limits, with dataset-specific length.
    for entry in dossier_entries:
        if entry.is_file() and len(entry.name) > 64:
            fail(
                "JP-eCTD4-022",
                "Non-study-data file names, including the extension, must not exceed 64 characters.",
                entry,
            )
    for entry in study_data_files:
        limit = 32 if entry.suffix.lower() in {".xpt", ".sas7bdat"} else 64
        if len(entry.name) > limit:
            fail(
                "JP-eCTD4-023",
                f"Electronic study-data file names, including the extension, must not exceed {limit} characters.",
                entry,
            )

    # JP-eCTD4-024: file names may contain only one extension.
    for candidate in module_files:
        if candidate.name.count(".") > 1:
            fail(
                "JP-eCTD4-024",
                "File names must contain only one extension; periods are not permitted in the base name.",
                candidate,
            )

    # JP-eCTD4-025: CTD dossier file extensions are three or four characters.
    for candidate in dossier_files:
        extension = candidate.suffix[1:] if candidate.suffix.startswith(".") else ""
        if len(extension) not in {3, 4}:
            fail(
                "JP-eCTD4-025",
                "The CTD dossier file extension must contain exactly 3 or 4 characters.",
                candidate,
            )

    # JP-eCTD4-026: compressed archives are not permitted in CTD Modules 2-5.
    compressed_extensions = {".zip", ".7z", ".rar", ".tar", ".gz", ".tgz", ".bz2", ".xz"}
    for candidate in module_files:
        relative_parts = candidate.relative_to(sequence_folder).parts
        if not relative_parts or relative_parts[0] not in {"m2", "m3", "m4", "m5"}:
            continue
        if candidate.suffix.lower() in compressed_extensions:
            fail(
                "JP-eCTD4-026",
                "Compressed archive files are not permitted in CTD Modules 2 through 5.",
                candidate,
            )

    # JP-eCTD4-027 and -028: permitted format and 500 MiB maximum.
    maximum_bytes = 500 * 1024 * 1024
    for candidate in dossier_files:
        if candidate.suffix.lower() not in {".pdf", ".xlsx"}:
            fail(
                "JP-eCTD4-027",
                "CTD dossier files must be PDF (.pdf) or Microsoft Excel (.xlsx).",
                candidate,
                severity="warning",
            )
        try:
            if candidate.stat().st_size > maximum_bytes:
                fail(
                    "JP-eCTD4-028",
                    "CTD dossier file size must not exceed 500 MB.",
                    candidate,
                )
        except OSError:
            fail("JP-eCTD4-028", "CTD dossier file size could not be inspected.", candidate)

    # JP-eCTD4-029: PDFs must not contain annotations.
    for candidate in dossier_files:
        if candidate.suffix.lower() != ".pdf":
            continue
        try:
            if candidate.stat().st_size > maximum_bytes:
                # JP-eCTD4-028 already reports the size violation. Avoid
                # loading an oversized PDF into memory for annotation checks.
                continue
            reader = PdfReader(str(candidate), strict=False)
            if reader.is_encrypted:
                raise ValueError("encrypted PDF")
            has_non_widget_annotation = any(
                any(
                    str(annotation.get_object().get("/Subtype", "")) != "/Widget"
                    for annotation in (page.get("/Annots") or [])
                )
                for page in reader.pages
            )
            if has_non_widget_annotation:
                fail(
                    "JP-eCTD4-029",
                    "CTD dossier PDF contains one or more non-form annotations.",
                    candidate,
                    severity="warning",
                )
        except Exception as exc:
            fail(
                "JP-eCTD4-029",
                f"PDF annotation status could not be verified ({type(exc).__name__}).",
                candidate,
                severity="warning",
            )

    # JP-eCTD4-031: every file in this Submission Unit must be referenced
    # by a Document, except the message, checksum file and cover letter.
    referenced_paths = {
        "submissionunit.xml",
        "sha256.txt",
        "m1/jp/cover.pdf",
    }
    for document in _desc(xml_root, "document"):
        text_node = next((child for child in document if _local(child) == "text"), None)
        reference = next(
            (child for child in text_node if _local(child) == "reference"),
            None,
        ) if text_node is not None else None
        raw_path = _attr(reference, "value")
        if not raw_path or "\\" in raw_path:
            continue
        reference_path = PurePosixPath(raw_path)
        if reference_path.is_absolute() or any(part == ".." for part in reference_path.parts):
            continue
        normalized = PurePosixPath(*(
            part for part in reference_path.parts if part not in {"", "."}
        )).as_posix()
        if normalized:
            referenced_paths.add(normalized)

    for candidate in sequence_folder.rglob("*"):
        if candidate.is_symlink():
            fail(
                "JP-eCTD4-031",
                "Submission Unit contains a symbolic link that cannot be admitted as a referenced dossier file.",
                candidate,
            )
            continue
        if not candidate.is_file():
            continue
        relative_name = candidate.relative_to(sequence_folder).as_posix()
        if relative_name in referenced_paths:
            continue
        if any(
            parent.is_symlink() for parent in candidate.parents
            if parent != sequence_folder.parent
        ):
            fail(
                "JP-eCTD4-031",
                "Submission Unit file traverses a symbolic link and cannot be admitted as a referenced dossier file.",
                candidate,
            )
            continue
        fail(
            "JP-eCTD4-031",
            f"Submission Unit file is not referenced by the XML message: {relative_name}.",
            candidate,
        )

    # JP-eCTD4-030: sha256.txt must match the message instance.
    if not checksum_file.is_file() or checksum_file.is_symlink():
        fail("JP-eCTD4-030", "A regular sha256.txt file is required beside submissionunit.xml.", checksum_file)
    else:
        try:
            lines = [
                line.strip()
                for line in checksum_file.read_text(encoding="utf-8").splitlines()
                if line.strip()
            ]
        except (OSError, UnicodeError):
            lines = []
        expected = None
        if len(lines) == 1:
            match = re.fullmatch(
                r"([0-9a-fA-F]{64})(?:\s+\*?submissionunit\.xml)?",
                lines[0],
            )
            if match:
                expected = match.group(1).lower()
        if expected is None or expected != _sha256(message):
            fail(
                "JP-eCTD4-030",
                "sha256.txt must contain the matching SHA-256 checksum for submissionunit.xml.",
                checksum_file,
            )

    return tuple(findings)
