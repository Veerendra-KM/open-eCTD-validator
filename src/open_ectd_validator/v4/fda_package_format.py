"""FDA US-eCTD4-525 package-format recognition pre-check.

This check recognizes the supported eCTD v3.2.2 sequence index and v4.0
Submission Unit message shapes. It does not validate DTD/XSD conformance,
regional content, package completeness, or FDA acceptance.
"""
from __future__ import annotations

from pathlib import Path

from lxml import etree

from ..models import Finding
from ..rule_engine import RuleHandlerOutcome

_PARSER = etree.XMLParser(
    resolve_entities=False, no_network=True, load_dtd=False,
    recover=False, huge_tree=False,
)


def _numeric_sequence_folders(root: Path) -> list[Path]:
    folders = sorted(
        (
            child for child in root.iterdir()
            if child.is_dir() and not child.is_symlink()
            and child.name.isascii() and child.name.isdigit()
        ),
        key=lambda item: int(item.name),
    )
    if not folders and root.name.isascii() and root.name.isdigit():
        return [root]
    return folders


def _recognize_index(path: Path) -> bool:
    document = etree.parse(str(path), _PARSER)
    return etree.QName(document.getroot()).localname.casefold() == "ectd"


def _recognize_submission_unit(path: Path) -> bool:
    document = etree.parse(str(path), _PARSER)
    root = document.getroot()
    if etree.QName(root).localname.casefold() != "controlactprocess":
        return False
    return any(
        isinstance(node.tag, str)
        and etree.QName(node).localname.casefold() == "submissionunit"
        for node in root.iter()
    )


def validate_fda_v4_criterion_525(submission_root: str | Path):
    """Recognize supported eCTD package backbones without guessing malformed XML."""
    root = Path(submission_root).expanduser().resolve()
    if not root.is_dir():
        return RuleHandlerOutcome(
            "not_evaluable",
            detail="The selected submission root is not an accessible directory.",
        )

    try:
        sequences = _numeric_sequence_folders(root)
        candidates: list[tuple[Path, str]] = []
        unsafe: list[Path] = []
        for sequence in sequences:
            for filename, version in (
                ("index.xml", "3.2.2"),
                ("submissionunit.xml", "4.0"),
            ):
                candidate = sequence / filename
                if candidate.is_symlink():
                    unsafe.append(candidate)
                elif candidate.is_file():
                    candidates.append((candidate, version))
    except OSError as exc:
        return RuleHandlerOutcome(
            "not_evaluable",
            detail=f"The submission structure could not be enumerated: {type(exc).__name__}: {exc}",
        )

    if unsafe:
        return RuleHandlerOutcome(
            "not_evaluable",
            detail="A candidate eCTD backbone is a symbolic link and was not followed: "
            + ", ".join(str(path.relative_to(root)) for path in unsafe),
        )

    if not candidates:
        return [
            Finding(
                rule_id="US-eCTD4-525",
                severity="ERROR",
                message="No recognizable eCTD v3.2.2 index.xml or eCTD v4.0 submissionunit.xml was found in a numeric sequence folder.",
                path=".",
                recommendation="Resubmit using a supported eCTD structure with the applicable sequence index.xml (v3.2.2) or submissionunit.xml (v4.0).",
                category="FDA submission package format",
                source="FDA Specifications for eCTD v4.0 Validation Criteria v1.7, US-eCTD4-525",
            )
        ]

    recognized: list[tuple[Path, str]] = []
    unrecognized: list[Path] = []
    malformed: list[tuple[Path, str]] = []
    for path, version in candidates:
        try:
            valid = _recognize_index(path) if version == "3.2.2" else _recognize_submission_unit(path)
        except (OSError, etree.XMLSyntaxError, ValueError) as exc:
            malformed.append((path, str(exc)))
            continue
        if valid:
            recognized.append((path, version))
        else:
            unrecognized.append(path)

    if malformed:
        return RuleHandlerOutcome(
            "not_evaluable",
            detail="Candidate eCTD backbone XML is malformed or unreadable; it was not misclassified as a non-eCTD submission: "
            + "; ".join(f"{path.relative_to(root)}: {error}" for path, error in malformed),
        )
    if unrecognized:
        return RuleHandlerOutcome(
            "not_evaluable",
            detail="Candidate backbone filename(s) exist, but their XML root/message structure is not recognizable as eCTD: "
            + ", ".join(str(path.relative_to(root)) for path in unrecognized),
        )
    if not recognized:
        return RuleHandlerOutcome(
            "not_evaluable",
            detail="No candidate backbone could be positively identified as a supported eCTD format.",
        )

    versions = sorted({version for _, version in recognized})
    return RuleHandlerOutcome(
        "not_applicable",
        detail="Recognized eCTD backbone(s): "
        + ", ".join(f"{path.relative_to(root)} (v{version})" for path, version in recognized)
        + ". This is format recognition only; schema, regional and content validation remain separate.",
    )
