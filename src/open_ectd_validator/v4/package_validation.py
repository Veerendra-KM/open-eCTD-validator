"""ICH eCTD v4.0 submission-package checks from Appendix 2."""
from __future__ import annotations

import hashlib
import re
from dataclasses import dataclass
from pathlib import Path, PurePosixPath
from typing import Iterable

from lxml import etree


@dataclass(frozen=True, slots=True)
class V4PackageFinding:
    rule_id: str
    severity: str
    category: str
    message: str
    path: str | None = None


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
