"""Safe, evidence-preserving inspection of FDA eCTD v4.0 sample ZIP archives.

This module inventories archive members and parses Submission Unit messages.
It does not infer FDA lifecycle classifications or treat sample content as
normative validation fixtures.
"""
from __future__ import annotations

from dataclasses import asdict, dataclass
import hashlib
from pathlib import PurePosixPath
import tempfile
from pathlib import Path
from typing import Any
from zipfile import BadZipFile, ZipFile
import stat

from lxml import etree

from .message_parser import parse_v4_message
from ..diagnostic_enrichment import enrich_finding_record_with_knowledge
from ..validation_error_database import load_validation_error_database


@dataclass(frozen=True, slots=True)
class FDAArchiveIssue:
    code: str
    message: str
    member_path: str | None = None


@dataclass(frozen=True, slots=True)
class FDAArchiveMember:
    path: str
    size_bytes: int
    sha256: str
    artifact_type: str
    parse_status: str = "not_applicable"


@dataclass(frozen=True, slots=True)
class FDASampleDeclaration:
    declaration_index: int
    source_xpath: str
    submission_unit_type_code: str | None
    submission_unit_type_code_system: str | None
    submission_type_code: str | None
    submission_type_code_system: str | None
    identifiers: tuple[dict[str, str | None], ...]
    activity_start_classification: str = "not_evaluable"


@dataclass(frozen=True, slots=True)
class FDASampleMessage:
    sample_id: str
    message_id: str
    sequence_number: int | None
    application_id: str
    archive_path: str
    xml_sha256: str
    parse_status: str
    declarations: tuple[FDASampleDeclaration, ...] = ()


@dataclass(frozen=True, slots=True)
class FDAArchiveInspection:
    archive_filename: str
    archive_size_bytes: int
    archive_sha256: str
    members: tuple[FDAArchiveMember, ...]
    messages: tuple[FDASampleMessage, ...]
    issues: tuple[FDAArchiveIssue, ...]

    @property
    def counts(self) -> dict[str, int]:
        return {
            "archive_members": len(self.members),
            "submissionunit_xml_files": sum(
                item.artifact_type == "submissionunit_xml" for item in self.members
            ),
            "parsed_messages": sum(item.parse_status == "parsed" for item in self.messages),
            "parse_errors": sum(item.parse_status == "parse_error" for item in self.messages),
            "submission_declarations": sum(len(item.declarations) for item in self.messages),
        }

    def to_dict(self) -> dict[str, Any]:
        diagnostic_database = load_validation_error_database()
        enriched_issues = [
            enrich_finding_record_with_knowledge(
                asdict(item), database=diagnostic_database
            )
            for item in self.issues
        ]
        issue_diagnostics = [
            {
                "issue_index": index,
                "issue_code": issue.code,
                "match_status": (
                    "matched"
                    if item["diagnostic_knowledge"].get("status") == "matched"
                    else "unmapped"
                ),
                "diagnostic": (
                    item["diagnostic_knowledge"]
                    if item["diagnostic_knowledge"].get("status") == "matched"
                    else None
                ),
            }
            for index, (issue, item) in enumerate(zip(self.issues, enriched_issues))
        ]
        return {
            "archive_filename": self.archive_filename,
            "archive_size_bytes": self.archive_size_bytes,
            "archive_sha256": self.archive_sha256,
            "counts": self.counts,
            "members": [asdict(item) for item in self.members],
            "messages": [asdict(item) for item in self.messages],
            "issues": enriched_issues,
            "issue_diagnostics": issue_diagnostics,
            "interpretation_boundary": {
                "activity_start_classification": "not_evaluable",
                "sample_content_is_normative": False,
            },
        }


def _safe_member_path(name: str) -> bool:
    if not name or chr(92) in name:
        return False
    path = PurePosixPath(name)
    return not path.is_absolute() and all(part not in {"", ".", ".."} for part in path.parts)


def _sample_id(member_path: str) -> str:
    parts = PurePosixPath(member_path).parts
    return parts[0] if len(parts) > 1 else "archive-root"


def _local(node: etree._Element) -> str:
    return etree.QName(node).localname


def inspect_fda_sample_archive(
    archive_path: str | Path,
    *,
    max_members: int = 20_000,
    max_member_bytes: int = 50 * 1024 * 1024,
    max_total_uncompressed_bytes: int = 500 * 1024 * 1024,
) -> FDAArchiveInspection:
    """Inventory a ZIP without extracting paths to disk.

    Unsafe paths, symlinks, duplicate names, encrypted entries, and oversized
    members are rejected. XML parsing disables entities, DTD loading, and
    network access. A parse error is retained as an issue, never silently lost.
    """
    path = Path(archive_path)
    archive_size = path.stat().st_size
    archive_hasher = hashlib.sha256()
    with path.open("rb") as archive_stream:
        for chunk in iter(lambda: archive_stream.read(1024 * 1024), b""):
            archive_hasher.update(chunk)
    archive_hash = archive_hasher.hexdigest()
    members: list[FDAArchiveMember] = []
    messages: list[FDASampleMessage] = []
    issues: list[FDAArchiveIssue] = []

    try:
        archive = ZipFile(path)
    except (OSError, BadZipFile) as exc:
        return FDAArchiveInspection(
            path.name, archive_size, archive_hash, (), (),
            (FDAArchiveIssue("ARCHIVE_UNREADABLE", str(exc)),),
        )

    with archive:
        infos = archive.infolist()
        if len(infos) > max_members:
            return FDAArchiveInspection(
                path.name, archive_size, archive_hash, (), (),
                (FDAArchiveIssue("ARCHIVE_MEMBER_LIMIT_EXCEEDED",
                                 f"Archive contains {len(infos)} members; limit is {max_members}."),),
            )
        names: set[str] = set()
        total_size = 0
        for info in infos:
            name = info.filename
            if info.is_dir():
                continue
            if not _safe_member_path(name):
                issues.append(FDAArchiveIssue("UNSAFE_ARCHIVE_PATH",
                                              "Archive member path is absolute or contains traversal or unsupported separators.", name))
                continue
            if name in names:
                issues.append(FDAArchiveIssue("DUPLICATE_ARCHIVE_PATH",
                                              "Archive contains duplicate member paths.", name))
                continue
            names.add(name)
            mode = info.external_attr >> 16
            if stat.S_ISLNK(mode):
                issues.append(FDAArchiveIssue("SYMLINK_MEMBER_REJECTED",
                                              "Symbolic-link archive members are not inspected.", name))
                continue
            if info.flag_bits & 0x1:
                issues.append(FDAArchiveIssue("ENCRYPTED_MEMBER_UNSUPPORTED",
                                              "Encrypted archive members cannot be inspected.", name))
                continue
            if info.file_size > max_member_bytes:
                issues.append(FDAArchiveIssue("MEMBER_SIZE_LIMIT_EXCEEDED",
                                              f"Member exceeds {max_member_bytes} byte limit.", name))
                continue
            total_size += info.file_size
            if total_size > max_total_uncompressed_bytes:
                issues.append(FDAArchiveIssue("ARCHIVE_EXPANSION_LIMIT_EXCEEDED",
                                              f"Uncompressed archive content exceeds {max_total_uncompressed_bytes} byte limit.", name))
                break
            try:
                data = archive.read(info)
            except (OSError, BadZipFile, RuntimeError) as exc:
                issues.append(FDAArchiveIssue("MEMBER_READ_FAILED", str(exc), name))
                continue
            digest = hashlib.sha256(data).hexdigest()
            lower_name = name.casefold()
            if lower_name.endswith(".zip"):
                artifact_type = "nested_archive"
                parse_status = "not_inspected"
            elif PurePosixPath(name).name.casefold() == "submissionunit.xml":
                artifact_type = "submissionunit_xml"
                parse_status = "pending"
            elif lower_name.endswith(".xml"):
                artifact_type = "other_xml"
                parse_status = "not_applicable"
            else:
                artifact_type = "document_or_other"
                parse_status = "not_applicable"
            members.append(FDAArchiveMember(name, len(data), digest, artifact_type, parse_status))

            if artifact_type != "submissionunit_xml":
                continue
            try:
                parser = etree.XMLParser(
                    resolve_entities=False, no_network=True, load_dtd=False,
                    recover=False, huge_tree=False,
                )
                root = etree.fromstring(data, parser)
                with tempfile.TemporaryDirectory(prefix="fda-sample-") as temp_dir:
                    temp_file = Path(temp_dir) / "submissionunit.xml"
                    temp_file.write_bytes(data)
                    message = parse_v4_message(
                        temp_file, implementation_guide_version="1.7"
                    )
                unit_nodes = [
                    node for node in root.iter()
                    if isinstance(node.tag, str) and _local(node) == "submissionUnit"
                ]
                component = None
                if unit_nodes:
                    component = next((
                        child for child in unit_nodes[0]
                        if isinstance(child.tag, str) and _local(child) == "componentOf1"
                    ), None)
                submission_nodes = [
                    child for child in component
                    if isinstance(child.tag, str) and _local(child) == "submission"
                ] if component is not None else []
                declarations = []
                for index, submission in enumerate(message.submission_unit.submissions):
                    xml_node = submission_nodes[index] if index < len(submission_nodes) else None
                    id_node = next((
                        child for child in xml_node
                        if isinstance(child.tag, str) and _local(child) == "id"
                    ), None) if xml_node is not None else None
                    identifiers = []
                    if id_node is not None:
                        item_nodes = [
                            child for child in id_node
                            if isinstance(child.tag, str) and _local(child) == "item"
                        ]
                        candidates = item_nodes or [id_node]
                        for candidate in candidates:
                            identifiers.append({
                                "root": candidate.get("root"),
                                "extension": candidate.get("extension"),
                            })
                    code_node = next((
                        child for child in xml_node
                        if isinstance(child.tag, str) and _local(child) == "code"
                    ), None) if xml_node is not None else None
                    unit_code_node = next((
                        child for child in unit_nodes[0]
                        if isinstance(child.tag, str) and _local(child) == "code"
                    ), None) if unit_nodes else None
                    declarations.append(FDASampleDeclaration(
                        declaration_index=index,
                        source_xpath=root.getroottree().getpath(xml_node) if xml_node is not None else "",
                        submission_unit_type_code=message.submission_unit.submission_unit_type,
                        submission_unit_type_code_system=unit_code_node.get("codeSystem") if unit_code_node is not None else None,
                        submission_type_code=submission.code,
                        submission_type_code_system=submission.code_system,
                        identifiers=tuple(identifiers),
                    ))
                messages.append(FDASampleMessage(
                    sample_id=_sample_id(name),
                    message_id=message.message_id,
                    sequence_number=message.submission_unit.sequence_number,
                    application_id=message.application_id,
                    archive_path=name,
                    xml_sha256=digest,
                    parse_status="parsed",
                    declarations=tuple(declarations),
                ))
            except (ValueError, etree.XMLSyntaxError, OSError) as exc:
                messages.append(FDASampleMessage(
                    sample_id=_sample_id(name),
                    message_id="",
                    sequence_number=None,
                    application_id="",
                    archive_path=name,
                    xml_sha256=digest,
                    parse_status="parse_error",
                ))
                issues.append(FDAArchiveIssue("MESSAGE_PARSE_FAILED", str(exc), name))

    return FDAArchiveInspection(
        path.name, archive_size, archive_hash,
        tuple(members), tuple(messages), tuple(issues),
    )
