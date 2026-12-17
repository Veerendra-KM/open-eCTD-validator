"""Read-only discovery of candidate ICH eCTD v4.0 submission-unit XML files."""
from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

from lxml import etree


@dataclass(frozen=True, slots=True)
class V4DiscoveryIssue:
    path: str
    code: str
    message: str


@dataclass(frozen=True, slots=True)
class V4DossierDiscovery:
    root: Path
    candidate_paths: tuple[Path, ...]
    inspected_xml_files: int
    skipped_non_message_xml: int
    issues: tuple[V4DiscoveryIssue, ...]
    scan_limit_reached: bool = False


def _secure_parser() -> etree.XMLParser:
    return etree.XMLParser(
        resolve_entities=False,
        no_network=True,
        load_dtd=False,
        recover=False,
        huge_tree=False,
    )


def _submission_unit_count(path: Path) -> tuple[int, str | None]:
    """Return Submission Unit count and a diagnostic for malformed XML."""
    try:
        root = etree.parse(str(path), _secure_parser()).getroot()
    except (OSError, etree.XMLSyntaxError) as exc:
        return 0, str(exc)

    return sum(
        1 for node in root.iter()
        if isinstance(node.tag, str) and etree.QName(node).localname == "submissionUnit"
    ), None


def discover_v4_message_paths(
    dossier_root: str | Path,
    *,
    max_xml_files: int = 25000,
) -> V4DossierDiscovery:
    """Find candidate message XML files without modifying the dossier.

    Discovery is intentionally schema-agnostic. It securely identifies XML
    files containing exactly one Submission Unit; callers must still validate
    every candidate against the operator-selected official schema package.
    Symlinked files/directories are excluded, and traversal never follows
    directory symlinks. The scan is bounded to avoid unintentional huge walks.
    """
    root = Path(dossier_root).expanduser().resolve()
    if not root.is_dir():
        raise ValueError(f"Dossier root is not an accessible directory: {root}")
    if max_xml_files < 1:
        raise ValueError("max_xml_files must be a positive integer.")

    candidates: list[Path] = []
    issues: list[V4DiscoveryIssue] = []
    inspected = 0
    skipped = 0
    limit_reached = False

    def _walk_error(error: OSError) -> None:
        issues.append(V4DiscoveryIssue(
            path=str(getattr(error, "filename", None) or root),
            code="DIRECTORY_SCAN_ERROR",
            message=str(error),
        ))

    for current, directories, filenames in os.walk(root, topdown=True, followlinks=False, onerror=_walk_error):
        current_path = Path(current)
        directories[:] = sorted(
            name for name in directories
            if not (current_path / name).is_symlink()
        )
        for filename in sorted(filenames):
            path = current_path / filename
            if path.suffix.lower() != ".xml":
                continue
            if path.is_symlink():
                skipped += 1
                issues.append(V4DiscoveryIssue(
                    path=str(path),
                    code="SYMLINK_XML_SKIPPED",
                    message="Symlinked XML files are excluded from dossier discovery.",
                ))
                continue
            if inspected >= max_xml_files:
                limit_reached = True
                break

            inspected += 1
            count, error = _submission_unit_count(path)
            if error is not None:
                issues.append(V4DiscoveryIssue(
                    path=str(path),
                    code="XML_PARSE_ERROR",
                    message=error,
                ))
            elif count == 0:
                skipped += 1
            elif count > 1:
                issues.append(V4DiscoveryIssue(
                    path=str(path),
                    code="MULTIPLE_SUBMISSION_UNITS",
                    message=f"Found {count} Submission Unit elements; automatic discovery requires exactly one.",
                ))
            else:
                candidates.append(path.resolve())

        if limit_reached:
            issues.append(V4DiscoveryIssue(
                path=str(root),
                code="SCAN_LIMIT_REACHED",
                message=f"Stopped after inspecting {max_xml_files} XML files. Increase the explicit scan limit to continue.",
            ))
            break

    return V4DossierDiscovery(
        root=root,
        candidate_paths=tuple(sorted(candidates, key=lambda item: item.as_posix().casefold())),
        inspected_xml_files=inspected,
        skipped_non_message_xml=skipped,
        issues=tuple(issues),
        scan_limit_reached=limit_reached,
    )
