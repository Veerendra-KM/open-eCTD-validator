"""Scoped FDA US-eCTD4-556 grouped-submission primary-file pre-check."""
from __future__ import annotations

import re
from pathlib import Path

from lxml import etree

from ..models import Finding
from ..rule_engine import RuleHandlerOutcome

_IDENTIFYING_FILE = re.compile(
    r"(?:cover[ _-]?letter|356h|1571|2253|application[ _-]?form)",
    re.IGNORECASE,
)


def _local(node: etree._Element) -> str:
    return etree.QName(node).localname


def _children(node: etree._Element, name: str) -> list[etree._Element]:
    return [
        child for child in node
        if isinstance(child.tag, str) and _local(child) == name
    ]


def _first(node: etree._Element, name: str) -> etree._Element | None:
    values = _children(node, name)
    return values[0] if values else None


def _descendants(node: etree._Element, name: str) -> list[etree._Element]:
    return [
        child for child in node.iter()
        if child is not node and isinstance(child.tag, str) and _local(child) == name
    ]


def _identifier_values(node: etree._Element | None) -> tuple[str, ...]:
    if node is None:
        return ()
    items = _children(node, "item")
    values = items or [node]
    return tuple(
        value for item in values
        if (value := (item.get("root") or "").strip())
    )


def _document_record(document: etree._Element) -> tuple[str | None, str | None, str | None]:
    identifier = _first(document, "id")
    ids = _identifier_values(identifier)
    title_node = _first(document, "title")
    title = (
        (title_node.get("value") or "".join(title_node.itertext())).strip()
        if title_node is not None else ""
    )
    text_node = _first(document, "text")
    reference = _first(text_node, "reference") if text_node is not None else None
    path = (reference.get("value") or "").strip() if reference is not None else ""
    return (ids[0] if len(ids) == 1 else None, title or None, path or None)


def _sequence_messages(root: Path) -> list[Path]:
    if not root.is_dir():
        return []
    folders = sorted(
        (
            item for item in root.iterdir()
            if item.is_dir() and not item.is_symlink() and item.name.isdigit()
        ),
        key=lambda item: int(item.name),
    )
    if not folders and root.name.isdigit():
        folders = [root]
    return [
        folder / "submissionunit.xml"
        for folder in folders
        if (folder / "submissionunit.xml").is_file()
        and not (folder / "submissionunit.xml").is_symlink()
    ]


def _safe_package_file(sequence_root: Path, relative: str) -> Path | None:
    candidate = Path(relative)
    if candidate.is_absolute() or any(part == ".." for part in candidate.parts):
        return None
    current = sequence_root
    for part in candidate.parts:
        if part in {"", "."}:
            continue
        current = current / part
        if current.is_symlink():
            return None
    try:
        resolved = current.resolve(strict=True)
        resolved.relative_to(sequence_root.resolve())
    except (OSError, ValueError):
        return None
    return resolved if resolved.is_file() else None


def validate_fda_v4_criterion_556(
    submission_root: str | Path,
) -> list[Finding] | RuleHandlerOutcome:
    """Check grouped messages for a referenced cover letter or FDA form.

    This intentionally remains partial: only files identified by their
    document title or package filename can be recognized as cover letters or
    FDA forms. Opaque names and missing metadata are not guessed.
    """
    root = Path(submission_root).expanduser().resolve()
    messages = _sequence_messages(root)
    if not messages:
        return RuleHandlerOutcome(
            "not_evaluable",
            detail="No regular submissionunit.xml was found in a numeric sequence folder.",
        )

    findings: list[Finding] = []
    evaluated = 0
    unevaluable: list[str] = []
    for message_file in messages:
        try:
            parser = etree.XMLParser(
                resolve_entities=False, no_network=True, load_dtd=False,
                recover=False, huge_tree=False,
            )
            document = etree.parse(str(message_file), parser)
        except (OSError, etree.XMLSyntaxError) as exc:
            unevaluable.append(f"{message_file.name}: XML could not be parsed ({exc}).")
            continue

        units = _descendants(document.getroot(), "submissionUnit")
        if len(units) != 1:
            unevaluable.append(f"{message_file.name}: expected exactly one submissionUnit.")
            continue
        unit = units[0]
        component_of1 = _first(unit, "componentOf1")
        submissions = _children(component_of1, "submission") if component_of1 is not None else []
        if len(submissions) <= 1:
            # US-eCTD4-556 applies only to grouped submissions.
            continue

        submission_ids: set[str] = set()
        for submission in submissions:
            submission_ids.update(_identifier_values(_first(submission, "id")))
        if len(submission_ids) < 2:
            unevaluable.append(
                f"{message_file.name}: grouped submission identifiers could not be resolved."
            )
            continue

        applications = _descendants(unit, "application")
        applications_with_documents = [
            app for app in applications if _descendants(app, "document")
        ]
        if len(applications_with_documents) != 1:
            unevaluable.append(
                f"{message_file.name}: could not identify exactly one primary application "
                "element containing the grouped submission documents."
            )
            continue

        primary_application = applications_with_documents[0]
        records = [
            _document_record(item)
            for item in _descendants(primary_application, "document")
        ]
        document_ids = {record[0] for record in records if record[0]}
        referenced_ids: set[str] = set()
        for context in _descendants(unit, "contextOfUse"):
            derived = _first(context, "derivedFrom")
            document_reference = (
                _first(derived, "documentReference") if derived is not None else None
            )
            reference_ids = _identifier_values(
                _first(document_reference, "id") if document_reference is not None else None
            )
            if reference_ids and reference_ids[0] in document_ids:
                referenced_ids.add(reference_ids[0])

        referenced_records = [
            record for record in records
            if record[0] in referenced_ids
        ]
        if not referenced_records:
            evaluated += 1
            findings.append(Finding(
                rule_id="US-eCTD4-556",
                severity="ERROR",
                message=(
                    "Grouped submission has no document referenced from the primary "
                    "application that can identify the primary application."
                ),
                path=message_file.relative_to(root).as_posix(),
                recommendation=(
                    "Include and reference a primary-application identifying file, "
                    "such as the applicable FDA form or cover letter, in the grouped "
                    "submission's primary application."
                ),
                category="FDA eCTD v4.0 grouped-submission validation",
                source=(
                    "FDA Specifications for eCTD v4.0 Validation Criteria v1.7, "
                    "US-eCTD4-556; FDA Module 1 Implementation Guide v1.9, Sections "
                    "4.1 and 8.3."
                ),
                technical_detail=(
                    f"grouped_submission_count={len(submissions)}; "
                    f"primary_application_document_count={len(records)}"
                ),
            ))
            continue

        identified = [
            record for record in referenced_records
            if _IDENTIFYING_FILE.search(" ".join(value or "" for value in record[1:]))
        ]
        if not identified:
            unevaluable.append(
                f"{message_file.name}: referenced primary-application documents exist, "
                "but their titles and filenames do not identify a cover letter or FDA form."
            )
            continue

        valid_identifying_files = [
            _safe_package_file(message_file.parent, path)
            for _doc_id, _title, path in identified
            if path
        ]
        if not any(valid_identifying_files):
            unevaluable.append(
                f"{message_file.name}: a cover letter or FDA form is indicated in metadata, "
                "but no safe package-local file could be verified."
            )
            continue
        evaluated += 1

    if unevaluable:
        detail = " ".join(unevaluable[:10])
        if len(unevaluable) > 10:
            detail += f" Additional unevaluable messages: {len(unevaluable) - 10}."
        return RuleHandlerOutcome("not_evaluable", findings=tuple(findings), detail=detail)
    if evaluated == 0:
        return RuleHandlerOutcome(
            "not_evaluable",
            detail="No grouped submission was found in the selected package; US-eCTD4-556 is not applicable.",
        )
    return findings
