"""Validation engine for local eCTD package inspection.

Only explicitly implemented checks are reported. Passing these checks is not
confirmation of regulatory or full eCTD compliance.
"""

import hashlib
import re
from dataclasses import replace
from pathlib import Path
from uuid import UUID
from urllib.parse import unquote, urlsplit

from lxml import etree

from .models import Finding
from .profiles import load_profile
from .rule_engine import RuleHandlerOutcome, execute_profile
from .scanner import scan_submission
from .v3_validation import validate_v3_package
from .v4.fda_cv_validation import validate_us_ectd4_502, validate_us_ectd4_508
from .v4.fda_activity_history import load_admitted_fda_activity_projection
from .v4.fda_activity_rules import (
    evaluate_fda_v4_criterion_560,
    evaluate_fda_v4_criterion_561,
    evaluate_fda_v4_criterion_563,
    evaluate_fda_forward_compatibility_legacy_alias,
)
from .v4.fda_pdf_security import validate_fda_v4_criterion_531
from .v4.fda_study_data import (
    validate_fda_v4_criterion_554,
    validate_fda_v4_criterion_555,
    validate_fda_v4_criterion_519,
    validate_fda_v4_criterion_516,
    validate_fda_v4_criterion_517,
    validate_fda_v4_criterion_518,
)
from .v4.fda_grouped_submission import validate_fda_v4_criterion_556
from .v4.fda_fillable_form import validate_fda_v4_criterion_526
from .v4.fda_package_format import validate_fda_v4_criterion_525
from .v4.fda_promotional import validate_fda_v4_criterion_520, validate_fda_v4_criterion_521, validate_fda_v4_criterion_522, validate_fda_v4_criterion_523
from .v4.fda_pdf_checks import (
    validate_fda_v4_criterion_533,
    validate_fda_v4_criterion_534,
    validate_fda_v4_criterion_535,
    validate_fda_v4_criterion_536,
    validate_fda_v4_criterion_537,
    validate_fda_v4_criterion_538,
    validate_fda_v4_criterion_539,
    validate_fda_v4_criterion_540,
    validate_fda_v4_criterion_541,
    validate_fda_v4_criterion_542,
    validate_fda_v4_criterion_543,
    validate_fda_v4_criterion_544,
    validate_fda_v4_criterion_545,
    validate_fda_v4_criterion_546,
    validate_fda_v4_criterion_547,
    validate_fda_v4_criterion_548,
    validate_fda_v4_criterion_549,
    validate_fda_v4_criterion_551,
    validate_fda_v4_criterion_550,
    validate_fda_v4_criterion_552,
    validate_fda_v4_criterion_553,
)

from .v4.package_validation import validate_pmda_jp_v4_package

SEQUENCE_NAME = re.compile(r"^\d{4}$")
MD5_TOKEN = re.compile(r"(?i)(?<![0-9a-f])[0-9a-f]{32}(?![0-9a-f])")
XML_INTEGER = re.compile(r"^[+-]?[0-9]+$")


def _parse_xml_integer(value: str) -> int:
    """Parse the XML Schema integer lexical form without Python-only syntax."""
    normalized = value.strip()
    if not XML_INTEGER.fullmatch(normalized):
        raise ValueError(f"Not an XML Schema integer lexical value: {value!r}")
    return int(normalized)


def _relative_path(path: Path, root: Path) -> str:
    try:
        return str(path.resolve().relative_to(root.resolve()))
    except ValueError:
        return str(path)


def _safe_xml_parser() -> etree.XMLParser:
    return etree.XMLParser(
        resolve_entities=False,
        no_network=True,
        load_dtd=False,
        recover=False,
        huge_tree=False,
    )


def validate_xml_file(path: str | Path, submission_root: str | Path) -> list[Finding]:
    """Check whether one XML file is well-formed."""
    xml_path = Path(path)
    root = Path(submission_root).resolve()
    relative_path = _relative_path(xml_path, root)

    try:
        etree.parse(str(xml_path), _safe_xml_parser())
    except (etree.XMLSyntaxError, OSError) as exc:
        return [
            Finding(
                rule_id="XML-WF-001",
                severity="ERROR",
                message=f"XML is not well-formed or could not be read: {exc}",
                path=relative_path,
                recommendation="Check the XML syntax, encoding, and file accessibility.",
                line=getattr(exc, "position", (None, None))[0],
                column=getattr(exc, "position", (None, None))[1],
                category="XML syntax",
                source="lxml XML parser",
                technical_detail=str(exc),
            )
        ]
    return []


def validate_xml_against_xsd(
    xml_path: str | Path,
    xsd_path: str | Path,
    submission_root: str | Path,
) -> list[Finding]:
    """Validate one explicitly selected XML document against a local XSD."""
    xml_file = Path(xml_path)
    schema_file = Path(xsd_path)
    root = Path(submission_root).resolve()
    relative_path = _relative_path(xml_file, root)

    try:
        xml_file.resolve().relative_to(root)
    except ValueError:
        return [
            Finding(
                rule_id="XSD-003",
                severity="ERROR",
                message="The XML selected for schema validation is outside the submission folder.",
                path=str(xml_file),
                recommendation="Select an XML document inside the chosen submission package.",
            )
        ]

    try:
        schema_doc = etree.parse(str(schema_file), _safe_xml_parser())
        schema = etree.XMLSchema(schema_doc)
    except (etree.XMLSyntaxError, etree.XMLSchemaParseError, OSError) as exc:
        return [
            Finding(
                rule_id="XSD-001",
                severity="ERROR",
                message=f"The selected XSD could not be loaded: {exc}",
                path=str(schema_file),
                recommendation="Check that the schema is valid and that its local imports/includes are available.",
            )
        ]

    try:
        document = etree.parse(str(xml_file), _safe_xml_parser())
    except (etree.XMLSyntaxError, OSError) as exc:
        return [
            Finding(
                rule_id="XML-WF-001",
                severity="ERROR",
                message=f"XML is not well-formed or could not be read: {exc}",
                path=relative_path,
                recommendation="Correct the XML syntax before running schema validation.",
            )
        ]

    if schema.validate(document):
        return []

    return [
        Finding(
            rule_id="XSD-002",
            severity="ERROR",
            message=entry.message,
            path=relative_path,
            recommendation="Compare the XML element, attribute, and value with the selected XSD.",
            line=entry.line or None,
            column=entry.column or None,
            category="XSD validation",
            source="Selected local XSD",
            technical_detail=f"domain={entry.domain_name}; type={entry.type_name}; level={entry.level_name}",
        )
        for entry in schema.error_log
    ]


def _check_leaf_references(index_file: Path, submission_root: Path) -> list[Finding]:
    """Check sequence-local leaf references and declared file checksums."""
    findings: list[Finding] = []
    sequence_root = index_file.parent.resolve()
    xlink_href = "{http://www.w3.org/1999/xlink}href"

    try:
        document = etree.parse(str(index_file), _safe_xml_parser())
    except (etree.XMLSyntaxError, OSError):
        return findings

    for leaf in document.xpath("//*[local-name()='leaf']"):
        href = leaf.get(xlink_href) or leaf.get("href")
        if not href:
            continue

        parsed = urlsplit(href)
        if parsed.scheme or parsed.netloc or href.startswith("//"):
            findings.append(Finding(
                rule_id="REF-003", severity="ERROR",
                message=f"Leaf reference is not a package-relative path: {href}",
                path=_relative_path(index_file, submission_root),
                recommendation="Use a package-relative href for the document in this sequence.",
                category="eCTD leaf reference",
            ))
            continue

        raw_path = unquote(parsed.path).replace("\\", "/")
        if not raw_path:
            continue

        candidate = sequence_root / Path(raw_path)
        target = candidate.resolve()
        try:
            target.relative_to(sequence_root)
            # Symlinks are not accepted as package references, even when
            # their destination happens to remain inside the sequence.
            current = sequence_root
            symlink_component = False
            for part in Path(raw_path).parts:
                current = current / part
                if current.is_symlink():
                    symlink_component = True
                    break
            if symlink_component:
                raise ValueError("Leaf reference traverses a symbolic link.")
        except ValueError:
            findings.append(Finding(
                rule_id="REF-002", severity="ERROR",
                message=f"Leaf reference escapes its sequence folder or traverses a symbolic link: {href}",
                path=_relative_path(index_file, submission_root),
                recommendation="Keep the referenced file within the current sequence folder and avoid symbolic links.",
                category="eCTD leaf reference",
            ))
            continue

        if not target.is_file():
            findings.append(Finding(
                rule_id="REF-001", severity="ERROR",
                message=f"Referenced leaf file does not exist: {href}",
                path=_relative_path(index_file, submission_root),
                recommendation="Restore the referenced file or correct the leaf href.",
                category="eCTD leaf reference",
            ))
            continue

        checksum = (leaf.get("checksum") or "").strip()
        checksum_type = (leaf.get("checksum-type") or "").strip().upper()
        if not checksum or not checksum_type:
            findings.append(Finding(
                rule_id="CHK-001", severity="WARNING",
                message=f"Leaf does not contain both checksum and checksum-type attributes: {href}",
                path=_relative_path(index_file, submission_root),
                recommendation="Confirm the applicable eCTD version and regional specification, then include the required file-integrity metadata.",
                category="eCTD file integrity",
            ))
            continue
        if checksum_type != "MD5":
            findings.append(Finding(
                rule_id="CHK-002", severity="WARNING",
                message=f"Checksum algorithm {checksum_type!r} is not supported by this v3.2.2 checksum verifier.",
                path=_relative_path(index_file, submission_root),
                recommendation="Verify the checksum algorithm against the governing specification. This verifier currently computes MD5 only.",
                category="eCTD file integrity",
                technical_detail=f"href={href}; checksum_type={checksum_type}",
            ))
            continue
        if not re.fullmatch(r"[0-9a-fA-F]{32}", checksum):
            findings.append(Finding(
                rule_id="CHK-003", severity="ERROR",
                message=f"Leaf contains a malformed MD5 checksum: {href}",
                path=_relative_path(index_file, submission_root),
                recommendation="Provide a 32-character hexadecimal MD5 digest for the referenced file.",
                category="eCTD file integrity",
            ))
            continue
        actual = hashlib.md5(target.read_bytes()).hexdigest()
        if actual != checksum.lower():
            findings.append(Finding(
                rule_id="CHK-004", severity="ERROR",
                message=f"Leaf file checksum does not match the referenced file: {href}",
                path=_relative_path(index_file, submission_root),
                recommendation="Restore the intended document or regenerate its checksum using the applicable publishing workflow.",
                category="eCTD file integrity",
                source="ICH eCTD v3.2.2 leaf checksum",
                technical_detail=f"expected_md5={checksum.lower()}; actual_md5={actual}",
            ))

    return findings


def _check_duplicate_leaf_ids(index_file: Path, submission_root: Path) -> list[Finding]:
    """Report duplicate non-empty leaf IDs within one sequence index."""
    try:
        document = etree.parse(str(index_file), _safe_xml_parser())
    except (etree.XMLSyntaxError, OSError):
        return []

    seen: set[str] = set()
    duplicates: set[str] = set()
    for leaf in document.xpath("//*[local-name()='leaf']"):
        leaf_id = leaf.get("ID") or leaf.get("id")
        if not leaf_id:
            continue
        if leaf_id in seen:
            duplicates.add(leaf_id)
        seen.add(leaf_id)

    return [
        Finding(
            rule_id="LIFE-001",
            severity="ERROR",
            message=f"Duplicate leaf identifier found in this sequence: {leaf_id}",
            path=_relative_path(index_file, submission_root),
            recommendation="Ensure each leaf ID is unique within the sequence index.",
        )
        for leaf_id in sorted(duplicates)
    ]


def _check_sequence_checksum(sequence_dir: Path, submission_root: Path) -> list[Finding]:
    """Verify index-md5.txt against index.xml when a checksum file is present.

    The file must contain exactly one unambiguous 32-character hexadecimal
    MD5 token. Other formats are reported for manual review rather than guessed.
    """
    index_file = sequence_dir / "index.xml"
    checksum_file = sequence_dir / "index-md5.txt"
    rel_checksum = _relative_path(checksum_file, submission_root)

    if not checksum_file.is_file():
        return [
            Finding(
                rule_id="MD5-000",
                severity="WARNING",
                message="No index-md5.txt was found; the sequence index checksum could not be verified.",
                path=_relative_path(sequence_dir, submission_root),
                recommendation="If the applicable submission specification requires this file, include it and verify the expected format.",
            )
        ]

    if not index_file.is_file():
        return [
            Finding(
                rule_id="MD5-001",
                severity="ERROR",
                message="index-md5.txt exists but index.xml is missing.",
                path=rel_checksum,
                recommendation="Restore the matching index.xml or review the sequence package.",
            )
        ]

    try:
        checksum_text = checksum_file.read_text(encoding="ascii")
    except (OSError, UnicodeError) as exc:
        return [
            Finding(
                rule_id="MD5-002",
                severity="ERROR",
                message=f"Checksum file could not be read as ASCII: {exc}",
                path=rel_checksum,
                recommendation="Check the checksum file encoding and contents.",
            )
        ]

    tokens = MD5_TOKEN.findall(checksum_text)
    if len(tokens) != 1:
        return [
            Finding(
                rule_id="MD5-002",
                severity="WARNING",
                message="Checksum file does not contain exactly one recognizable MD5 value; it was not interpreted.",
                path=rel_checksum,
                recommendation="Review the checksum file format against the applicable technical specification.",
            )
        ]

    actual = hashlib.md5(index_file.read_bytes()).hexdigest()
    expected = tokens[0].lower()
    if actual != expected:
        return [
            Finding(
                rule_id="MD5-003",
                severity="ERROR",
                message="The index.xml MD5 checksum does not match index-md5.txt.",
                path=rel_checksum,
                recommendation="Regenerate the checksum using the required submission workflow and recheck index.xml integrity.",
            )
        ]

    return []



def _check_unreferenced_module_files(
    sequence_dir: Path,
    submission_root: Path,
) -> list[Finding]:
    """Report unreferenced files in CTD module folders as informational candidates."""
    import os

    index_file = sequence_dir / "index.xml"
    try:
        document = etree.parse(str(index_file), _safe_xml_parser())
    except (etree.XMLSyntaxError, OSError):
        return []
    referenced: set[Path] = set()
    for leaf in document.xpath("//*[local-name()='leaf']"):
        href = leaf.get("{http://www.w3.org/1999/xlink}href") or leaf.get("href")
        if not href:
            continue
        parsed = urlsplit(href)
        if parsed.scheme or parsed.netloc:
            continue
        target = (sequence_dir / unquote(parsed.path)).resolve()
        try:
            target.relative_to(sequence_dir.resolve())
        except ValueError:
            continue
        referenced.add(target)

    findings: list[Finding] = []
    module_roots = [
        child for child in sequence_dir.iterdir()
        if child.is_dir() and not child.is_symlink()
        and child.name.casefold() in {"m1", "m2", "m3", "m4", "m5"}
    ]
    for module_root in module_roots:
        for current, directories, filenames in os.walk(module_root, followlinks=False):
            current_path = Path(current)
            directories[:] = [
                name for name in directories
                if not (current_path / name).is_symlink()
            ]
            for filename in filenames:
                candidate = current_path / filename
                if candidate.is_symlink() or filename.startswith("."):
                    continue
                resolved = candidate.resolve()
                if resolved in referenced or not candidate.is_file():
                    continue
                findings.append(Finding(
                    rule_id="SEQ-004", severity="INFO",
                    message="A file in a CTD module folder is not referenced by a leaf in this sequence index.",
                    path=_relative_path(candidate, submission_root),
                    recommendation="Confirm whether this is an intentionally unreferenced support file or whether a leaf reference is missing. This is an informational orphan candidate, not an automatic validation failure.",
                    category="Sequence package integrity",
                    source="Open eCTD Validator independent package inventory",
                    technical_detail=f"sequence={sequence_dir.name}; module={module_root.name}",
                ))
    return findings


def _check_sequence_structure(root: Path, directories: tuple[Path, ...]) -> list[Finding]:
    """Inspect immediate child folders that use four-digit sequence names."""
    findings: list[Finding] = []
    # Enumerate the selected root directly. This is intentionally independent
    # of the recursive inventory so empty sequence folders are not missed by
    # scanners or filesystems that optimize empty-directory traversal.
    try:
        candidates = tuple(root.iterdir())
    except OSError as exc:
        return [
            Finding(
                rule_id="SEQ-003",
                severity="WARNING",
                message=f"Could not inspect the submission root for sequence folders: {exc}",
                path=".",
                recommendation="Check folder permissions and retry the inspection.",
            )
        ]

    sequence_dirs = sorted(
        (
            path for path in candidates
            if path.is_dir() and not path.is_symlink()
            and SEQUENCE_NAME.fullmatch(path.name)
        ),
        key=lambda path: int(path.name),
    )

    if not sequence_dirs:
        return [
            Finding(
                rule_id="SEQ-000",
                severity="INFO",
                message="No four-digit sequence folders were detected directly under the selected root.",
                path=".",
                recommendation="Confirm that the selected folder is the sequence-package root and that its structure matches the intended eCTD version.",
            )
        ]

    numbers = [int(path.name) for path in sequence_dirs]
    for sequence_dir in sequence_dirs:
        index_file = sequence_dir / "index.xml"
        if not index_file.is_file():
            findings.append(
                Finding(
                    rule_id="SEQ-001",
                    severity="ERROR",
                    message=f"Sequence folder {sequence_dir.name} does not contain index.xml.",
                    path=_relative_path(sequence_dir, root),
                    recommendation="Check the sequence folder and restore its index.xml if required.",
                )
            )
        findings.extend(_check_sequence_checksum(sequence_dir, root))
        if index_file.is_file():
            findings.extend(_check_duplicate_leaf_ids(index_file, root))
            findings.extend(_check_unreferenced_module_files(sequence_dir, root))

    for previous, current in zip(numbers, numbers[1:]):
        if current - previous > 1:
            findings.append(
                Finding(
                    rule_id="SEQ-002",
                    severity="INFO",
                    message=f"Sequence numbering has a gap between {previous:04d} and {current:04d}.",
                    path=".",
                    recommendation="Confirm whether omitted sequence numbers are expected for this submission package.",
                )
            )

    return findings


def _check_local_dtd_dependencies(dtd_file: Path, package_root: Path,
                                  visited: set[Path] | None = None) -> None:
    """Reject network or out-of-package external DTD modules before libxml loads them."""
    visited = visited or set()
    resolved = dtd_file.resolve()
    if resolved in visited:
        return
    visited.add(resolved)
    try:
        source = resolved.read_text(encoding="latin-1")
        source = re.sub(r"<!--.*?-->", "", source, flags=re.DOTALL)
    except OSError as exc:
        raise etree.DTDParseError(f"Could not read local DTD dependency {resolved}: {exc}") from exc

    pattern = re.compile(
        r"""\bSYSTEM\s+["']([^"']+)["']|\bPUBLIC\s+["'][^"']*["']\s+["']([^"']+)["']""",
        re.IGNORECASE,
    )
    for match in pattern.finditer(source):
        system_id = match.group(1) or match.group(2)
        parsed = urlsplit(system_id)
        if parsed.scheme or parsed.netloc or system_id.startswith("//"):
            raise etree.DTDParseError(
                f"Network DTD dependency is not permitted: {system_id}"
            )
        dependency = (resolved.parent / unquote(parsed.path)).resolve()
        try:
            dependency.relative_to(package_root.resolve())
        except ValueError as exc:
            raise etree.DTDParseError(
                f"DTD dependency escapes the selected local package: {system_id}"
            ) from exc
        if not dependency.is_file():
            raise etree.DTDParseError(
                f"Required local DTD dependency is missing: {system_id}"
            )
        _check_local_dtd_dependencies(dependency, package_root, visited)


def _load_local_dtd(dtd_path: str | Path) -> etree.DTD:
    """Load a DTD with network access disabled and relative local modules enabled."""
    schema_file = Path(dtd_path).expanduser().resolve()
    _check_local_dtd_dependencies(schema_file, schema_file.parent)
    doctype_url = schema_file.as_uri().replace("&", "&amp;").replace('"', "%22")
    wrapper = f'<!DOCTYPE __dtd_probe__ SYSTEM "{doctype_url}"><__dtd_probe__/>'.encode("utf-8")
    parser = etree.XMLParser(
        load_dtd=True, resolve_entities=False, no_network=True,
        recover=False, huge_tree=False,
    )
    document = etree.fromstring(wrapper, parser)
    network_errors = [
        entry.message for entry in parser.error_log
        if "network" in entry.message.lower()
    ]
    if network_errors:
        raise etree.DTDParseError("; ".join(network_errors))
    dtd = document.getroottree().docinfo.externalDTD
    if dtd is None:
        raise etree.DTDParseError("The selected local DTD did not load.")
    return dtd


def validate_xml_against_dtd(
    xml_path: str | Path,
    dtd_path: str | Path,
    submission_root: str | Path,
) -> list[Finding]:
    """Validate one local XML document against a user-selected local DTD.

    DTD modules must remain beside the selected DTD at their relative paths.
    Network access and entity expansion are disabled for the XML instance.
    """
    xml_file = Path(xml_path)
    schema_file = Path(dtd_path)
    root = Path(submission_root).resolve()
    relative_path = _relative_path(xml_file, root)

    try:
        xml_file.resolve().relative_to(root)
    except ValueError:
        return [Finding(
            rule_id="DTD-003", severity="ERROR",
            message="The XML selected for DTD validation is outside the submission folder.",
            path=str(xml_file),
            recommendation="Select an XML document inside the chosen submission package.",
        )]

    if not schema_file.is_file():
        return [Finding(
            rule_id="DTD-001", severity="ERROR",
            message="The selected DTD file does not exist.",
            path=str(schema_file),
            recommendation="Select the official local DTD for the intended XML document and retain its companion modules.",
        )]

    try:
        dtd = _load_local_dtd(schema_file)
    except (etree.DTDParseError, etree.XMLSyntaxError, OSError) as exc:
        return [Finding(
            rule_id="DTD-001", severity="ERROR",
            message=f"The selected DTD could not be loaded: {exc}",
            path=str(schema_file),
            recommendation="Check the DTD syntax and ensure all required companion modules are present at their expected relative paths.",
        )]

    try:
        document = etree.parse(str(xml_file), _safe_xml_parser())
    except (etree.XMLSyntaxError, OSError) as exc:
        return [Finding(
            rule_id="XML-WF-001", severity="ERROR",
            message=f"XML is not well-formed or could not be read: {exc}",
            path=relative_path,
            recommendation="Correct the XML syntax before DTD validation.",
        )]

    if dtd.validate(document):
        return []

    return [
        Finding(
            rule_id="DTD-002", severity="ERROR",
            message=entry.message,
            path=relative_path,
            recommendation="Compare the XML document with the selected DTD version and verify all companion DTD modules.",
            line=entry.line or None,
            column=entry.column or None,
            category="DTD validation",
            source="Selected local DTD",
            technical_detail=f"domain={entry.domain_name}; type={entry.type_name}; level={entry.level_name}",
        )
        for entry in dtd.error_log
    ]


def validate_v3_index_dtd(
    submission_root: str | Path,
    dtd_path: str | Path,
) -> list[Finding]:
    """Validate every detected v3.2.2 sequence index.xml against a local ICH DTD.

    The DTD and any companion modules must be supplied locally. The official
    ICH DTD MD5 is reported as a separate provenance check; a mismatch does
    not prevent validation because repackaging or a different DTD revision
    may be intentional and must be assessed by the operator.
    """
    root = Path(submission_root).resolve()
    schema_file = Path(dtd_path).expanduser().resolve()
    if not root.is_dir():
        raise NotADirectoryError(str(root))
    findings: list[Finding] = []
    try:
        sequences = sorted(
            (item for item in root.iterdir()
             if item.is_dir() and not item.is_symlink()
             and SEQUENCE_NAME.fullmatch(item.name)),
            key=lambda item: int(item.name),
        )
    except OSError as exc:
        return [Finding(
            rule_id="V3-DTD-001", severity="WARNING",
            message=f"Could not enumerate sequence folders for DTD validation: {exc}",
            path=".", recommendation="Check package folder permissions and retry.",
        )]

    if not schema_file.is_file():
        return [Finding(
            rule_id="V3-DTD-001", severity="ERROR",
            message="The selected ICH v3.2.2 DTD file does not exist.",
            path=str(schema_file),
            recommendation="Select the official ICH eCTD v3.2.2 DTD from a trusted local package.",
        )]

    digest = hashlib.md5(schema_file.read_bytes()).hexdigest()
    official_digest = "1d6f631cc6b6357f0f4fe378e5f79a27"
    if digest != official_digest:
        findings.append(Finding(
            rule_id="V3-DTD-003", severity="WARNING",
            message="The selected DTD MD5 does not match the published ICH eCTD DTD checksum.",
            path=str(schema_file),
            recommendation="Verify the DTD package, version and provenance against the official ICH download before relying on validation results.",
            category="DTD package provenance",
            source="ICH eCTD v3.2.2 Specification and Related Files",
            technical_detail=f"selected_md5={digest}; published_ich_md5={official_digest}",
        ))
    else:
        findings.append(Finding(
            rule_id="V3-DTD-004", severity="INFO",
            message="The selected DTD MD5 matches the published ICH eCTD DTD checksum.",
            path=str(schema_file),
            category="DTD package provenance",
            source="ICH eCTD v3.2.2 Specification and Related Files",
            technical_detail=f"md5={digest}",
        ))

    for sequence in sequences:
        index_file = sequence / "index.xml"
        if not index_file.is_file() or index_file.is_symlink():
            continue
        findings.extend(validate_xml_against_dtd(
            index_file, schema_file, root,
        ))
    return findings



def validate_stf_documents(
    submission_root: str | Path,
    stf_dtd_path: str | Path,
) -> list[Finding]:
    """Validate conventionally named ICH STF XML documents with local STF DTD 2.2.

    Only files named stf-*.xml beneath detected four-digit sequence folders
    are considered. The ICH STF DTD is distinct from the eCTD backbone DTD.
    """
    import os

    root = Path(submission_root).expanduser().resolve()
    schema_file = Path(stf_dtd_path).expanduser().resolve()
    if not root.is_dir():
        raise NotADirectoryError(str(root))
    if not schema_file.is_file():
        return [Finding(
            rule_id="STF-DTD-001", severity="ERROR",
            message="The selected ICH STF DTD file does not exist.",
            path=str(schema_file),
            recommendation="Select the official local ICH STF DTD v2.2 package and retain its companion modules.",
            category="STF DTD validation",
            source="ICH Study Tagging File Specification",
        )]

    findings: list[Finding] = []
    official_digest = "0972c10a4dadf3df5d2f41b2026a4a5c"
    try:
        digest = hashlib.md5(schema_file.read_bytes()).hexdigest()
    except OSError as exc:
        return [Finding(
            rule_id="STF-DTD-001", severity="ERROR",
            message=f"The selected STF DTD could not be read: {exc}",
            path=str(schema_file),
            recommendation="Check local file permissions and reselect the official STF DTD.",
            category="STF DTD package",
        )]
    if digest == official_digest:
        findings.append(Finding(
            rule_id="STF-DTD-003", severity="INFO",
            message="The selected STF DTD MD5 matches the published ICH STF DTD checksum.",
            path=str(schema_file),
            category="STF DTD package provenance",
            source="ICH Study Tagging File Specification and Related Files",
            technical_detail=f"md5={digest}; version=2.2",
        ))
    else:
        findings.append(Finding(
            rule_id="STF-DTD-004", severity="WARNING",
            message="The selected STF DTD MD5 does not match the published ICH STF DTD checksum.",
            path=str(schema_file),
            recommendation="Verify that the selected file is the official ICH STF DTD v2.2 and that its package has not been altered.",
            category="STF DTD package provenance",
            source="ICH Study Tagging File Specification and Related Files",
            technical_detail=f"selected_md5={digest}; published_ich_md5={official_digest}",
        ))

    try:
        _load_local_dtd(schema_file)
    except (etree.DTDParseError, etree.XMLSyntaxError, OSError) as exc:
        findings.append(Finding(
            rule_id="STF-DTD-001", severity="ERROR",
            message=f"The selected local STF DTD could not be loaded: {exc}",
            path=str(schema_file),
            recommendation="Check the DTD syntax and retain all companion modules at their relative paths.",
            category="STF DTD package",
            source="Selected local STF DTD",
            technical_detail=str(exc),
        ))
        return findings

    sequences = sorted(
        (item for item in root.iterdir()
         if item.is_dir() and not item.is_symlink()
         and SEQUENCE_NAME.fullmatch(item.name)),
        key=lambda item: int(item.name),
    )
    stf_files: list[Path] = []
    for sequence in sequences:
        for current, directories, filenames in os.walk(sequence, followlinks=False):
            current_path = Path(current)
            directories[:] = [
                name for name in directories
                if not (current_path / name).is_symlink()
            ]
            for filename in filenames:
                candidate = current_path / filename
                if (filename.lower().startswith("stf-")
                        and filename.lower().endswith(".xml")
                        and not candidate.is_symlink()):
                    try:
                        candidate.resolve().relative_to(root)
                    except ValueError:
                        findings.append(Finding(
                            rule_id="STF-DTD-002", severity="ERROR",
                            message="STF XML path resolves outside the selected submission package.",
                            path=str(candidate),
                            recommendation="Keep STF files inside the relevant sequence package and remove unsafe path links.",
                            category="STF package reference",
                        ))
                        continue
                    stf_files.append(candidate)

    if not stf_files:
        findings.append(Finding(
            rule_id="STF-DTD-005", severity="INFO",
            message="No conventionally named stf-*.xml files were detected; STF DTD validation was not performed.",
            path=".",
            recommendation="If this submission contains study-tagging files, confirm their names and locations against the ICH STF specification and regional guidance.",
            category="STF DTD validation coverage",
            source="ICH Study Tagging File Specification v2.6.1",
        ))
        return findings

    for stf_file in sorted(stf_files):
        findings.extend(validate_xml_against_dtd(stf_file, schema_file, root))
        relative = _relative_path(stf_file, root)
        try:
            document = etree.parse(str(stf_file), _safe_xml_parser())
        except (etree.XMLSyntaxError, OSError):
            continue
        dtd_version = (document.getroot().get("dtd-version") or "").strip()
        if dtd_version != "2.2":
            findings.append(Finding(
                rule_id="STF-DTD-006", severity="WARNING",
                message=f"STF document declares DTD version {dtd_version or '(missing)'}, while this execution pack supports STF DTD 2.2.",
                path=relative,
                recommendation="Confirm the STF DTD version and select a matching, supported local DTD package.",
                category="STF version metadata",
                source="ICH STF DTD v2.6.1",
            ))

        sequence_root = next(
            (sequence for sequence in sequences if stf_file.is_relative_to(sequence)),
            None,
        )
        index_file = sequence_root / "index.xml" if sequence_root else None
        if index_file is None or not index_file.is_file():
            continue
        try:
            index_document = etree.parse(str(index_file), _safe_xml_parser())
        except (etree.XMLSyntaxError, OSError):
            continue
        for leaf in index_document.xpath("//*[local-name()='leaf']"):
            href = leaf.get("{http://www.w3.org/1999/xlink}href") or ""
            if not href:
                continue
            parsed_href = urlsplit(href)
            if parsed_href.scheme or parsed_href.netloc:
                continue
            target = (index_file.parent / unquote(parsed_href.path)).resolve()
            if target != stf_file.resolve():
                continue
            leaf_version = " ".join((leaf.get("version") or "").casefold().split())
            expected_version = f"stf version {dtd_version}".casefold()
            if leaf_version and leaf_version != expected_version:
                findings.append(Finding(
                    rule_id="STF-DTD-007", severity="WARNING",
                    message="The STF leaf version attribute does not match the STF XML dtd-version.",
                    path=_relative_path(index_file, root),
                    recommendation="Align the leaf version metadata with the STF DTD version declared in the referenced STF XML, using the exact version terminology required by FDA guidance.",
                    category="STF version metadata",
                    source="FDA eCTD Validation Criteria 4.7, criteria 1765 and 1782",
                    technical_detail=f"leaf_version={leaf.get('version')}; stf_dtd_version={dtd_version}",
                ))
            elif not leaf_version:
                findings.append(Finding(
                    rule_id="STF-DTD-008", severity="WARNING",
                    message="The leaf referencing this STF does not declare its STF version.",
                    path=_relative_path(index_file, root),
                    recommendation="Confirm the required STF version attribute against the applicable regional specification.",
                    category="STF version metadata",
                ))
    return findings


def validate_eu_module_1(
    submission_root: str | Path,
    dtd_path: str | Path | None = None,
) -> list[Finding]:
    """Run the implemented EU M1 regional-backbone pre-check.

    Checks that eu-regional.xml is present at the root of each detected
    four-digit sequence folder. If a local EU regional DTD is supplied,
    validates the XML against it. This does not implement the full EU
    Validation Criteria v8.2, metadata, CV, or all M1 placement rules.
    """
    root = Path(submission_root).resolve()
    try:
        sequence_dirs = sorted((
            path for path in root.iterdir()
            if path.is_dir() and not path.is_symlink()
            and SEQUENCE_NAME.fullmatch(path.name)
        ), key=lambda path: int(path.name))
    except OSError as exc:
        return [Finding(
            rule_id="EU-M1-001", severity="WARNING",
            message=f"EU Module 1 pre-check could not inspect the submission root: {exc}",
            path=".", recommendation="Check folder permissions and retry the pre-check.",
        )]

    findings: list[Finding] = []
    for sequence_dir in sequence_dirs:
        regional_xml = sequence_dir / "eu-regional.xml"
        if not regional_xml.is_file():
            findings.append(Finding(
                rule_id="EU-M1-001", severity="ERROR",
                message="EU Module 1 pre-check: sequence is missing eu-regional.xml at the sequence root.",
                path=_relative_path(regional_xml, root),
                recommendation="Confirm the applicable EU M1 specification and include the EU regional backbone in this sequence.",
            ))
        elif dtd_path is not None:
            findings.extend(validate_xml_against_dtd(regional_xml, dtd_path, root))

    if dtd_path is None and sequence_dirs:
        findings.append(Finding(
            rule_id="EU-M1-004", severity="INFO",
            message="EU regional DTD validation was skipped because no local DTD was selected; only eu-regional.xml presence was checked.",
            path=".",
            recommendation="Select the official EU M1 v3.1 DTD file. Keep eu-envelope.mod and eu-leaf.mod in their original relative locations.",
        ))
    return findings



def validate_fda_criterion_1306(submission_root: str | Path) -> list[Finding]:
    """Scoped FDA criterion 1306 pre-check for unreferenced M1-M5 content files.

    Only files beneath immediate m1-m5 directories are considered. Sequence
    backbones, utility resources, and files outside those module directories
    are intentionally out of scope. This is not a complete FDA file-inventory
    validator and must be interpreted as an independent pre-check.
    """
    root = Path(submission_root).resolve()
    try:
        sequence_dirs = sorted((
            path for path in root.iterdir()
            if path.is_dir() and not path.is_symlink()
            and SEQUENCE_NAME.fullmatch(path.name)
        ), key=lambda path: int(path.name))
    except OSError as exc:
        return [Finding(
            rule_id="FDA-CRIT-1306", severity="WARNING",
            message=f"FDA criterion 1306 pre-check could not inspect the submission root: {exc}",
            path=".",
            recommendation="Check folder permissions and retry the pre-check.",
            category="File checks", source="FDA eCTD Validation Criteria 4.7",
            technical_detail=str(exc),
        )]

    findings: list[Finding] = []
    xlink_href = "{http://www.w3.org/1999/xlink}href"
    module_names = {"m1", "m2", "m3", "m4", "m5"}
    for sequence_dir in sequence_dirs:
        index_file = sequence_dir / "index.xml"
        if not index_file.is_file():
            continue
        try:
            document = etree.parse(str(index_file), _safe_xml_parser())
        except (etree.XMLSyntaxError, OSError):
            continue

        referenced: set[Path] = set()
        for leaf in document.xpath("//*[local-name()='leaf']"):
            href = leaf.get(xlink_href) or leaf.get("href")
            if not href:
                continue
            parsed = urlsplit(href)
            if parsed.scheme or parsed.netloc:
                continue
            raw_path = unquote(parsed.path).replace("\\", "/")
            if not raw_path:
                continue
            target = (sequence_dir / Path(raw_path)).resolve()
            try:
                target.relative_to(sequence_dir.resolve())
            except ValueError:
                continue
            referenced.add(target)

        try:
            module_dirs = [
                path for path in sequence_dir.iterdir()
                if path.is_dir() and not path.is_symlink()
                and path.name.lower() in module_names
            ]
        except OSError:
            continue
        for module_dir in module_dirs:
            for candidate in module_dir.rglob("*"):
                if candidate.is_symlink() or not candidate.is_file():
                    continue
                resolved = candidate.resolve()
                try:
                    resolved.relative_to(sequence_dir.resolve())
                except ValueError:
                    continue
                if resolved in referenced:
                    continue
                findings.append(Finding(
                    rule_id="FDA-CRIT-1306", severity="ERROR",
                    message=(
                        "FDA criterion 1306 (High) scoped pre-check: content file "
                        "under an M1-M5 directory has no matching leaf reference in index.xml."
                    ),
                    path=_relative_path(candidate, root),
                    recommendation=(
                        "Confirm this file belongs in the submission. If required, add the correct "
                        "backbone leaf reference; otherwise remove the unintended file. Review the "
                        "official FDA criterion and applicable exceptions before resubmission."
                    ),
                    category="File checks",
                    source="FDA Specifications for eCTD Validation Criteria 4.7 (criterion 1306)",
                    technical_detail=(
                        "Scope: files beneath immediate M1-M5 directories only. "
                        "Sequence-level and UTIL resources are not assessed by this pre-check."
                    ),
                ))
    return findings

def validate_fda_criterion_4(submission_root: str | Path) -> list[Finding]:
    """Independent pre-check for FDA criterion 4: submission contains no files.

    This checks the selected submission root recursively. It does not decide
    whether an otherwise empty package is a valid submission type or gateway
    transaction.
    """
    root = Path(submission_root).resolve()
    try:
        has_file = any(
            path.is_file() and not path.is_symlink()
            for path in root.rglob("*")
        )
    except OSError as exc:
        return [Finding(
            rule_id="FDA-CRIT-0004", severity="WARNING",
            message=f"FDA criterion 4 pre-check could not inspect the submission root: {exc}",
            path=".", recommendation="Check folder permissions and retry.",
        )]
    if has_file:
        return []
    return [Finding(
        rule_id="FDA-CRIT-0004", severity="ERROR",
        message="FDA validation criterion 4 (High): the selected submission contains no files.",
        path=".",
        recommendation="Confirm that the correct submission package root was selected and that the package contains the required submission files.",
        category="FDA validation criterion",
        source="FDA Specifications for eCTD Validation Criteria v4.7",
    )]


def validate_fda_v4_criterion_503(
    root: str | Path,
) -> list[Finding] | RuleHandlerOutcome:
    """Check FDA US-eCTD4-503 against the primary Submission Unit sequence.

    FDA Regional IG v1.9 requires the sequence folder to be named with the
    actual sequence number (for example, "1", not "0001"). For grouped
    submissions, only the application element containing submitted documents
    identifies the primary application whose sequence number names the folder.
    Ambiguous grouped messages are not_evaluable, never passed.
    """
    package_root = Path(root).expanduser().resolve()
    if not package_root.is_dir():
        return RuleHandlerOutcome(
            "not_evaluable",
            detail="The selected package root is not a directory; US-eCTD4-503 was not evaluated.",
        )

    message_files = sorted(
        path for path in package_root.rglob("*")
        if path.is_file() and not path.is_symlink()
        and path.name.casefold() == "submissionunit.xml"
    )
    if not message_files:
        return RuleHandlerOutcome(
            "not_evaluable",
            detail="No submissionunit.xml was found; US-eCTD4-503 could not be evaluated.",
        )

    findings: list[Finding] = []
    unevaluable: list[str] = []
    for message_path in message_files:
        relative = _relative_path(message_path, package_root)
        try:
            message_path.resolve().relative_to(package_root)
            document = etree.parse(str(message_path), _safe_xml_parser())
        except (ValueError, etree.XMLSyntaxError, OSError) as exc:
            raise ValueError(
                f"Could not inspect US-eCTD4-503 in {relative}: {exc}"
            ) from exc

        units = document.xpath("//*[local-name()='submissionUnit']")
        if len(units) != 1:
            unevaluable.append(
                f"{relative}: expected one submissionUnit; found {len(units)}."
            )
            continue

        components = units[0].xpath("./*[local-name()='componentOf1']")
        submissions: list[dict[str, object]] = []
        malformed_group = False
        malformed_detail = ""
        for component in components:
            sequence_nodes = component.xpath("./*[local-name()='sequenceNumber']")
            submission_nodes = component.xpath("./*[local-name()='submission']")
            if len(sequence_nodes) != 1 or len(submission_nodes) != 1:
                malformed_group = True
                break
            sequence_value = (sequence_nodes[0].get("value") or "").strip()
            try:
                # Sequence Number is an integer value. Normalize equivalent
                # lexical forms (for example, "020" and "20") before comparing.
                sequence_value = str(_parse_xml_integer(sequence_value))
            except ValueError:
                malformed_group = True
                malformed_detail = (
                    "the Submission sequenceNumber@value is not an integer; "
                    "US-eCTD4-503 cannot compare it reliably"
                )
                break
            application_nodes = submission_nodes[0].xpath(
                "./*[local-name()='componentOf']/*[local-name()='application']"
            )
            if len(application_nodes) != 1 or not sequence_value:
                malformed_group = True
                break
            has_documents = bool(
                application_nodes[0].xpath(".//*[local-name()='document']")
            )
            submissions.append({
                "sequence": sequence_value,
                "has_documents": has_documents,
            })

        if malformed_group or not submissions:
            detail = malformed_detail or (
                "the primary Submission sequence could not be resolved unambiguously."
            )
            unevaluable.append(f"{relative}: {detail}")
            continue

        if len(submissions) == 1:
            primary = submissions[0]
        else:
            primary_candidates = [
                item for item in submissions if item["has_documents"]
            ]
            if len(primary_candidates) != 1:
                unevaluable.append(
                    f"{relative}: grouped submission has {len(primary_candidates)} "
                    "application elements containing documents; exactly one is required "
                    "to identify the primary application."
                )
                continue
            primary = primary_candidates[0]

        sequence_value = str(primary["sequence"])
        folder_name = message_path.parent.name
        if folder_name != sequence_value:
            findings.append(Finding(
                rule_id="US-eCTD4-503",
                severity="ERROR",
                message=(
                    "FDA validation criterion US-eCTD4-503 (High Error): "
                    f"primary Submission Unit sequence number {sequence_value!r} "
                    f"does not match its folder name {folder_name!r}."
                ),
                path=relative,
                recommendation=(
                    "Place the Submission Unit in a sequence folder named with "
                    "the actual primary sequence number, without leading zeros, "
                    "as specified by FDA Regional eCTD v4.0 Module 1 IG v1.9."
                ),
                category="FDA eCTD v4.0 validation criterion",
                source=(
                    "FDA Specifications for eCTD v4.0 Validation Criteria v1.7 "
                    "(US-eCTD4-503); FDA Regional eCTD v4.0 Module 1 IG v1.9, section 4.1"
                ),
                technical_detail=(
                    f"folder_name={folder_name}; primary_sequence_number={sequence_value}; "
                    f"grouped_submission={len(submissions) > 1}"
                ),
            ))

    if unevaluable:
        return RuleHandlerOutcome(
            "not_evaluable",
            findings=tuple(findings),
            detail="US-eCTD4-503 was not evaluable for: " + " | ".join(unevaluable),
        )
    return findings


def validate_fda_v4_criterion_504(
    root: str | Path,
) -> list[Finding] | RuleHandlerOutcome:
    """Check grouped FDA submissions for one sequence number per application.

    FDA Regional IG v1.9 section 8.3 requires all regulatory activities
    within the same application in a grouped Submission Unit to use the
    same sequence number. Different applications may have different values.
    The FDA application identity is the application id.item root + extension.
    """
    package_root = Path(root).expanduser().resolve()
    if not package_root.is_dir():
        return RuleHandlerOutcome(
            "not_evaluable",
            detail="The selected package root is not a directory; US-eCTD4-504 was not evaluated.",
        )

    message_files = sorted(
        path for path in package_root.rglob("*")
        if path.is_file() and not path.is_symlink()
        and path.name.casefold() == "submissionunit.xml"
    )
    if not message_files:
        return RuleHandlerOutcome(
            "not_evaluable",
            detail="No submissionunit.xml was found; US-eCTD4-504 could not be evaluated.",
        )

    findings: list[Finding] = []
    unevaluable: list[str] = []
    for message_path in message_files:
        relative = _relative_path(message_path, package_root)
        try:
            message_path.resolve().relative_to(package_root)
            document = etree.parse(str(message_path), _safe_xml_parser())
        except (ValueError, etree.XMLSyntaxError, OSError) as exc:
            raise ValueError(
                f"Could not inspect US-eCTD4-504 in {relative}: {exc}"
            ) from exc

        units = document.xpath("//*[local-name()='submissionUnit']")
        if len(units) != 1:
            unevaluable.append(
                f"{relative}: expected one submissionUnit; found {len(units)}."
            )
            continue

        components = units[0].xpath("./*[local-name()='componentOf1']")
        if not components:
            unevaluable.append(
                f"{relative}: no componentOf1 Submission entries were found."
            )
            continue

        grouped: dict[tuple[str, str], set[str]] = {}
        malformed = None
        for component in components:
            sequence_nodes = component.xpath("./*[local-name()='sequenceNumber']")
            submission_nodes = component.xpath("./*[local-name()='submission']")
            if len(sequence_nodes) != 1 or len(submission_nodes) != 1:
                malformed = (
                    "each componentOf1 must contain exactly one direct "
                    "sequenceNumber and one direct submission"
                )
                break
            raw_sequence_value = (sequence_nodes[0].get("value") or "").strip()
            try:
                sequence_value = str(_parse_xml_integer(raw_sequence_value))
            except ValueError:
                malformed = (
                    "each Submission must contain an integer sequenceNumber@value"
                )
                break
            application_nodes = submission_nodes[0].xpath(
                "./*[local-name()='componentOf']/*[local-name()='application']"
            )
            if not sequence_value or len(application_nodes) != 1:
                malformed = (
                    "each Submission must resolve to exactly one application "
                    "and one non-empty sequence number"
                )
                break
            id_nodes = application_nodes[0].xpath("./*[local-name()='id']")
            item_nodes = (
                id_nodes[0].xpath("./*[local-name()='item']")
                if len(id_nodes) == 1 else []
            )
            if len(item_nodes) != 1:
                malformed = (
                    "each FDA application must contain exactly one id.item "
                    "to identify its application number"
                )
                break
            application_root = (item_nodes[0].get("root") or "").strip()
            application_number = item_nodes[0].get("extension") or ""
            if not application_root or not application_number:
                malformed = (
                    "FDA application id.item must contain both root and extension"
                )
                break
            grouped.setdefault(
                (application_root, application_number), set()
            ).add(sequence_value)

        if malformed:
            unevaluable.append(f"{relative}: {malformed}.")
            continue

        for (application_root, application_number), sequence_values in sorted(grouped.items()):
            if len(sequence_values) > 1:
                ordered_values = sorted(sequence_values, key=lambda value: (len(value), value))
                findings.append(Finding(
                    rule_id="US-eCTD4-504",
                    severity="ERROR",
                    message=(
                        "FDA validation criterion US-eCTD4-504 (High Error): "
                        f"application number {application_number!r} is referenced "
                        f"with more than one sequence number: {', '.join(ordered_values)}."
                    ),
                    path=relative,
                    recommendation=(
                        "For a grouped Submission Unit, use the same sequence "
                        "number for every Submission/regulatory activity belonging "
                        "to the same FDA application. Different applications in "
                        "the group may retain their own sequence numbers."
                    ),
                    category="FDA eCTD v4.0 validation criterion",
                    source=(
                        "FDA Specifications for eCTD v4.0 Validation Criteria v1.7 "
                        "(US-eCTD4-504); FDA Regional eCTD v4.0 Module 1 IG v1.9, section 8.3"
                    ),
                    technical_detail=(
                        f"application_id_root={application_root}; "
                        f"application_number={application_number}; "
                        f"sequence_numbers={ordered_values}"
                    ),
                ))

    if unevaluable:
        return RuleHandlerOutcome(
            "not_evaluable",
            findings=tuple(findings),
            detail="US-eCTD4-504 was not evaluable for: " + " | ".join(unevaluable),
        )
    return findings





def validate_fda_v4_criterion_515(
    root: str | Path,
) -> list[Finding] | RuleHandlerOutcome:
    """Warn when a submitted FDA Contact Party email address exceeds 64 characters.

    FDA Regional IG v1.9 stores contact email values as mailto: URIs under
    submission/callBackContact/contactParty/contactPerson/telecom/item@value.
    The mailto: scheme is not part of the email address length.
    """
    package_root = Path(root).expanduser().resolve()
    if not package_root.is_dir():
        return RuleHandlerOutcome(
            "not_evaluable",
            detail="The selected package root is not a directory; US-eCTD4-515 was not evaluated.",
        )
    message_files = sorted(
        path for path in package_root.rglob("*")
        if path.is_file() and not path.is_symlink()
        and path.name.casefold() == "submissionunit.xml"
    )
    if not message_files:
        return RuleHandlerOutcome(
            "not_evaluable",
            detail="No submissionunit.xml was found; US-eCTD4-515 could not be evaluated.",
        )

    findings: list[Finding] = []
    unevaluable: list[str] = []
    for message_path in message_files:
        relative = _relative_path(message_path, package_root)
        try:
            message_path.resolve().relative_to(package_root)
            document = etree.parse(str(message_path), _safe_xml_parser())
        except (ValueError, etree.XMLSyntaxError, OSError) as exc:
            raise ValueError(
                f"Could not inspect US-eCTD4-515 in {relative}: {exc}"
            ) from exc

        units = document.xpath("//*[local-name()='submissionUnit']")
        if len(units) != 1:
            unevaluable.append(
                f"{relative}: expected one submissionUnit; found {len(units)}."
            )
            continue
        submissions = units[0].xpath(
            "./*[local-name()='componentOf1']/*[local-name()='submission']"
        )
        if not submissions:
            unevaluable.append(
                f"{relative}: no direct Submission entries were found."
            )
            continue

        for submission in submissions:
            # A Contact Party can contain phone, fax and email telecom items.
            # Only the FDA IG's mailto: URI values are treated as email addresses.
            contact_parties = submission.xpath(
                "./*[local-name()='callBackContact']/*[local-name()='contactParty']"
            )
            for contact_party in contact_parties:
                telecom_items = contact_party.xpath(
                    "./*[local-name()='contactPerson']"
                    "/*[local-name()='telecom']/*[local-name()='item']"
                )
                for item in telecom_items:
                    value = item.get("value") or ""
                    if value[:7].casefold() != "mailto:":
                        continue
                    email_address = value[7:]
                    if len(email_address) <= 64:
                        continue
                    findings.append(Finding(
                        rule_id="US-eCTD4-515",
                        severity="WARNING",
                        message=(
                            "FDA validation criterion US-eCTD4-515 (Warning): "
                            f"Contact Party email address contains {len(email_address)} "
                            "characters; the limit is 64."
                        ),
                        path=relative,
                        recommendation=(
                            "Resend the Contact Party email address within the "
                            "64-character limit."
                        ),
                        category="FDA eCTD v4.0 validation criterion",
                        source=(
                            "FDA Specifications for eCTD v4.0 Validation Criteria v1.7 "
                            "(US-eCTD4-515); FDA Regional eCTD v4.0 Module 1 IG v1.9, "
                            "section 8.2.9.2.2.2"
                        ),
                        technical_detail=(
                            f"email_address_length={len(email_address)}; "
                            "mailto: scheme excluded from the address length"
                        ),
                    ))

    if unevaluable:
        return RuleHandlerOutcome(
            "not_evaluable",
            findings=tuple(findings),
            detail="US-eCTD4-515 was not fully evaluable for: " + " | ".join(unevaluable),
        )
    return findings


def validate_fda_v4_criterion_524(
    root: str | Path,
) -> list[Finding] | RuleHandlerOutcome:
    """Warn when a new FDA regulatory activity has no Contact Party.

    US-eCTD4-524 is scoped to the initial submission unit for a new
    regulatory activity (FDA Submission Type us_submission_type_1,
    sequence number 1). The criterion's corrective action says a contact
    of any type satisfies the presence requirement; this check therefore
    does not infer or hard-code a regulatory-contact vocabulary code.
    """
    package_root = Path(root).expanduser().resolve()
    if not package_root.is_dir():
        return RuleHandlerOutcome(
            "not_evaluable",
            detail="The selected package root is not a directory; US-eCTD4-524 was not evaluated.",
        )
    message_files = sorted(
        path for path in package_root.rglob("*")
        if path.is_file() and not path.is_symlink()
        and path.name.casefold() == "submissionunit.xml"
    )
    if not message_files:
        return RuleHandlerOutcome(
            "not_evaluable",
            detail="No submissionunit.xml was found; US-eCTD4-524 could not be evaluated.",
        )

    submission_type_oid = "2.16.840.1.113883.3.989.5.1.2.2.1.12.5"
    findings: list[Finding] = []
    unevaluable: list[str] = []
    for message_path in message_files:
        relative = _relative_path(message_path, package_root)
        try:
            message_path.resolve().relative_to(package_root)
            document = etree.parse(str(message_path), _safe_xml_parser())
        except (ValueError, etree.XMLSyntaxError, OSError) as exc:
            raise ValueError(
                f"Could not inspect US-eCTD4-524 in {relative}: {exc}"
            ) from exc

        units = document.xpath("//*[local-name()='submissionUnit']")
        if len(units) != 1:
            unevaluable.append(
                f"{relative}: expected one submissionUnit; found {len(units)}."
            )
            continue
        components = units[0].xpath("./*[local-name()='componentOf1']")
        if not components:
            unevaluable.append(
                f"{relative}: no direct componentOf1 entries were found."
            )
            continue

        for component in components:
            submissions = component.xpath("./*[local-name()='submission']")
            if len(submissions) != 1:
                unevaluable.append(
                    f"{relative}: expected one Submission in componentOf1; found {len(submissions)}."
                )
                continue
            sequence_nodes = component.xpath("./*[local-name()='sequenceNumber']")
            if len(sequence_nodes) != 1:
                unevaluable.append(
                    f"{relative}: expected one direct sequenceNumber; found {len(sequence_nodes)}."
                )
                continue
            sequence_number = (sequence_nodes[0].get("value") or "").strip()
            if sequence_number != "1":
                continue

            submission = submissions[0]
            type_nodes = submission.xpath("./*[local-name()='code']")
            fda_type_nodes = [
                node for node in type_nodes
                if (node.get("codeSystem") or "").strip() == submission_type_oid
            ]
            if len(fda_type_nodes) != 1:
                unevaluable.append(
                    f"{relative}: initial sequence 1 does not contain exactly one FDA Submission Type code."
                )
                continue
            if (fda_type_nodes[0].get("code") or "").strip() != "us_submission_type_1":
                continue

            contact_parties = submission.xpath(
                "./*[local-name()='callBackContact']/*[local-name()='contactParty']"
            )
            if contact_parties:
                continue

            findings.append(Finding(
                rule_id="US-eCTD4-524",
                severity="WARNING",
                message=(
                    "FDA validation criterion US-eCTD4-524 (Warning): "
                    "the initial submission unit for a new regulatory activity "
                    "does not contain a Contact Party."
                ),
                path=relative,
                recommendation=(
                    "Include at least one Contact Party in the initial submission "
                    "unit for the new regulatory activity."
                ),
                category="FDA eCTD v4.0 validation criterion",
                source=(
                    "FDA Specifications for eCTD v4.0 Validation Criteria v1.7 "
                    "(US-eCTD4-524); FDA Regional eCTD v4.0 Module 1 IG v1.9, "
                    "sections 8.2.8.5.1 and 8.2.9"
                ),
                technical_detail=(
                    "submission_type=us_submission_type_1; sequence_number=1; "
                    "any Contact Party type satisfies this presence check"
                ),
            ))

    if unevaluable:
        return RuleHandlerOutcome(
            "not_evaluable",
            findings=tuple(findings),
            detail="US-eCTD4-524 was not fully evaluable for: " + " | ".join(unevaluable),
        )
    return findings



def validate_fda_v4_criterion_559(
    root: str | Path,
    *,
    history=None,
    messages=None,
) -> list[Finding] | RuleHandlerOutcome:
    """Warn when a Contact Party's type changes for the same stable party ID.

    FDA Regional IG v1.9 makes contactParty.id@root and contactParty.code
    immutable. A role change is represented by suspending the prior Contact
    Party and creating a new Contact Party with a new identifier. Evaluation
    requires a source-verified, reviewer-admitted typed history and the exact
    parsed messages represented by its snapshots. An unrestricted folder scan
    is deliberately not accepted as evidence of complete application history.
    """
    package_root = Path(root).expanduser().resolve()
    if not package_root.is_dir():
        return RuleHandlerOutcome(
            "not_evaluable",
            detail="The selected package root is not a directory; US-eCTD4-559 was not evaluated.",
        )

    if history is None or messages is None:
        return RuleHandlerOutcome(
            "not_evaluable",
            detail=(
                "US-eCTD4-559 requires source-verified reviewer-admitted "
                "application history and its exact parsed message set; a local "
                "submissionunit.xml scan is not an admissible history boundary."
            ),
        )
    from .v4.fda_activity_history import project_source_verified_fda_activity_history

    supplied_messages = tuple(messages)
    try:
        project_source_verified_fda_activity_history(history, supplied_messages)
    except (TypeError, ValueError) as exc:
        return RuleHandlerOutcome(
            "not_evaluable",
            detail=f"Source-verified application history was rejected: {exc}",
        )

    message_files: list[Path] = []
    seen_paths: set[Path] = set()
    for message in supplied_messages:
        source_xml = getattr(message, "source_xml", None)
        if source_xml is None:
            return RuleHandlerOutcome(
                "not_evaluable",
                detail="An admitted parsed message has no source XML path.",
            )
        raw_path = Path(source_xml).expanduser()
        if not raw_path.is_absolute():
            raw_path = package_root / raw_path
        candidate = raw_path
        traverses_symlink = False
        try:
            lexical_relative = candidate.relative_to(package_root)
            current = package_root
            for part in lexical_relative.parts:
                current = current / part
                if current.is_symlink():
                    traverses_symlink = True
                    break
            path = candidate.resolve()
            path.relative_to(package_root)
        except ValueError:
            return RuleHandlerOutcome(
                "not_evaluable",
                detail="An admitted message source XML path is outside the selected package root.",
            )
        if traverses_symlink or path in seen_paths or not path.is_file():
            return RuleHandlerOutcome(
                "not_evaluable",
                detail="Admitted message source paths must be unique regular files inside the selected package and must not traverse symlinks.",
            )
        seen_paths.add(path)
        message_files.append(path)

    message_files.sort(
        key=lambda path: (
            _parse_xml_integer(path.parent.name)
            if path.parent.name.isdigit() else 10**12,
            str(path),
        )
    )
    if not message_files:
        return RuleHandlerOutcome(
            "not_evaluable",
            detail="The admitted application history contains no source XML messages.",
        )

    # Key by FDA application identity and immutable Contact Party UUID. This
    # prevents unrelated applications from sharing a history record.
    original_types: dict[tuple[str, str, str], tuple[str, str, str, int]] = {}
    findings: list[Finding] = []
    unevaluable: list[str] = []

    for message_path in message_files:
        relative = _relative_path(message_path, package_root)
        try:
            message_path.resolve().relative_to(package_root)
            document = etree.parse(str(message_path), _safe_xml_parser())
        except (ValueError, etree.XMLSyntaxError, OSError) as exc:
            raise ValueError(
                f"Could not inspect US-eCTD4-559 in {relative}: {exc}"
            ) from exc

        units = document.xpath("//*[local-name()='submissionUnit']")
        if len(units) != 1:
            unevaluable.append(
                f"{relative}: expected one submissionUnit; found {len(units)}."
            )
            continue

        components = units[0].xpath("./*[local-name()='componentOf1']")
        if not components:
            continue

        folder_sequence = message_path.parent.name
        try:
            sequence_number = _parse_xml_integer(folder_sequence)
        except ValueError:
            unevaluable.append(
                f"{relative}: sequence folder name is not an integer; history order is ambiguous."
            )
            continue

        for component in components:
            submissions = component.xpath("./*[local-name()='submission']")
            if len(submissions) != 1:
                unevaluable.append(
                    f"{relative}: expected one direct Submission; found {len(submissions)}."
                )
                continue
            submission = submissions[0]
            parties = submission.xpath(
                "./*[local-name()='callBackContact']/*[local-name()='contactParty']"
            )
            if not parties:
                continue

            application_nodes = submission.xpath(
                "./*[local-name()='componentOf']/*[local-name()='application']"
            )
            if len(application_nodes) != 1:
                unevaluable.append(
                    f"{relative}: Contact Party history requires exactly one linked application; "
                    f"found {len(application_nodes)}."
                )
                continue
            id_nodes = application_nodes[0].xpath("./*[local-name()='id']")
            app_items = (
                id_nodes[0].xpath("./*[local-name()='item']")
                if len(id_nodes) == 1 else []
            )
            if len(app_items) != 1:
                unevaluable.append(
                    f"{relative}: linked application must contain exactly one id.item."
                )
                continue
            app_root = (app_items[0].get("root") or "").strip()
            app_extension = (app_items[0].get("extension") or "").strip()
            if not app_root or not app_extension:
                unevaluable.append(
                    f"{relative}: linked application id.item requires root and extension."
                )
                continue

            for party in parties:
                party_ids = party.xpath("./*[local-name()='id']")
                party_codes = party.xpath("./*[local-name()='code']")
                if len(party_ids) != 1 or len(party_codes) != 1:
                    unevaluable.append(
                        f"{relative}: each Contact Party requires exactly one id and one code."
                    )
                    continue
                party_id = (party_ids[0].get("root") or "").strip()
                code = (party_codes[0].get("code") or "").strip()
                code_system = (party_codes[0].get("codeSystem") or "").strip()
                if not party_id or not code or not code_system:
                    unevaluable.append(
                        f"{relative}: Contact Party id@root, code@code and code@codeSystem "
                        "are required to compare its type history."
                    )
                    continue

                history_key = (app_root, app_extension, party_id)
                prior = original_types.get(history_key)
                if prior is None:
                    original_types[history_key] = (
                        code, code_system, relative, sequence_number
                    )
                    continue
                original_code, original_system, original_path, original_sequence = prior
                if (code, code_system) == (original_code, original_system):
                    continue

                findings.append(Finding(
                    rule_id="US-eCTD4-559",
                    severity="WARNING",
                    message=(
                        "FDA validation criterion US-eCTD4-559 (Warning): "
                        f"Contact Party {party_id!r} changed its type from "
                        f"{original_code!r} to {code!r} while retaining the same identifier."
                    ),
                    path=relative,
                    recommendation=(
                        "Keep the original Contact Party code and code system for this "
                        "identifier. To assign a new role, suspend the previous Contact "
                        "Party and submit a new Contact Party with a new identifier; "
                        "send permitted Contact Person updates using the original code."
                    ),
                    category="FDA eCTD v4.0 validation criterion",
                    source=(
                        "FDA Specifications for eCTD v4.0 Validation Criteria v1.7 "
                        "(US-eCTD4-559); FDA Regional eCTD v4.0 Module 1 IG v1.9, "
                        "sections 8.2.9.2.1.1, 8.2.9.2.1.2 and 8.2.9.6"
                    ),
                    technical_detail=(
                        f"application_root={app_root}; application_number={app_extension}; "
                        f"contact_party_id={party_id}; original_type={original_code}; "
                        f"original_code_system={original_system}; new_type={code}; "
                        f"new_code_system={code_system}; original_path={original_path}; "
                        f"original_sequence={original_sequence}; new_sequence={sequence_number}"
                    ),
                ))

    if unevaluable:
        return RuleHandlerOutcome(
            "not_evaluable",
            findings=tuple(findings),
            detail="US-eCTD4-559 was not fully evaluable for: " + " | ".join(unevaluable),
        )
    return findings



def validate_fda_v4_criterion_507(
    root: str | Path,
) -> list[Finding] | RuleHandlerOutcome:
    """Require one FDA Submission Type across all grouped submissions in a message.

    This check is scoped to multiple componentOf1/submission entries in one
    submissionUnit. It does not infer grouped submissions from multiple
    applications elsewhere in the package or validate application-type
    compatibility (US-eCTD4-508).
    """
    package_root = Path(root).expanduser().resolve()
    if not package_root.is_dir():
        return RuleHandlerOutcome(
            "not_evaluable",
            detail="The selected package root is not a directory; US-eCTD4-507 was not evaluated.",
        )
    message_files = sorted(
        (path for path in package_root.rglob("*")
         if path.is_file() and not path.is_symlink()
         and path.name.casefold() == "submissionunit.xml"),
        key=lambda path: (str(path.parent), str(path)),
    )
    if not message_files:
        return RuleHandlerOutcome(
            "not_evaluable",
            detail="No submissionunit.xml was found; US-eCTD4-507 could not be evaluated.",
        )

    submission_type_oid = "2.16.840.1.113883.3.989.5.1.2.2.1.12.5"
    findings: list[Finding] = []
    unevaluable: list[str] = []
    for message_path in message_files:
        relative = _relative_path(message_path, package_root)
        try:
            message_path.resolve().relative_to(package_root)
            document = etree.parse(str(message_path), _safe_xml_parser())
        except (ValueError, etree.XMLSyntaxError, OSError) as exc:
            raise ValueError(f"Could not inspect US-eCTD4-507 in {relative}: {exc}") from exc
        units = document.xpath("//*[local-name()='submissionUnit']")
        if len(units) != 1:
            unevaluable.append(f"{relative}: expected one submissionUnit; found {len(units)}.")
            continue
        components = units[0].xpath("./*[local-name()='componentOf1']")
        if not components:
            unevaluable.append(f"{relative}: no componentOf1 entries were found.")
            continue
        submissions: list[tuple[str, str]] = []
        for component in components:
            entries = component.xpath("./*[local-name()='submission']")
            if len(entries) != 1:
                unevaluable.append(
                    f"{relative}: each componentOf1 must contain exactly one Submission; found {len(entries)}."
                )
                continue
            code_nodes = entries[0].xpath("./*[local-name()='code']")
            if len(code_nodes) != 1:
                unevaluable.append(
                    f"{relative}: each grouped Submission must contain exactly one code; found {len(code_nodes)}."
                )
                continue
            code = (code_nodes[0].get("code") or "").strip()
            code_system = (code_nodes[0].get("codeSystem") or "").strip()
            if not code or code_system != submission_type_oid:
                unevaluable.append(
                    f"{relative}: grouped Submission code must contain a value and the FDA Submission Type OID."
                )
                continue
            submissions.append((code, code_system))
        if len(components) <= 1:
            continue
        if len(submissions) != len(components):
            continue
        expected = submissions[0]
        for index, (code, code_system) in enumerate(submissions[1:], start=2):
            if (code, code_system) == expected:
                continue
            findings.append(Finding(
                rule_id="US-eCTD4-507",
                severity="ERROR",
                message=(
                    "FDA validation criterion US-eCTD4-507 (High Error): "
                    f"grouped Submission {index} uses Submission Type {code!r}; "
                    f"the first grouped Submission uses {expected[0]!r}."
                ),
                path=relative,
                recommendation=(
                    "Resubmit the submission unit with the same FDA Submission Type "
                    "code value for every Submission element in submissionunit.xml."
                ),
                category="FDA eCTD v4.0 validation criterion",
                source=(
                    "FDA Specifications for eCTD v4.0 Validation Criteria v1.7 "
                    "(US-eCTD4-507); FDA eCTD v4.0 Technical Conformance Guide, "
                    "section 2.2.4"
                ),
                technical_detail=(
                    f"first_submission_type={expected[0]}; conflicting_submission_type={code}; "
                    f"submission_index={index}; code_system={code_system}"
                ),
            ))
    if unevaluable:
        return RuleHandlerOutcome(
            "not_evaluable", findings=tuple(findings),
            detail="US-eCTD4-507 was not fully evaluable for: " + " | ".join(unevaluable),
        )
    return findings


def validate_fda_v4_criterion_509(
    root: str | Path,
) -> list[Finding] | RuleHandlerOutcome:
    """Require one FDA Application Type across all grouped applications in a message.

    FDA US-eCTD4-509 applies to multiple Applications referenced in one
    submissionunit.xml. This handler compares application.code@code and
    codeSystem only; it does not validate the code against the full FDA
    controlled vocabulary or compare separate messages.
    """
    package_root = Path(root).expanduser().resolve()
    if not package_root.is_dir():
        return RuleHandlerOutcome(
            "not_evaluable",
            detail="The selected package root is not a directory; US-eCTD4-509 was not evaluated.",
        )
    message_files = sorted(
        (path for path in package_root.rglob("*")
         if path.is_file() and not path.is_symlink()
         and path.name.casefold() == "submissionunit.xml"),
        key=lambda path: (str(path.parent), str(path)),
    )
    if not message_files:
        return RuleHandlerOutcome(
            "not_evaluable",
            detail="No submissionunit.xml was found; US-eCTD4-509 could not be evaluated.",
        )

    application_type_oid = "2.16.840.1.113883.3.989.5.1.2.2.1.1.2"
    findings: list[Finding] = []
    unevaluable: list[str] = []
    for message_path in message_files:
        relative = _relative_path(message_path, package_root)
        try:
            message_path.resolve().relative_to(package_root)
            document = etree.parse(str(message_path), _safe_xml_parser())
        except (ValueError, etree.XMLSyntaxError, OSError) as exc:
            raise ValueError(f"Could not inspect US-eCTD4-509 in {relative}: {exc}") from exc
        units = document.xpath("//*[local-name()='submissionUnit']")
        if len(units) != 1:
            unevaluable.append(f"{relative}: expected one submissionUnit; found {len(units)}.")
            continue
        components = units[0].xpath("./*[local-name()='componentOf1']")
        if not components:
            unevaluable.append(f"{relative}: no componentOf1 entries were found.")
            continue

        applications: list[tuple[str, str]] = []
        for component in components:
            submissions = component.xpath("./*[local-name()='submission']")
            if len(submissions) != 1:
                unevaluable.append(
                    f"{relative}: each componentOf1 must contain exactly one Submission; found {len(submissions)}."
                )
                continue
            linked_apps = submissions[0].xpath(
                "./*[local-name()='componentOf']/*[local-name()='application']"
            )
            if len(linked_apps) != 1:
                unevaluable.append(
                    f"{relative}: each grouped Submission must reference exactly one Application; found {len(linked_apps)}."
                )
                continue
            code_nodes = linked_apps[0].xpath("./*[local-name()='code']")
            if len(code_nodes) != 1:
                unevaluable.append(
                    f"{relative}: each grouped Application must contain exactly one application type code; found {len(code_nodes)}."
                )
                continue
            code = (code_nodes[0].get("code") or "").strip()
            code_system = (code_nodes[0].get("codeSystem") or "").strip()
            if not code or code_system != application_type_oid:
                unevaluable.append(
                    f"{relative}: grouped Application code must contain a value and the FDA Application Type OID."
                )
                continue
            applications.append((code, code_system))

        if len(components) <= 1:
            continue
        if len(applications) != len(components):
            continue
        expected = applications[0]
        for index, (code, code_system) in enumerate(applications[1:], start=2):
            if (code, code_system) == expected:
                continue
            findings.append(Finding(
                rule_id="US-eCTD4-509",
                severity="ERROR",
                message=(
                    "FDA validation criterion US-eCTD4-509 (High Error): "
                    f"grouped Application {index} uses Application Type {code!r}; "
                    f"the first grouped Application uses {expected[0]!r}."
                ),
                path=relative,
                recommendation=(
                    "Resubmit the submission unit with the same FDA Application Type "
                    "code value for every Application referenced in submissionunit.xml."
                ),
                category="FDA eCTD v4.0 validation criterion",
                source=(
                    "FDA Specifications for eCTD v4.0 Validation Criteria v1.7 "
                    "(US-eCTD4-509); FDA Regional eCTD v4.0 Module 1 IG v1.9, "
                    "section 8.2.10.2.2"
                ),
                technical_detail=(
                    f"first_application_type={expected[0]}; conflicting_application_type={code}; "
                    f"application_index={index}; code_system={code_system}"
                ),
            ))
    if unevaluable:
        return RuleHandlerOutcome(
            "not_evaluable", findings=tuple(findings),
            detail="US-eCTD4-509 was not fully evaluable for: " + " | ".join(unevaluable),
        )
    return findings


def validate_fda_v4_criterion_561(
    root: str | Path,
) -> list[Finding] | RuleHandlerOutcome:
    """Reject a submission type that differs from earlier sequences in its activity.

    FDA identifies an activity by the Submission UUID within an application.
    For the first v4.0 message to an activity initiated in v3.2.2, FDA IG v1.9
    requires a UUID item plus a second FDA namespace/legacy sequence item;
    this handler uses the unique UUID item as the v4.0 activity identity.
    """
    package_root = Path(root).expanduser().resolve()
    if not package_root.is_dir():
        return RuleHandlerOutcome(
            "not_evaluable",
            detail="The selected package root is not a directory; US-eCTD4-561 was not evaluated.",
        )

    message_files = sorted(
        (
            path for path in package_root.rglob("*")
            if path.is_file() and not path.is_symlink()
            and path.name.casefold() == "submissionunit.xml"
        ),
        key=lambda path: (str(path.parent), str(path)),
    )
    if not message_files:
        return RuleHandlerOutcome(
            "not_evaluable",
            detail="No submissionunit.xml was found; US-eCTD4-561 could not be evaluated.",
        )

    submission_type_oid = "2.16.840.1.113883.3.989.5.1.2.2.1.12.5"
    records: list[tuple[int, str, str, str, str, str, str]] = []
    unevaluable: list[str] = []

    for message_path in message_files:
        relative = _relative_path(message_path, package_root)
        try:
            message_path.resolve().relative_to(package_root)
            document = etree.parse(str(message_path), _safe_xml_parser())
        except (ValueError, etree.XMLSyntaxError, OSError) as exc:
            raise ValueError(
                f"Could not inspect US-eCTD4-561 in {relative}: {exc}"
            ) from exc

        units = document.xpath("//*[local-name()='submissionUnit']")
        if len(units) != 1:
            unevaluable.append(
                f"{relative}: expected one submissionUnit; found {len(units)}."
            )
            continue

        components = units[0].xpath("./*[local-name()='componentOf1']")
        if not components:
            unevaluable.append(f"{relative}: no componentOf1 entries were found.")
            continue

        for component in components:
            sequence_nodes = component.xpath("./*[local-name()='sequenceNumber']")
            if len(sequence_nodes) != 1:
                unevaluable.append(
                    f"{relative}: expected one sequenceNumber; found {len(sequence_nodes)}."
                )
                continue
            try:
                sequence_number = _parse_xml_integer(
                    sequence_nodes[0].get("value") or ""
                )
            except ValueError:
                unevaluable.append(
                    f"{relative}: sequenceNumber@value is not an XML Schema integer."
                )
                continue

            submissions = component.xpath("./*[local-name()='submission']")
            if not submissions:
                unevaluable.append(f"{relative}: componentOf1 has no Submission.")
                continue

            for submission in submissions:
                submission_ids = submission.xpath("./*[local-name()='id']")
                items = (
                    submission_ids[0].xpath("./*[local-name()='item']")
                    if len(submission_ids) == 1 else []
                )
                uuid_items = []
                for item in items:
                    value = (item.get("root") or "").strip()
                    try:
                        uuid_items.append(str(UUID(value)))
                    except (ValueError, AttributeError):
                        continue
                if len(uuid_items) != 1:
                    unevaluable.append(
                        f"{relative}: each Submission must resolve to exactly one UUID "
                        "activity identifier; FDA legacy OID items are not used as the activity UUID."
                    )
                    continue

                application_nodes = submission.xpath(
                    "./*[local-name()='componentOf']/*[local-name()='application']"
                )
                if len(application_nodes) != 1:
                    unevaluable.append(
                        f"{relative}: expected exactly one linked Application; "
                        f"found {len(application_nodes)}."
                    )
                    continue
                app_ids = application_nodes[0].xpath("./*[local-name()='id']")
                app_items = (
                    app_ids[0].xpath("./*[local-name()='item']")
                    if len(app_ids) == 1 else []
                )
                if len(app_items) != 1:
                    unevaluable.append(
                        f"{relative}: linked Application must contain exactly one id.item."
                    )
                    continue
                app_root = (app_items[0].get("root") or "").strip()
                app_extension = (app_items[0].get("extension") or "").strip()
                if not app_root or not app_extension:
                    unevaluable.append(
                        f"{relative}: linked Application id.item requires root and extension."
                    )
                    continue

                code_nodes = submission.xpath("./*[local-name()='code']")
                if len(code_nodes) != 1:
                    unevaluable.append(
                        f"{relative}: expected exactly one Submission code; found {len(code_nodes)}."
                    )
                    continue
                code = (code_nodes[0].get("code") or "").strip()
                code_system = (code_nodes[0].get("codeSystem") or "").strip()
                if not code or code_system != submission_type_oid:
                    unevaluable.append(
                        f"{relative}: Submission code must contain a value and the FDA "
                        "Submission Type code-system OID."
                    )
                    continue

                records.append((
                    sequence_number, relative, app_root, app_extension,
                    uuid_items[0], code, code_system,
                ))

    records.sort(key=lambda item: (item[0], item[1], item[4]))
    first_types: dict[tuple[str, str, str], tuple[int, str, str]] = {}
    findings: list[Finding] = []
    reported: set[tuple[tuple[str, str, str], int, str]] = set()

    for sequence_number, relative, app_root, app_extension, activity_id, code, code_system in records:
        key = (app_root, app_extension, activity_id)
        prior = first_types.get(key)
        if prior is None:
            first_types[key] = (sequence_number, code, code_system)
            continue
        original_sequence, original_code, original_system = prior
        if sequence_number == original_sequence:
            # Same-sequence grouped-submission consistency is separately covered by US-eCTD4-507.
            continue
        if (code, code_system) == (original_code, original_system):
            continue
        report_key = (key, sequence_number, code)
        if report_key in reported:
            continue
        reported.add(report_key)
        findings.append(Finding(
            rule_id="US-eCTD4-561",
            severity="ERROR",
            message=(
                "FDA validation criterion US-eCTD4-561 (High Error): "
                f"regulatory activity {activity_id!r} changed Submission Type "
                f"from {original_code!r} to {code!r} in sequence {sequence_number}."
            ),
            path=relative,
            recommendation=(
                "Use the same FDA Submission Type code and code system for every "
                "sequence in this regulatory activity. If this is a different "
                "regulatory activity, verify that it has its own Submission UUID."
            ),
            category="FDA eCTD v4.0 validation criterion",
            source=(
                "FDA Specifications for eCTD v4.0 Validation Criteria v1.7 "
                "(US-eCTD4-561); FDA Regional eCTD v4.0 Module 1 IG v1.9, "
                "sections 7.4 and 8.2.8"
            ),
            technical_detail=(
                f"application_root={app_root}; application_number={app_extension}; "
                f"activity_uuid={activity_id}; original_type={original_code}; "
                f"new_type={code}; original_sequence={original_sequence}; "
                f"new_sequence={sequence_number}"
            ),
        ))

    if unevaluable:
        return RuleHandlerOutcome(
            "not_evaluable",
            findings=tuple(findings),
            detail="US-eCTD4-561 was not fully evaluable for: " + " | ".join(unevaluable),
        )
    return findings


def validate_fda_v4_criterion_560(
    root: str | Path,
) -> list[Finding] | RuleHandlerOutcome:
    """Warn when a one-time FDA Submission Unit Type recurs in an activity.

    FDA v1.7 identifies Application, Original, Report and Correspondence as
    types that should only occur once for a regulatory activity. Activity
    identity is scoped by FDA Application identity and Submission UUID.
    Only the local sequence history supplied by the operator is visible.
    """
    package_root = Path(root).expanduser().resolve()
    if not package_root.is_dir():
        return RuleHandlerOutcome(
            "not_evaluable",
            detail="The selected package root is not a directory; US-eCTD4-560 was not evaluated.",
        )

    message_files = sorted(
        (
            path for path in package_root.rglob("*")
            if path.is_file() and not path.is_symlink()
            and path.name.casefold() == "submissionunit.xml"
        ),
        key=lambda path: (str(path.parent), str(path)),
    )
    if not message_files:
        return RuleHandlerOutcome(
            "not_evaluable",
            detail="No submissionunit.xml was found; US-eCTD4-560 could not be evaluated.",
        )

    unit_type_oid = "2.16.840.1.113883.3.989.5.1.2.2.1.13.2"
    one_time_types = {
        "us_submission_unit_type_1": "Original",
        "us_submission_unit_type_3": "Application",
        "us_submission_unit_type_6": "Report",
        "us_submission_unit_type_7": "Correspondence",
    }
    submission_type_oid = "2.16.840.1.113883.3.989.5.1.2.2.1.12.5"
    records: list[tuple[int, str, str, str, str, str]] = []
    unevaluable: list[str] = []

    for message_path in message_files:
        relative = _relative_path(message_path, package_root)
        try:
            message_path.resolve().relative_to(package_root)
            document = etree.parse(str(message_path), _safe_xml_parser())
        except (ValueError, etree.XMLSyntaxError, OSError) as exc:
            raise ValueError(
                f"Could not inspect US-eCTD4-560 in {relative}: {exc}"
            ) from exc

        units = document.xpath("//*[local-name()='submissionUnit']")
        if len(units) != 1:
            unevaluable.append(
                f"{relative}: expected one submissionUnit; found {len(units)}."
            )
            continue
        unit_codes = units[0].xpath("./*[local-name()='code']")
        if len(unit_codes) != 1:
            unevaluable.append(
                f"{relative}: expected one Submission Unit Type code; found {len(unit_codes)}."
            )
            continue
        unit_code_system = (unit_codes[0].get("codeSystem") or "").strip()
        unit_code = (unit_codes[0].get("code") or "").strip()
        if unit_code_system != unit_type_oid:
            # This is not an FDA CL13 Submission Unit Type message.
            continue
        if unit_code not in one_time_types:
            # Presubmission, Amendment and Resubmission are not the one-time
            # types identified by FDA's criterion description.
            continue

        components = units[0].xpath("./*[local-name()='componentOf1']")
        if not components:
            unevaluable.append(f"{relative}: no componentOf1 entries were found.")
            continue

        for component in components:
            sequence_nodes = component.xpath("./*[local-name()='sequenceNumber']")
            if len(sequence_nodes) != 1:
                unevaluable.append(
                    f"{relative}: expected one sequenceNumber; found {len(sequence_nodes)}."
                )
                continue
            try:
                sequence_number = _parse_xml_integer(
                    sequence_nodes[0].get("value") or ""
                )
            except ValueError:
                unevaluable.append(
                    f"{relative}: sequenceNumber@value is not an XML Schema integer."
                )
                continue

            submissions = component.xpath("./*[local-name()='submission']")
            if len(submissions) != 1:
                unevaluable.append(
                    f"{relative}: expected one Submission; found {len(submissions)}."
                )
                continue
            submission = submissions[0]
            ids = submission.xpath("./*[local-name()='id']")
            items = ids[0].xpath("./*[local-name()='item']") if len(ids) == 1 else []
            activity_uuids = []
            for item in items:
                value = (item.get("root") or "").strip()
                try:
                    activity_uuids.append(str(UUID(value)))
                except (ValueError, AttributeError):
                    continue
            if len(activity_uuids) != 1:
                unevaluable.append(
                    f"{relative}: Submission must resolve to exactly one UUID activity identifier."
                )
                continue

            applications = submission.xpath(
                "./*[local-name()='componentOf']/*[local-name()='application']"
            )
            if len(applications) != 1:
                unevaluable.append(
                    f"{relative}: expected exactly one linked Application; found {len(applications)}."
                )
                continue
            app_ids = applications[0].xpath("./*[local-name()='id']")
            app_items = app_ids[0].xpath("./*[local-name()='item']") if len(app_ids) == 1 else []
            if len(app_items) != 1:
                unevaluable.append(
                    f"{relative}: linked Application must contain exactly one id.item."
                )
                continue
            app_root = (app_items[0].get("root") or "").strip()
            app_extension = (app_items[0].get("extension") or "").strip()
            if not app_root or not app_extension:
                unevaluable.append(
                    f"{relative}: linked Application id.item requires root and extension."
                )
                continue

            submission_codes = submission.xpath("./*[local-name()='code']")
            if (
                len(submission_codes) != 1
                or (submission_codes[0].get("codeSystem") or "").strip() != submission_type_oid
                or not (submission_codes[0].get("code") or "").strip()
            ):
                unevaluable.append(
                    f"{relative}: Submission Type code and FDA code-system OID are required."
                )
                continue

            records.append((
                sequence_number, relative, app_root, app_extension,
                activity_uuids[0], unit_code,
            ))

    records.sort(key=lambda item: (item[0], item[1], item[4]))
    first_seen: dict[tuple[str, str, str, str], tuple[int, str]] = {}
    findings: list[Finding] = []
    reported: set[tuple[tuple[str, str, str, str], int, str]] = set()

    for sequence, relative, app_root, app_extension, activity_id, unit_code in records:
        key = (app_root, app_extension, activity_id, unit_code)
        prior = first_seen.get(key)
        if prior is None:
            first_seen[key] = (sequence, relative)
            continue
        first_sequence, first_path = prior
        # A repeated value within the same sequence is not a prior submission
        # to the regulatory activity; grouped-submission rules are separate.
        if sequence <= first_sequence:
            continue
        report_key = (key, sequence, relative)
        if report_key in reported:
            continue
        reported.add(report_key)
        label = one_time_types[unit_code]
        findings.append(Finding(
            rule_id="US-eCTD4-560",
            severity="WARNING",
            message=(
                "FDA validation criterion US-eCTD4-560 (Warning): "
                f"Submission Unit Type {label!r} was already provided for "
                f"this regulatory activity in sequence {first_sequence}."
            ),
            path=relative,
            recommendation=(
                "Confirm that this Application, Original, Report or Correspondence "
                "Submission Unit Type is not being submitted again for the same "
                "regulatory activity. Verify the Submission UUID and application identity."
            ),
            category="FDA eCTD v4.0 validation criterion",
            source=(
                "FDA Specifications for eCTD v4.0 Validation Criteria v1.7 "
                "(US-eCTD4-560), effective 2027-01-16"
            ),
            technical_detail=(
                f"application_root={app_root}; application_number={app_extension}; "
                f"activity_uuid={activity_id}; submission_unit_type={unit_code}; "
                f"original_sequence={first_sequence}; new_sequence={sequence}; "
                f"original_path={first_path}"
            ),
        ))

    if unevaluable:
        return RuleHandlerOutcome(
            "not_evaluable",
            findings=tuple(findings),
            detail="US-eCTD4-560 was not fully evaluable for: " + " | ".join(unevaluable),
        )
    return findings

def validate_fda_v4_criterion_514(
    root: str | Path,
) -> list[Finding] | RuleHandlerOutcome:
    """Warn when an FDA application reference lacks an uppercase prefix plus six digits.

    FDA Regional IG v1.9 places the referenced application number in
    application/reference/applicationReference/id@extension. The valid
    prefixes are the finite list in IG section 10; this check does not infer
    a prefix from the current application's type or validate the referenced
    application's existence.
    """
    package_root = Path(root).expanduser().resolve()
    if not package_root.is_dir():
        return RuleHandlerOutcome(
            "not_evaluable",
            detail="The selected package root is not a directory; US-eCTD4-514 was not evaluated.",
        )
    message_files = sorted(
        path for path in package_root.rglob("*")
        if path.is_file() and not path.is_symlink()
        and path.name.casefold() == "submissionunit.xml"
    )
    if not message_files:
        return RuleHandlerOutcome(
            "not_evaluable",
            detail="No submissionunit.xml was found; US-eCTD4-514 could not be evaluated.",
        )

    # FDA Regional IG v1.9, section 10, Table 8. Prefix matching is
    # case-sensitive. 510K is intentionally included as a numeric prefix.
    valid_reference_number = re.compile(
        r"^(?:NDA|ANDA|BLA|IND|MF|EUA|IDE|PMA|510K)[0-9]{6}$"
    )
    findings: list[Finding] = []
    unevaluable: list[str] = []
    for message_path in message_files:
        relative = _relative_path(message_path, package_root)
        try:
            message_path.resolve().relative_to(package_root)
            document = etree.parse(str(message_path), _safe_xml_parser())
        except (ValueError, etree.XMLSyntaxError, OSError) as exc:
            raise ValueError(
                f"Could not inspect US-eCTD4-514 in {relative}: {exc}"
            ) from exc

        units = document.xpath("//*[local-name()='submissionUnit']")
        if len(units) != 1:
            unevaluable.append(
                f"{relative}: expected one submissionUnit; found {len(units)}."
            )
            continue
        submissions = units[0].xpath(
            "./*[local-name()='componentOf1']/*[local-name()='submission']"
        )
        if not submissions:
            unevaluable.append(
                f"{relative}: no direct Submission entries were found."
            )
            continue

        for submission in submissions:
            applications = submission.xpath(
                "./*[local-name()='componentOf']/*[local-name()='application']"
            )
            if len(applications) != 1:
                unevaluable.append(
                    f"{relative}: each Submission must resolve to exactly one application."
                )
                continue
            # An application can have zero to many application references.
            reference_containers = applications[0].xpath(
                "./*[local-name()='reference']"
            )
            for reference_container in reference_containers:
                references = reference_container.xpath(
                    "./*[local-name()='applicationReference']"
                )
                for application_reference in references:
                    identifiers = application_reference.xpath(
                        "./*[local-name()='id']"
                    )
                    if len(identifiers) != 1:
                        unevaluable.append(
                            f"{relative}: each applicationReference must contain exactly one id element."
                        )
                        continue
                    extension = identifiers[0].get("extension") or ""
                    if valid_reference_number.fullmatch(extension) is None:
                        findings.append(Finding(
                            rule_id="US-eCTD4-514",
                            severity="WARNING",
                            message=(
                                "FDA validation criterion US-eCTD4-514 (Warning): "
                                f"applicationReference.id@extension value {extension!r} "
                                "must contain a valid uppercase FDA application prefix "
                                "followed by exactly six digits."
                            ),
                            path=relative,
                            recommendation=(
                                "Correct applicationReference.id@extension using one of "
                                "the FDA Regional IG v1.9 prefixes (NDA, ANDA, BLA, IND, "
                                "MF, EUA, IDE, PMA or 510K), in uppercase, followed by "
                                "the assigned six-digit application number."
                            ),
                            category="FDA eCTD v4.0 validation criterion",
                            source=(
                                "FDA Specifications for eCTD v4.0 Validation Criteria v1.7 "
                                "(US-eCTD4-514); FDA Regional eCTD v4.0 Module 1 IG v1.9, "
                                "sections 8.2.12 and 10"
                            ),
                            technical_detail=(
                                f"application_reference_extension={extension!r}; "
                                "expected one of the IG v1.9 application prefixes "
                                "followed by six ASCII digits"
                            ),
                        ))

    if unevaluable:
        return RuleHandlerOutcome(
            "not_evaluable",
            findings=tuple(findings),
            detail="US-eCTD4-514 was not fully evaluable for: " + " | ".join(unevaluable),
        )
    return findings

def validate_fda_v4_criterion_513(
    root: str | Path,
) -> list[Finding] | RuleHandlerOutcome:
    """Warn when an FDA Submission application's sponsoring company name is absent."""
    package_root = Path(root).expanduser().resolve()
    if not package_root.is_dir():
        return RuleHandlerOutcome(
            "not_evaluable",
            detail="The selected package root is not a directory; US-eCTD4-513 was not evaluated.",
        )
    message_files = sorted(
        path for path in package_root.rglob("*")
        if path.is_file() and not path.is_symlink()
        and path.name.casefold() == "submissionunit.xml"
    )
    if not message_files:
        return RuleHandlerOutcome(
            "not_evaluable",
            detail="No submissionunit.xml was found; US-eCTD4-513 could not be evaluated.",
        )
    findings: list[Finding] = []
    unevaluable: list[str] = []
    for message_path in message_files:
        relative = _relative_path(message_path, package_root)
        try:
            message_path.resolve().relative_to(package_root)
            document = etree.parse(str(message_path), _safe_xml_parser())
        except (ValueError, etree.XMLSyntaxError, OSError) as exc:
            raise ValueError(
                f"Could not inspect US-eCTD4-513 in {relative}: {exc}"
            ) from exc
        units = document.xpath("//*[local-name()='submissionUnit']")
        if len(units) != 1:
            unevaluable.append(
                f"{relative}: expected one submissionUnit; found {len(units)}."
            )
            continue
        submissions = units[0].xpath(
            "./*[local-name()='componentOf1']/*[local-name()='submission']"
        )
        if not submissions:
            unevaluable.append(f"{relative}: no direct Submission entries were found.")
            continue
        for submission in submissions:
            applications = submission.xpath(
                "./*[local-name()='componentOf']/*[local-name()='application']"
            )
            if len(applications) != 1:
                unevaluable.append(
                    f"{relative}: each Submission must resolve to exactly one application."
                )
                continue
            applicants = applications[0].xpath("./*[local-name()='applicant']")
            if len(applicants) > 1:
                unevaluable.append(
                    f"{relative}: application contains multiple applicant elements."
                )
                continue
            sponsoring = (
                applicants[0].xpath("./*[local-name()='sponsoringOrganization']")
                if applicants else []
            )
            names = (
                sponsoring[0].xpath("./*[local-name()='name']")
                if len(sponsoring) == 1 else []
            )
            parts = (
                names[0].xpath("./*[local-name()='part']")
                if len(names) == 1 else []
            )
            if len(sponsoring) > 1 or len(names) > 1 or len(parts) > 1:
                unevaluable.append(
                    f"{relative}: applicant sponsoring-organization name structure is ambiguous."
                )
                continue
            company_name = parts[0].get("value", "") if len(parts) == 1 else ""
            if not company_name.strip():
                findings.append(Finding(
                    rule_id="US-eCTD4-513",
                    severity="WARNING",
                    message=(
                        "FDA validation criterion US-eCTD4-513 (Warning): "
                        "Company Name is missing from "
                        "applicant.sponsoringOrganization.name.part@value."
                    ),
                    path=relative,
                    recommendation=(
                        "Confirm that the applicant's sponsoring organization name "
                        "is supplied in submissionunit.xml. FDA states that no "
                        "corrective action is necessary unless it cannot process "
                        "the submission."
                    ),
                    category="FDA eCTD v4.0 validation criterion",
                    source=(
                        "FDA Specifications for eCTD v4.0 Validation Criteria v1.7 "
                        "(US-eCTD4-513); FDA Regional eCTD v4.0 Module 1 IG v1.9"
                    ),
                    technical_detail=(
                        "Expected applicant.sponsoringOrganization.name.part@value "
                        "within each Submission application's applicant."
                    ),
                ))
    if unevaluable:
        return RuleHandlerOutcome(
            "not_evaluable",
            findings=tuple(findings),
            detail="US-eCTD4-513 was not fully evaluable for: " + " | ".join(unevaluable),
        )
    return findings


def validate_fda_v4_criterion_510(
    root: str | Path,
) -> list[Finding] | RuleHandlerOutcome:
    """Check FDA application.id.item@extension values contain exactly six digits.

    FDA Validation Criteria v1.7 defines the application number as the
    extension attribute on application.id.item. Missing or structurally
    ambiguous application identifiers are not evaluable here; required-ID
    cardinality remains the responsibility of the corresponding ICH checks.
    """
    package_root = Path(root).expanduser().resolve()
    if not package_root.is_dir():
        return RuleHandlerOutcome(
            "not_evaluable",
            detail="The selected package root is not a directory; US-eCTD4-510 was not evaluated.",
        )

    message_files = sorted(
        path for path in package_root.rglob("*")
        if path.is_file() and not path.is_symlink()
        and path.name.casefold() == "submissionunit.xml"
    )
    if not message_files:
        return RuleHandlerOutcome(
            "not_evaluable",
            detail="No submissionunit.xml was found; US-eCTD4-510 could not be evaluated.",
        )

    findings: list[Finding] = []
    unevaluable: list[str] = []
    for message_path in message_files:
        relative = _relative_path(message_path, package_root)
        try:
            message_path.resolve().relative_to(package_root)
            document = etree.parse(str(message_path), _safe_xml_parser())
        except (ValueError, etree.XMLSyntaxError, OSError) as exc:
            raise ValueError(
                f"Could not inspect US-eCTD4-510 in {relative}: {exc}"
            ) from exc

        units = document.xpath("//*[local-name()='submissionUnit']")
        if len(units) != 1:
            unevaluable.append(
                f"{relative}: expected one submissionUnit; found {len(units)}."
            )
            continue

        components = units[0].xpath("./*[local-name()='componentOf1']")
        if not components:
            unevaluable.append(
                f"{relative}: no componentOf1 Submission entries were found."
            )
            continue

        malformed = None
        for component in components:
            submission_nodes = component.xpath("./*[local-name()='submission']")
            if len(submission_nodes) != 1:
                malformed = (
                    "each componentOf1 must contain exactly one direct submission"
                )
                break
            application_nodes = submission_nodes[0].xpath(
                "./*[local-name()='componentOf']/*[local-name()='application']"
            )
            if len(application_nodes) != 1:
                malformed = (
                    "each Submission must resolve to exactly one application"
                )
                break
            id_nodes = application_nodes[0].xpath("./*[local-name()='id']")
            item_nodes = (
                id_nodes[0].xpath("./*[local-name()='item']")
                if len(id_nodes) == 1 else []
            )
            if len(item_nodes) != 1:
                malformed = (
                    "each application must contain exactly one id.item to inspect "
                    "application.id.item@extension"
                )
                break
            application_number = item_nodes[0].get("extension") or ""
            if not application_number:
                malformed = (
                    "application.id.item@extension is missing or empty; "
                    "US-eCTD4-510 cannot be evaluated"
                )
                break
            if re.fullmatch(r"[0-9]{6}", application_number) is None:
                findings.append(Finding(
                    rule_id="US-eCTD4-510",
                    severity="ERROR",
                    message=(
                        "FDA validation criterion US-eCTD4-510 (High Error): "
                        f"application.id.item@extension value {application_number!r} "
                        "must contain exactly six digits."
                    ),
                    path=relative,
                    recommendation=(
                        "Correct application.id.item@extension to the assigned "
                        "six-digit FDA application number. Do not include an "
                        "application-type prefix in this application-number field."
                    ),
                    category="FDA eCTD v4.0 validation criterion",
                    source=(
                        "FDA Specifications for eCTD v4.0 Validation Criteria v1.7 "
                        "(US-eCTD4-510); FDA Regional eCTD v4.0 Module 1 IG v1.9"
                    ),
                    technical_detail=(
                        f"application_id_root={(item_nodes[0].get('root') or '').strip()}; "
                        f"application_number={application_number}"
                    ),
                ))

        if malformed:
            unevaluable.append(f"{relative}: {malformed}.")

    if unevaluable:
        return RuleHandlerOutcome(
            "not_evaluable",
            findings=tuple(findings),
            detail="US-eCTD4-510 was not evaluable for: " + " | ".join(unevaluable),
        )
    return findings


def validate_fda_v4_criterion_505(
    root: str | Path,
) -> list[Finding] | RuleHandlerOutcome:
    """Warn on duplicate Context of Use priorities within an application context group.

    A context group is identified by the Context of Use code/codeSystem and
    the complete set of Keyword code/codeSystem pairs. Application identity
    is resolved through the Context of Use's Document Reference.
    """
    package_root = Path(root).expanduser().resolve()
    if not package_root.is_dir():
        return RuleHandlerOutcome(
            "not_evaluable",
            detail="The selected package root is not a directory; US-eCTD4-505 was not evaluated.",
        )

    message_files = sorted(
        path for path in package_root.rglob("*")
        if path.is_file() and not path.is_symlink()
        and path.name.casefold() == "submissionunit.xml"
    )
    if not message_files:
        return RuleHandlerOutcome(
            "not_evaluable",
            detail="No submissionunit.xml was found; US-eCTD4-505 could not be evaluated.",
        )

    # A document reference identifies the application containing the
    # corresponding Document. This avoids incorrectly mixing context groups
    # from separate applications in a grouped Submission Unit.
    records: dict[tuple[str, str, tuple[tuple[str, str], ...]], dict[int, dict[str, dict]]] = {}
    # A replacement makes the referenced prior CoU obsolete in the receiving
    # system. Keep those references separate from the new CoU's own identifier.
    replaced_contexts: set[tuple[str, str]] = set()
    replacement_links: list[tuple[str, str, int, tuple[str, str, tuple[tuple[str, str], ...]], str, str]] = []
    suspended_contexts: list[tuple[str, dict[str, set[int]], int, str]] = []
    seen_context_ids: set[str] = set()
    context_applications: dict[str, tuple[str, int, tuple[str, str, tuple[tuple[str, str], ...]]]] = {}
    context_priorities: dict[str, int] = {}
    unevaluable: list[str] = []

    def identifier_key(element: etree._Element | None) -> str | None:
        if element is None:
            return None
        value = element
        if not (value.get("root") or "").strip():
            items = value.xpath("./*[local-name()='item']")
            if len(items) != 1:
                return None
            value = items[0]
        root_value = (value.get("root") or "").strip()
        extension = (value.get("extension") or "").strip()
        if not root_value:
            return None
        return f"{root_value}#{extension}" if extension else root_value

    def element_code(element: etree._Element | None) -> tuple[str, str] | None:
        if element is None:
            return None
        code = (element.get("code") or "").strip()
        code_system = (element.get("codeSystem") or "").strip()
        return (code_system, code) if code and code_system else None

    for message_path in message_files:
        relative = _relative_path(message_path, package_root)
        try:
            document = etree.parse(str(message_path), _safe_xml_parser())
        except (etree.XMLSyntaxError, OSError) as exc:
            raise ValueError(
                f"Could not inspect US-eCTD4-505 in {relative}: {exc}"
            ) from exc

        units = document.xpath("//*[local-name()='submissionUnit']")
        if len(units) != 1:
            unevaluable.append(
                f"{relative}: expected exactly one submissionUnit; found {len(units)}."
            )
            continue
        unit = units[0]

        applications: dict[str, dict[str, str]] = {}
        document_to_applications: dict[str, set[str]] = {}
        for application in unit.xpath(".//*[local-name()='application']"):
            app_id = identifier_key(
                application.xpath("./*[local-name()='id']")[0]
                if len(application.xpath("./*[local-name()='id']")) == 1 else None
            )
            if not app_id:
                continue
            documents_by_id: dict[str, str] = {}
            for item in application.xpath(".//*[local-name()='document']"):
                ids = item.xpath("./*[local-name()='id']")
                doc_id = identifier_key(ids[0]) if len(ids) == 1 else None
                if not doc_id:
                    continue
                titles = item.xpath("./*[local-name()='title']")
                title = ""
                if len(titles) == 1:
                    title = (titles[0].get("value") or "".join(titles[0].itertext())).strip()
                documents_by_id[doc_id] = title
                document_to_applications.setdefault(doc_id, set()).add(app_id)
            applications[app_id] = documents_by_id

        sequences_by_app: dict[str, set[int]] = {}
        for component in unit.xpath("./*[local-name()='componentOf1']"):
            sequence_nodes = component.xpath("./*[local-name()='sequenceNumber']")
            submissions = component.xpath("./*[local-name()='submission']")
            if len(sequence_nodes) != 1 or len(submissions) != 1:
                continue
            raw_sequence = (
                sequence_nodes[0].get("value")
                or "".join(sequence_nodes[0].itertext())
            ).strip()
            try:
                sequence_value = _parse_xml_integer(raw_sequence)
            except ValueError:
                continue
            application_nodes = submissions[0].xpath(
                "./*[local-name()='componentOf']/*[local-name()='application']"
            )
            if len(application_nodes) != 1:
                continue
            ids = application_nodes[0].xpath("./*[local-name()='id']")
            app_id = identifier_key(ids[0]) if len(ids) == 1 else None
            if app_id:
                sequences_by_app.setdefault(app_id, set()).add(sequence_value)

        for component in unit.xpath("./*[local-name()='component']"):
            context_nodes = component.xpath("./*[local-name()='contextOfUse']")
            if not context_nodes:
                continue
            priority_nodes = component.xpath("./*[local-name()='priorityNumber']")
            if len(priority_nodes) != 1:
                unevaluable.append(
                    f"{relative}: each Context of Use component must have exactly one priorityNumber."
                )
                continue
            raw_priority = (
                priority_nodes[0].get("value")
                or "".join(priority_nodes[0].itertext())
            ).strip()
            try:
                priority = _parse_xml_integer(raw_priority)
            except ValueError:
                unevaluable.append(
                    f"{relative}: priorityNumber@value {raw_priority!r} is not an integer."
                )
                continue
            if not 1 <= priority <= 999999:
                unevaluable.append(
                    f"{relative}: priorityNumber@value {raw_priority!r} is outside 1..999999."
                )
                continue

            for context in context_nodes:
                status_nodes = context.xpath("./*[local-name()='statusCode']")
                status_value = None
                if len(status_nodes) == 1:
                    status_value = (status_nodes[0].get("code") or "").strip().lower()
                    if status_value == "suspended":
                        # Suspension reuses the prior active CoU identifier and
                        # retires that record. The minimal suspension message has
                        # no Document Reference, so resolve its application later
                        # through the globally unique prior CoU identifier. This
                        # supports grouped Submission Units containing several apps.
                        context_ids = context.xpath("./*[local-name()='id']")
                        suspended_id = identifier_key(context_ids[0]) if len(context_ids) == 1 else None
                        if not suspended_id:
                            unevaluable.append(
                                f"{relative}: suspended Context of Use identifier is missing or ambiguous."
                            )
                            continue
                        suspended_contexts.append((
                            suspended_id,
                            {app: set(values) for app, values in sequences_by_app.items()},
                            priority,
                            relative,
                        ))
                        continue
                    if status_value != "active":
                        unevaluable.append(
                            f"{relative}: Context of Use statusCode {status_value!r} "
                            "is not an evaluable active/suspended value."
                        )
                        continue
                elif len(status_nodes) > 1:
                    unevaluable.append(
                        f"{relative}: Context of Use must contain exactly one statusCode."
                    )
                    continue

                codes = context.xpath("./*[local-name()='code']")
                context_code = element_code(codes[0]) if len(codes) == 1 else None
                if context_code is None:
                    unevaluable.append(
                        f"{relative}: Context of Use code/codeSystem is missing or ambiguous."
                    )
                    continue

                keyword_pairs: list[tuple[str, str]] = []
                keyword_invalid = False
                for keyword in context.xpath(".//*[local-name()='keyword']"):
                    keyword_codes = keyword.xpath("./*[local-name()='code']")
                    keyword_code = element_code(keyword_codes[0]) if len(keyword_codes) == 1 else None
                    if keyword_code is None:
                        keyword_invalid = True
                        break
                    keyword_pairs.append(keyword_code)
                if keyword_invalid:
                    unevaluable.append(
                        f"{relative}: a Context of Use keyword has no unambiguous code/codeSystem."
                    )
                    continue

                references = context.xpath(
                    "./*[local-name()='derivedFrom']/*[local-name()='documentReference']/*[local-name()='id']"
                )
                document_id = identifier_key(references[0]) if len(references) == 1 else None
                app_matches = document_to_applications.get(document_id or "", set())
                if len(app_matches) == 1:
                    app_id = next(iter(app_matches))
                else:
                    unevaluable.append(
                        f"{relative}: Context of Use Document Reference does not resolve to exactly one application."
                    )
                    continue
                app_sequences = sequences_by_app.get(app_id, set())
                if len(app_sequences) != 1:
                    unevaluable.append(
                        f"{relative}: application {app_id!r} does not resolve to exactly one sequence number."
                    )
                    continue
                if status_value is None:
                    unevaluable.append(
                        f"{relative}: Context of Use must contain exactly one statusCode."
                    )
                    continue

                context_ids = context.xpath("./*[local-name()='id']")
                context_id = identifier_key(context_ids[0]) if len(context_ids) == 1 else None
                if not context_id:
                    unevaluable.append(
                        f"{relative}: Context of Use identifier is missing or ambiguous."
                    )
                    continue

                title = applications.get(app_id, {}).get(document_id or "", "")
                group_key = (app_id, context_code[0] + "|" + context_code[1], tuple(sorted(keyword_pairs)))
                candidate = {
                    "context_id": context_id,
                    "sequence": next(iter(app_sequences)),
                    "title": title,
                    "path": relative,
                    "document_id": document_id,
                }
                if context_id in seen_context_ids:
                    unevaluable.append(
                        f"{relative}: Context of Use identifier {context_id!r} is repeated "
                        "in the supplied history; each submitted Context of Use must have "
                        "a unique identifier, so its active state cannot be inferred."
                    )
                    continue

                replacement_containers = context.xpath(
                    "./*[local-name()='replacementOf']"
                )
                replacement_ids: list[str] = []
                replacement_invalid = False
                for replacement in replacement_containers:
                    if (replacement.get("typeCode") or "").strip().upper() != "RPLC":
                        replacement_invalid = True
                        break
                    replacement_nodes = replacement.xpath(
                        "./*[local-name()='relatedContextOfUse']"
                    )
                    if not replacement_nodes:
                        replacement_invalid = True
                        break
                    for related in replacement_nodes:
                        related_ids = related.xpath("./*[local-name()='id']")
                        related_id = identifier_key(related_ids[0]) if len(related_ids) == 1 else None
                        if not related_id:
                            replacement_invalid = True
                            break
                        replacement_ids.append(related_id)
                    if replacement_invalid:
                        break
                if replacement_invalid:
                    unevaluable.append(
                        f"{relative}: replacementOf contains a relatedContextOfUse "
                        "without exactly one resolvable identifier."
                    )
                    continue

                sequence_value = next(iter(app_sequences))
                seen_context_ids.add(context_id)
                context_applications[context_id] = (app_id, sequence_value, group_key)
                context_priorities[context_id] = priority
                for replaced_id in replacement_ids:
                    replacement_links.append(
                        (app_id, context_id, sequence_value, group_key, replaced_id, relative)
                    )
                candidate = {
                    "context_id": context_id,
                    "sequence": sequence_value,
                    "title": title,
                    "path": relative,
                    "document_id": document_id,
                }
                records.setdefault(group_key, {}).setdefault(priority, {})[context_id] = candidate

    # Resolve suspension instructions against the prior active CoU. ICH
    # requires the same identifier and priority number; the same identifier
    # cannot subsequently be reactivated. The local-history boundary means a
    # suspension whose prior active record is absent cannot be safely applied.
    suspended_ids: set[str] = set()
    for suspended_id, suspension_sequences_by_app, suspended_priority, relative in suspended_contexts:
        prior = context_applications.get(suspended_id)
        if prior is None:
            unevaluable.append(
                f"{relative}: suspended Context of Use {suspended_id!r} has no matching "
                "prior active record in the supplied local history."
            )
            continue
        prior_app, prior_sequence, _ = prior
        suspended_sequences = suspension_sequences_by_app.get(prior_app)
        if suspended_sequences is None:
            unevaluable.append(
                f"{relative}: suspended Context of Use {suspended_id!r} belongs to an "
                "application not identified in this Submission Unit."
            )
            continue
        if len(suspended_sequences) != 1:
            unevaluable.append(
                f"{relative}: suspended Context of Use {suspended_id!r} does not resolve "
                "to exactly one sequence for its application in this Submission Unit."
            )
            continue
        suspended_sequence = next(iter(suspended_sequences))
        if prior_sequence >= suspended_sequence:
            unevaluable.append(
                f"{relative}: suspended Context of Use {suspended_id!r} does not follow an earlier active sequence."
            )
            continue
        if context_priorities.get(suspended_id) != suspended_priority:
            unevaluable.append(
                f"{relative}: suspended Context of Use {suspended_id!r} changes its priorityNumber; "
                "ICH specifies that the prior priority is retained on suspension."
            )
            continue
        suspended_ids.add(suspended_id)

    # Resolve explicit replacement links after collecting the supplied
    # history. A replacement must point to a different CoU from the same
    # application and, when that prior CoU is present locally, to an earlier
    # sequence. Missing prior history is allowed because the local package may
    # be incomplete; the explicit identifier still carries replacement intent.
    replacement_new_ids = {new_id for _, new_id, _, _, _, _ in replacement_links}
    for app_id, new_id, new_sequence, new_group, old_id, relative in replacement_links:
        if old_id == new_id:
            unevaluable.append(
                f"{relative}: Context of Use {new_id!r} cannot replace itself."
            )
            continue
        if old_id in replacement_new_ids:
            unevaluable.append(
                f"{relative}: related Context of Use {old_id!r} was already replaced "
                "and is obsolete; an obsolete Context of Use cannot be replaced again."
            )
            continue
        prior = context_applications.get(old_id)
        if prior is not None:
            prior_app, prior_sequence, prior_group = prior
            if prior_app != app_id:
                unevaluable.append(
                    f"{relative}: related Context of Use {old_id!r} belongs to a "
                    "different application."
                )
                continue
            if prior_sequence >= new_sequence:
                unevaluable.append(
                    f"{relative}: replacement of Context of Use {old_id!r} does not "
                    "reference an earlier sequence."
                )
                continue
            if prior_group != new_group:
                unevaluable.append(
                    f"{relative}: replacement of Context of Use {old_id!r} changes "
                    "the Context of Use code/Keyword code combination; ICH replacement "
                    "must remain within the same context group."
                )
                continue
        replaced_contexts.add((app_id, old_id))

    # Remove prior CoUs that are explicitly suspended or replaced. A
    # suspension retains the same identifier; a replacement receives a new one.
    for group_key, priorities in list(records.items()):
        app_id = group_key[0]
        for priority, context_records in list(priorities.items()):
            for context_id in list(context_records):
                if context_id in suspended_ids or (app_id, context_id) in replaced_contexts:
                    del context_records[context_id]
            if not context_records:
                del priorities[priority]
        if not priorities:
            del records[group_key]

    findings: list[Finding] = []
    for (app_id, context_code, keyword_pairs), priorities in records.items():
        for priority, context_records in priorities.items():
            if len(context_records) < 2:
                continue
            ordered = sorted(
                context_records.values(),
                key=lambda item: (-item["sequence"], item["title"].casefold(), item["context_id"]),
            )
            titles = [
                item["title"] or item["document_id"] or item["context_id"]
                for item in ordered
            ]
            paths = sorted({item["path"] for item in ordered})
            findings.append(Finding(
                rule_id="US-eCTD4-505",
                severity="WARNING",
                message=(
                    "FDA validation criterion US-eCTD4-505 (Warning): "
                    f"priority number {priority} is duplicated within one Context of Use group "
                    f"for application {app_id!r}."
                ),
                path="; ".join(paths),
                recommendation=(
                    "Assign a unique priority number to each distinct Context of Use in the "
                    "same application context group. Context groups are defined by the "
                    "Context of Use code/codeSystem and Keyword code/codeSystem combination."
                ),
                category="FDA eCTD v4.0 validation criterion",
                source=(
                    "FDA Specifications for eCTD v4.0 Validation Criteria v1.7 "
                    "(US-eCTD4-505); ICH eCTD v4.0 Implementation Guide v1.7, section 9.2.5"
                ),
                technical_detail=(
                    f"application_id={app_id}; context_code={context_code}; "
                    f"keyword_pairs={keyword_pairs}; priority={priority}; "
                    f"resolution_order_most_recent_sequence_then_document_title={titles}"
                ),
            ))

    if unevaluable:
        return RuleHandlerOutcome(
            "not_evaluable",
            findings=tuple(findings),
            detail=(
                "US-eCTD4-505 could not resolve every supplied Context of Use record: "
                + " | ".join(unevaluable)
            ),
        )
    return findings


FDA_V4_REGIONAL_IG_OID = "2.16.840.1.113883.3.989.5.1.2.2.1.18.6"


def validate_fda_v4_criterion_558(root: str | Path) -> list[Finding] | None:
    """Check each local v4 submissionunit.xml for the FDA regional IG OID.

    None means the message file is absent and this criterion could not be
    evaluated. An unreadable or malformed message raises so the rule engine
    records a failed execution rather than a false pass.
    """
    package_root = Path(root).resolve()
    messages = sorted(
        path for path in package_root.rglob("*")
        if path.is_file() and not path.is_symlink()
        and path.name.casefold() == "submissionunit.xml"
    )
    if not messages:
        return None

    findings: list[Finding] = []
    xpath = (
        "//*[local-name()='receiver']"
        "/*[local-name()='device']"
        "/*[local-name()='id']"
        "/*[local-name()='item'][@root=$oid]"
    )
    for message_path in messages:
        try:
            document = etree.parse(str(message_path), _safe_xml_parser())
            regional_ids = document.xpath(xpath, oid=FDA_V4_REGIONAL_IG_OID)
        except (etree.XMLSyntaxError, OSError, etree.XPathError) as exc:
            raise ValueError(
                f"Could not inspect FDA message header in "
                f"{_relative_path(message_path, package_root)}: {exc}"
            ) from exc
        if not regional_ids:
            relative = _relative_path(message_path, package_root)
            findings.append(Finding(
                rule_id="US-eCTD4-558",
                severity="ERROR",
                message=(
                    "FDA validation criterion US-eCTD4-558 (High Error): "
                    "the message header does not contain the FDA Regional "
                    "Implementation Guide OID in receiver.device.id.item."
                ),
                path=relative,
                recommendation=(
                    "Add the FDA Regional Implementation Guide OID "
                    f"{FDA_V4_REGIONAL_IG_OID} under receiver.device.id.item "
                    "in the submissionunit.xml message header."
                ),
                category="Regulatory rule",
                technical_detail=(
                    "The check compares the item@root value. It does not "
                    "validate identifierName or the separate ICH IG OID."
                ),
            ))
    return findings


def validate_fda_criterion_2(submission_root: str | Path) -> list[Finding]:
    """Independently pre-check FDA eCTD v3.2.2 criterion 2.

    The selected root is expected to contain four-digit sequence folders.
    Each detected sequence folder is checked for its us-regional.xml file.
    This is a local presence check only; it does not validate the XML, DTD,
    sequence metadata, or the FDA submission as a whole.
    """
    root = Path(submission_root).resolve()
    try:
        sequence_dirs = sorted((
            path for path in root.iterdir()
            if path.is_dir() and not path.is_symlink()
            and SEQUENCE_NAME.fullmatch(path.name)
        ), key=lambda path: int(path.name))
    except OSError as exc:
        return [Finding(
            rule_id="FDA-CRIT-0002", severity="WARNING",
            message=f"FDA criterion 2 pre-check could not inspect the submission root: {exc}",
            path=".", recommendation="Check folder permissions and retry the pre-check.",
        )]

    findings: list[Finding] = []
    for sequence_dir in sequence_dirs:
        regional_backbone = sequence_dir / "us-regional.xml"
        if not regional_backbone.is_file():
            findings.append(Finding(
                rule_id="FDA-CRIT-0002", severity="ERROR",
                message=("FDA validation criterion 2 (High): sequence is missing the required us-regional.xml file."),
                path=_relative_path(regional_backbone, root),
                recommendation=("Confirm this is an FDA eCTD v3.2.2 submission using US Regional DTD 3.3, then include the correct us-regional.xml in this sequence."),
            ))
    return findings

def _validate_fda_v4_502_profile(context):
    package_path = context.options.get("fda_cv_package_path")
    if not package_path:
        return None
    message_files = sorted(
        path for path in context.submission_root.rglob("submissionunit.xml")
        if path.is_file() and not path.is_symlink()
    )
    if not message_files:
        return RuleHandlerOutcome(
            "not_evaluable", detail="No submissionunit.xml was found; US-eCTD4-502 could not be evaluated."
        )
    findings = []
    applicable_files = 0
    non_applicable_files = 0
    for message_file in message_files:
        result = validate_us_ectd4_502(message_file, package_path)
        if result is None:
            non_applicable_files += 1
            continue
        applicable_files += 1
        for item in result:
            findings.append(Finding(
                rule_id=item.rule_id,
                severity="ERROR",
                message=item.message,
                path=_relative_path(message_file, context.submission_root),
                recommendation="Correct the Submission Unit Type or Submission Type using the active FDA Regional CV v1.2 compatibility table.",
                category="FDA eCTD v4.0 validation criterion",
                source="FDA Regional Controlled Vocabulary package v1.2",
                technical_detail=f"criterion_severity={item.severity}; xml_path={item.path}",
            ))
    if applicable_files == 0:
        return RuleHandlerOutcome(
            "not_applicable",
            detail=f"No FDA CL13 message was found among {non_applicable_files} submissionunit.xml file(s); criterion 502 was not evaluated.",
        )
    return findings


def _validate_fda_v4_508_profile(context):
    package_path = context.options.get("fda_cv_package_path")
    if not package_path:
        return None
    message_files = sorted(
        path for path in context.submission_root.rglob("submissionunit.xml")
        if path.is_file() and not path.is_symlink()
    )
    if not message_files:
        return RuleHandlerOutcome("not_evaluable", detail="No submissionunit.xml was found; US-eCTD4-508 could not be evaluated.")
    findings = []
    applicable = 0
    non_applicable = 0
    for message_file in message_files:
        result = validate_us_ectd4_508(message_file, package_path)
        if result is None:
            non_applicable += 1
            continue
        if isinstance(result, RuleHandlerOutcome):
            return result
        applicable += 1
        for item in result:
            findings.append(Finding(
                rule_id=item.rule_id,
                severity="ERROR",
                message=item.message,
                path=_relative_path(message_file, context.submission_root),
                recommendation="Use an FDA Submission Type permitted for the linked FDA Application Type, as specified in the active FDA Technical Conformance Guide Table 2.",
                category="FDA eCTD v4.0 validation criterion",
                source="FDA eCTD v4.0 Technical Conformance Guide v1.5, Appendix A, Table 2; FDA eCTD v4.0 Validation Criteria v1.7, US-eCTD4-508",
                technical_detail=f"criterion_severity={item.severity}; xml_path={item.path}",
            ))
    if applicable == 0:
        return RuleHandlerOutcome("not_applicable", detail=f"No FDA Submission Type code was found among {non_applicable} submissionunit.xml file(s).")
    return findings



FDA_ECTD_V4_VALID_FILE_EXTENSIONS = frozenset({
    ".pdf", ".doc", ".docx", ".txt", ".xls", ".xlsx",
    ".bmp", ".gif", ".jpg", ".jpeg", ".png",
    ".au", ".avi", ".flv", ".fla", ".f4v", ".mpg", ".mpeg",
    ".mp2", ".mp3", ".mp4", ".swf", ".wav", ".wma", ".wmv",
    ".css", ".dtd", ".htm", ".html", ".xml", ".xsd", ".xsl",
    ".csv", ".svg", ".xpt", ".zip",
    ".cmp", ".cmpx", ".cmpz", ".wks", ".wksx", ".wksz",
    ".lbr", ".lbrx", ".lbrz", ".mdb", ".pbk", ".opd", ".psd", ".spd",
    ".gpsqlite", ".gpproject", ".gpsettings", ".c", ".cpp", ".m", ".mat",
    ".rmd", ".phxproj", ".py", ".jl", ".pumascp", ".cas", ".dat",
    ".pksim5", ".mbp3", ".pkml", ".json", ".mlxtran", ".mlxproperties",
    ".pkx", ".pkxproperties", ".smlx", ".smlxproperties", ".syc",
    ".datxplore", ".lua", ".sas", ".r", ".ctl", ".jmd", ".qmd",
    ".rds", ".rdb", ".rdx", ".rdata", ".rda", ".md", ".rd", ".sdf",
})


def validate_fda_v4_criterion_527(submission_root: str | Path):
    """Warn for package files without a file extension accepted by FDA v9.3.

    This is a package-level extension allow-list check only. It does not
    validate file contents, media signatures, location permissions, or
    application-specific permissible uses in the FDA file-format table.
    """
    root = Path(submission_root).resolve()
    if not root.is_dir():
        return RuleHandlerOutcome(
            "not_evaluable",
            detail="The selected package root is not a directory; US-eCTD4-527 was not evaluated.",
        )
    try:
        package_files = sorted(
            (
                path for path in root.rglob("*")
                if not path.is_symlink() and path.is_file()
            ),
            key=lambda path: path.as_posix().casefold(),
        )
    except OSError as exc:
        raise ValueError(f"Could not inspect US-eCTD4-527 package files: {exc}") from exc

    if not package_files:
        return RuleHandlerOutcome(
            "not_evaluable",
            detail="No regular package files were found; US-eCTD4-527 could not be evaluated.",
        )

    findings: list[Finding] = []
    for path in package_files:
        extension = path.suffix.casefold()
        if extension in FDA_ECTD_V4_VALID_FILE_EXTENSIONS:
            continue
        relative = _relative_path(path, root)
        observed = extension if extension else "(no extension)"
        findings.append(Finding(
            rule_id="US-eCTD4-527",
            severity="WARNING",
            message=(
                "FDA validation criterion US-eCTD4-527 (Warning): "
                f"file '{relative}' has no extension or an extension "
                "not listed in the FDA eCTD File Format Specification v9.3."
            ),
            path=relative,
            recommendation=(
                "Use a file extension listed in the FDA Specification for "
                "File Format Types Using eCTD Specifications v9.3, or obtain "
                "FDA guidance before submitting a non-listed format."
            ),
            category="FDA eCTD v4.0 validation criterion",
            source="FDA Specification for File Format Types Using eCTD Specifications v9.3",
            technical_detail=f"observed_extension={observed}; comparison=case-insensitive suffix allow-list",
        ))
    return findings



def validate_fda_v4_criterion_528(submission_root: str | Path):
    """Warn for empty directories in the selected FDA eCTD v4.0 package.

    The selected package root is included in the inspection. Symlinks are
    ignored and are never traversed. A directory is empty when it contains no
    regular file or real subdirectory.
    """
    root = Path(submission_root).resolve()
    if not root.is_dir():
        return RuleHandlerOutcome(
            "not_evaluable",
            detail="The selected package root is not a directory; US-eCTD4-528 was not evaluated.",
        )

    try:
        directories = [root]
        directories.extend(
            path for path in root.rglob("*")
            if not path.is_symlink() and path.is_dir()
        )
        findings: list[Finding] = []
        for directory in sorted(directories, key=lambda path: path.as_posix().casefold()):
            try:
                entries = list(directory.iterdir())
            except OSError as exc:
                raise ValueError(
                    f"Could not inspect US-eCTD4-528 directory "
                    f"{_relative_path(directory, root)}: {exc}"
                ) from exc
            has_package_child = any(
                not entry.is_symlink() and (entry.is_file() or entry.is_dir())
                for entry in entries
            )
            if has_package_child:
                continue
            relative = "." if directory == root else _relative_path(directory, root)
            findings.append(Finding(
                rule_id="US-eCTD4-528",
                severity="WARNING",
                message=(
                    "FDA validation criterion US-eCTD4-528 (Warning): "
                    f"folder '{relative}' contains no files or subfolders."
                ),
                path=relative,
                recommendation=(
                    "Remove the empty folder from the submission package, "
                    "or add the intended file or subfolder before submission."
                ),
                category="FDA eCTD v4.0 validation criterion",
                source="FDA Specifications for eCTD v4.0 Validation Criteria v1.7, US-eCTD4-528",
                technical_detail=(
                    "Only regular files and non-symlink subdirectories count "
                    "as package contents; symlinks are not followed."
                ),
            ))
        return findings
    except OSError as exc:
        raise ValueError(f"Could not inspect US-eCTD4-528 package folders: {exc}") from exc



def validate_fda_v4_criterion_529(submission_root: str | Path):
    """Warn when a package PDF cannot be opened and its page contents processed."""
    root = Path(submission_root).resolve()
    if not root.is_dir():
        return RuleHandlerOutcome(
            "not_evaluable",
            detail="The selected package root is not a directory; US-eCTD4-529 was not evaluated.",
        )
    try:
        from pypdf import PdfReader
    except ImportError as exc:
        return RuleHandlerOutcome(
            "not_evaluable",
            detail=f"PDF processing dependency pypdf is unavailable: {exc}",
        )

    try:
        pdf_files = sorted(
            (
                path for path in root.rglob("*")
                if not path.is_symlink() and path.is_file()
                and path.suffix.casefold() == ".pdf"
            ),
            key=lambda path: path.as_posix().casefold(),
        )
    except OSError as exc:
        raise ValueError(f"Could not inspect US-eCTD4-529 PDF files: {exc}") from exc

    if not pdf_files:
        return RuleHandlerOutcome(
            "not_applicable",
            detail="No PDF files were found in the selected package.",
        )

    findings: list[Finding] = []
    unevaluable_encrypted: list[str] = []
    for path in pdf_files:
        relative = _relative_path(path, root)
        try:
            with path.open("rb") as stream:
                reader = PdfReader(stream, strict=False)
                if reader.is_encrypted and reader.decrypt("") == 0:
                    # Password-protected PDFs are handled by the separate
                    # US-eCTD4-535 criterion, not mislabeled as corrupt here.
                    unevaluable_encrypted.append(relative)
                    continue
                pages = reader.pages
                if len(pages) == 0:
                    raise ValueError("PDF contains no pages")
                for page in pages:
                    page.get_contents()
                    page.extract_text()
        except Exception as exc:
            findings.append(Finding(
                rule_id="US-eCTD4-529",
                severity="WARNING",
                message=(
                    "FDA validation criterion US-eCTD4-529 (Warning): "
                    f"PDF contents could not be processed for '{relative}'."
                ),
                path=relative,
                recommendation=(
                    "Regenerate or replace the PDF with a valid, readable "
                    "document and include the corrected file in a subsequent sequence."
                ),
                category="FDA eCTD v4.0 validation criterion",
                source="FDA Specifications for eCTD v4.0 Validation Criteria v1.7, US-eCTD4-529",
                technical_detail=f"PDF processing error: {type(exc).__name__}: {exc}",
            ))

    if unevaluable_encrypted:
        return RuleHandlerOutcome(
            "not_evaluable",
            findings=tuple(findings),
            detail=(
                "Password-protected PDF contents were not evaluated by US-eCTD4-529 "
                "because they require the separate password-protection check "
                f"(US-eCTD4-535): {', '.join(unevaluable_encrypted)}"
            ),
        )
    return findings




def validate_fda_v4_criterion_532(submission_root: str | Path):
    """Warn when a package PDF uses a version outside FDA PDF Specifications v4.1."""
    root = Path(submission_root).resolve()
    if not root.is_dir():
        return RuleHandlerOutcome(
            "not_evaluable",
            detail="The selected package root is not a directory; US-eCTD4-532 was not evaluated.",
        )
    try:
        from pypdf import PdfReader
    except ImportError as exc:
        return RuleHandlerOutcome(
            "not_evaluable",
            detail=f"PDF version inspection dependency pypdf is unavailable: {exc}",
        )

    try:
        pdf_files = sorted(
            (
                path for path in root.rglob("*")
                if not path.is_symlink() and path.is_file()
                and path.suffix.casefold() == ".pdf"
            ),
            key=lambda path: path.as_posix().casefold(),
        )
    except OSError as exc:
        raise ValueError(f"Could not inspect US-eCTD4-532 PDF files: {exc}") from exc

    if not pdf_files:
        return RuleHandlerOutcome(
            "not_applicable",
            detail="No PDF files were found in the selected package.",
        )

    allowed_versions = {"1.4", "1.5", "1.6", "1.7"}
    findings: list[Finding] = []
    unevaluable: list[str] = []
    for path in pdf_files:
        relative = _relative_path(path, root)
        try:
            with path.open("rb") as stream:
                reader = PdfReader(stream, strict=False)
                if reader.is_encrypted:
                    # Password-protected files belong to US-eCTD4-535.
                    unevaluable.append(relative)
                    continue
                header = str(reader.pdf_header or "")
                header_match = re.fullmatch(r"%PDF-(\d+\.\d+)", header.strip())
                catalog = reader.trailer.get("/Root")
                catalog_version = None
                if catalog is not None:
                    raw_version = catalog.get("/Version")
                    if raw_version is not None:
                        catalog_version = str(raw_version).lstrip("/")
                effective_version = catalog_version or (
                    header_match.group(1) if header_match else None
                )
                if effective_version is None or not re.fullmatch(r"\d+\.\d+", effective_version):
                    unevaluable.append(relative)
                    continue
                if effective_version not in allowed_versions:
                    findings.append(Finding(
                        rule_id="US-eCTD4-532",
                        severity="WARNING",
                        message=(
                            "FDA validation criterion US-eCTD4-532 (Warning): "
                            f"PDF '{relative}' uses version {effective_version}, "
                            "outside the accepted PDF 1.4 through 1.7 range."
                        ),
                        path=relative,
                        recommendation=(
                            "Create the document using PDF 1.4 through 1.7, or "
                            "PDF/A-1 or PDF/A-2 as specified by FDA PDF Specifications v4.1."
                        ),
                        category="FDA eCTD v4.0 validation criterion",
                        source="FDA Portable Document Format (PDF) Specifications v4.1, VERSION section",
                        technical_detail=(
                            f"Effective PDF version: {effective_version}; "
                            "accepted base PDF versions: 1.4, 1.5, 1.6 and 1.7."
                        ),
                    ))
        except Exception as exc:
            unevaluable.append(f"{relative} ({type(exc).__name__})")

    if unevaluable:
        return RuleHandlerOutcome(
            "not_evaluable",
            findings=tuple(findings),
            detail=(
                "PDF version could not be determined for: " + ", ".join(unevaluable)
                + ". Password-protected PDFs require the separate US-eCTD4-535 check."
            ),
        )
    return findings


def validate_fda_v4_criterion_530(submission_root: str | Path):
    """Warn when a used non-standard PDF font has no embedded font program."""
    root = Path(submission_root).resolve()
    if not root.is_dir():
        return RuleHandlerOutcome(
            "not_evaluable",
            detail="The selected package root is not a directory; US-eCTD4-530 was not evaluated.",
        )
    try:
        from pypdf import PdfReader
        from pypdf.generic import ContentStream
    except ImportError as exc:
        return RuleHandlerOutcome(
            "not_evaluable",
            detail=f"PDF font inspection dependency is unavailable: {exc}",
        )

    standard_font_names = {
        "timesnewroman", "timesnewromanmt", "timesnewromanpsmt",
        "timesnewromanpsboldmt", "timesnewromanpsitalicmt",
        "timesnewromanpsbolditalicmt", "arial", "arialmt", "arialbold",
        "arialboldmt", "arialitalic", "arialitalicmt", "arialbolditalic",
        "arialbolditalicmt", "couriernew", "couriernewpsmt",
        "couriernewpsboldmt", "couriernewpsitalicmt",
        "couriernewpsbolditalicmt", "symbol", "zapfdingbats",
    }

    def resolve_pdf_object(value):
        getter = getattr(value, "get_object", None)
        return getter() if callable(getter) else value

    def is_standard_font(base_font: str) -> bool:
        name = base_font.lstrip("/")
        name = re.sub(r"^[A-Z]{6}\+", "", name)
        normalized = re.sub(r"[^a-z0-9]", "", name.casefold())
        return normalized in standard_font_names

    def has_embedded_font_program(font) -> bool:
        font = resolve_pdf_object(font)
        if str(font.get("/Subtype", "")) == "/Type3":
            # Type 3 glyph programs are stored as CharProcs in the PDF.
            return font.get("/CharProcs") is not None
        candidates = [font]
        descendants = resolve_pdf_object(font.get("/DescendantFonts", [])) or []
        candidates.extend(resolve_pdf_object(item) for item in descendants)
        for candidate in candidates:
            descriptor = resolve_pdf_object(candidate.get("/FontDescriptor"))
            if descriptor is None:
                continue
            for key in ("/FontFile", "/FontFile2", "/FontFile3"):
                stream = resolve_pdf_object(descriptor.get(key))
                if stream is None:
                    continue
                try:
                    if stream.get_data():
                        return True
                except Exception:
                    continue
        return False

    try:
        pdf_files = sorted(
            (
                path for path in root.rglob("*")
                if not path.is_symlink() and path.is_file()
                and path.suffix.casefold() == ".pdf"
            ),
            key=lambda path: path.as_posix().casefold(),
        )
    except OSError as exc:
        raise ValueError(f"Could not inspect US-eCTD4-530 PDF files: {exc}") from exc

    if not pdf_files:
        return RuleHandlerOutcome(
            "not_applicable",
            detail="No PDF files were found in the selected package.",
        )

    findings: list[Finding] = []
    unevaluable: list[str] = []
    for path in pdf_files:
        relative = _relative_path(path, root)
        try:
            with path.open("rb") as stream:
                reader = PdfReader(stream, strict=False)
                if reader.is_encrypted and reader.decrypt("") == 0:
                    unevaluable.append(f"{relative}: password protected")
                    continue
                reported_fonts: set[str] = set()
                for page_number, page in enumerate(reader.pages, start=1):
                    contents = page.get_contents()
                    if contents is None:
                        continue
                    visited_forms: set[int] = set()

                    def inspect_content(content_object, resources):
                        resources = resolve_pdf_object(resources) or {}
                        content_stream = ContentStream(content_object, reader)
                        for operands, operator in content_stream.operations:
                            if operator == b"Tf" and operands:
                                resource_name = str(operands[0])
                                font_resources = resolve_pdf_object(resources.get("/Font")) or {}
                                font_object = font_resources.get(resource_name)
                                if font_object is None:
                                    unevaluable.append(
                                        f"{relative}: page {page_number}, missing font resource {resource_name}"
                                    )
                                    continue
                                font = resolve_pdf_object(font_object)
                                base_font_value = font.get("/BaseFont")
                                if base_font_value is None:
                                    unevaluable.append(
                                        f"{relative}: page {page_number}, font {resource_name} has no BaseFont"
                                    )
                                    continue
                                base_font = str(base_font_value)
                                if is_standard_font(base_font) or has_embedded_font_program(font):
                                    continue
                                if base_font not in reported_fonts:
                                    reported_fonts.add(base_font)
                                    findings.append(Finding(
                                        rule_id="US-eCTD4-530",
                                        severity="WARNING",
                                        message=(
                                            "FDA validation criterion US-eCTD4-530 (Warning): "
                                            f"non-standard font '{base_font}' is used but has no embedded font program."
                                        ),
                                        path=relative,
                                        recommendation=(
                                            "Use an FDA standard font or fully embed the non-standard font "
                                            "in the PDF before submission."
                                        ),
                                        category="FDA eCTD v4.0 validation criterion",
                                        source="FDA Portable Document Format (PDF) Specifications v4.1",
                                        technical_detail=f"page={page_number}; font_resource={resource_name}",
                                    ))
                            elif operator == b"Do" and operands:
                                xobject_name = str(operands[0])
                                xobjects = resolve_pdf_object(resources.get("/XObject")) or {}
                                xobject = resolve_pdf_object(xobjects.get(xobject_name))
                                if xobject is None or str(xobject.get("/Subtype", "")) != "/Form":
                                    continue
                                identity = id(xobject)
                                if identity in visited_forms:
                                    continue
                                visited_forms.add(identity)
                                form_resources = resolve_pdf_object(xobject.get("/Resources")) or resources
                                inspect_content(xobject, form_resources)

                    page_resources = resolve_pdf_object(page.get("/Resources")) or {}
                    inspect_content(contents, page_resources)
        except Exception as exc:
            unevaluable.append(f"{relative}: {type(exc).__name__}: {exc}")

    if unevaluable:
        return RuleHandlerOutcome(
            "not_evaluable",
            findings=tuple(findings),
            detail="Some PDF font resources could not be evaluated: " + " | ".join(unevaluable),
        )
    return findings


_PMDA_DELEGATED_RULE_IDS = frozenset(
    {"JP-ECTD4-CV-001"} | {f"JP-eCTD4-{number}" for number in range(143, 151)}
)


def _label_delegated_pmda_rules(engine_result):
    """Show rules evaluated inside the PMDA CV pre-check as delegated, not unhandled.

    "delegated" never means passed: the parent status and this rule's own
    finding count are reported so a reviewer can inspect what happened.
    """
    parent = next(
        (item for item in engine_result.executions if item.rule_id == "JP-ECTD4-CV-PRECHECK"),
        None,
    )
    if parent is None:
        return list(engine_result.executions)
    labelled = []
    for item in engine_result.executions:
        if item.status == "skipped_no_handler" and item.rule_id in _PMDA_DELEGATED_RULE_IDS:
            count = sum(f.rule_id == item.rule_id for f in engine_result.findings)
            item = replace(
                item, status="delegated", execution_mode="delegated", finding_count=count,
                detail=(
                    f"Evaluated within JP-ECTD4-CV-PRECHECK (status: {parent.status}). "
                    "Zero findings is not a pass claim."
                ),
            )
        labelled.append(item)
    return labelled


def validate_submission(
    root: str | Path,
    xsd_path: str | Path | None = None,
    xsd_target: str | Path | None = None,
    include_fda_criterion_2: bool = False,
    include_eu_m1_precheck: bool = False,
    eu_dtd_path: str | Path | None = None,
    v3_dtd_path: str | Path | None = None,
    stf_dtd_path: str | Path | None = None,
    profile_path: str | Path | None = None,
    execution_log: list[dict[str, str | int]] | None = None,
    fda_cv_package_path: str | Path | None = None,
    jp_cv_package_path: str | Path | None = None,
    ich_cv_package_path: str | Path | None = None,
    jp_application_date: str | None = None,
    jp_validation_mode: str = "all",
    jp_ectd_type: str | None = None,
    ich_v4_schema_file: str | Path | None = None,
    ich_v4_schema_package_root: str | Path | None = None,
    as_of_date: str | None = None,
    fda_history_manifest_path: str | Path | None = None,
    fda_application_history=None,
    fda_application_messages=None,
    fda_approved_label_baseline_path: str | Path | None = None,
    application_type: str | None = None,
    fda_submission_purpose: str | None = None,
    fda_center: str | None = None,
) -> list[Finding]:
    """Run implemented checks on a submission folder.

    XSD validation is run only when both a local schema and a specific XML
    target are supplied. An optional YAML profile executes registered rules
    and can populate execution_log with a rule-coverage ledger. FDA v4
    criteria 560/561 require an explicitly supplied, successfully admitted
    application-history manifest; without it those history-wide rules return
    not_evaluable rather than scanning an unverified local folder tree.
    """
    inventory = scan_submission(root)
    selected_profile = load_profile(profile_path) if profile_path is not None else None
    findings: list[Finding] = []

    if not inventory.files:
        findings.append(
            Finding(
                rule_id="PKG-001",
                severity="WARNING",
                message="The selected folder contains no files.",
                path=".",
                recommendation="Select the submission package root and verify its contents.",
            )
        )
        # Continue inspecting directories even when the package has no files.
        # Empty sequence folders are meaningful structural findings.
    
    for xml_file in inventory.xml_files:
        findings.extend(validate_xml_file(xml_file, inventory.root))

    # The four-digit sequence/index.xml checks below are specific to the
    # v3.2.2 package model. Do not apply them to a selected v4.0 profile.
    use_v3_package_checks = (
        selected_profile is None or selected_profile.ectd_version == "3.2.2"
    )
    if use_v3_package_checks:
        findings.extend(validate_v3_package(inventory.root))
        if v3_dtd_path is not None:
            findings.extend(validate_v3_index_dtd(inventory.root, v3_dtd_path))
        if stf_dtd_path is not None:
            findings.extend(validate_stf_documents(inventory.root, stf_dtd_path))
        for index_file in inventory.files:
            if index_file.name.lower() == "index.xml":
                findings.extend(_check_leaf_references(index_file, inventory.root))
        findings.extend(_check_sequence_structure(inventory.root, inventory.directories))

    if (
        include_fda_criterion_2
        and (selected_profile is None or selected_profile.ectd_version == "3.2.2")
    ):
        findings.extend(validate_fda_criterion_2(inventory.root))

    if (
        include_eu_m1_precheck
        and (selected_profile is None or selected_profile.ectd_version == "3.2.2")
    ):
        findings.extend(validate_eu_module_1(inventory.root, eu_dtd_path))

    if selected_profile is not None:
        def _pmda_sequence_scope(sequence_folders: list[Path], mode: str) -> list[Path]:
            if mode not in {"all", "latest"}:
                raise ValueError("jp_validation_mode must be 'all' or 'latest'.")
            ordered = sorted(sequence_folders, key=lambda item: int(item.name))
            return ordered[-1:] if mode == "latest" else ordered

        def _eu_presence(context):
            return [
                item for item in validate_eu_module_1(context.submission_root)
                if item.rule_id == "EU-M1-001"
            ]

        def _eu_dtd(context, rule_id):
            selected_dtd = context.options.get("eu_dtd_path")
            if selected_dtd is None:
                return None
            try:
                _load_local_dtd(selected_dtd)
            except (etree.DTDParseError, etree.XMLSyntaxError, OSError) as exc:
                return [Finding(
                    rule_id=rule_id, severity="WARNING",
                    message=f"EU regional DTD conformance was not run because the selected DTD could not be loaded: {exc}",
                    path=str(selected_dtd),
                    recommendation="Correct the selected DTD package and rerun the EU profile.",
                    category="DTD validation setup",
                    source="Selected local EU DTD",
                    technical_detail=str(exc),
                )]
            return [
                item for item in validate_eu_module_1(
                    context.submission_root, selected_dtd
                )
                if item.rule_id == rule_id
            ]

        def _load_dtd(context):
            selected_dtd = context.options.get("eu_dtd_path")
            if selected_dtd is None:
                return None
            try:
                _load_local_dtd(selected_dtd)
            except (etree.DTDParseError, etree.XMLSyntaxError, OSError) as exc:
                return [Finding(
                    rule_id="DTD-001", severity="ERROR",
                    message=f"The selected local EU DTD could not be loaded: {exc}",
                    path=str(selected_dtd),
                    recommendation="Check the DTD syntax and retain all companion modules at their relative paths.",
                    category="DTD package",
                    source="Selected local EU DTD",
                    technical_detail=str(exc),
                )]
            return []

        def _ich_v4_schema_precheck(context):
            schema_file = context.options.get("ich_v4_schema_file")
            package_root = context.options.get("ich_v4_schema_package_root")
            if schema_file is None or package_root is None:
                return RuleHandlerOutcome(
                    "not_evaluable",
                    detail="The ICH eCTD v4.0 schema check requires both the complete local schema-package root and an explicitly selected message XSD.",
                )
            try:
                from .v4.schema import inspect_schema_package, load_v4_schema, validate_v4_message
                package = inspect_schema_package(package_root)
                selected_schema = load_v4_schema(schema_file, package_root=package.root)
            except (OSError, ValueError) as exc:
                return RuleHandlerOutcome(
                    "not_evaluable",
                    detail=f"The selected ICH v4.0 schema package could not be loaded safely: {type(exc).__name__}: {exc}",
                )
            try:
                sequence_folders = sorted(
                    (child for child in context.submission_root.iterdir()
                     if child.is_dir() and not child.is_symlink() and child.name.isdigit()),
                    key=lambda child: int(child.name),
                )
            except OSError as exc:
                return RuleHandlerOutcome("not_evaluable", detail=f"Submission root could not be enumerated: {exc}")
            if not sequence_folders and context.submission_root.name.isdigit():
                sequence_folders = [context.submission_root]
            message_files = [
                folder / "submissionunit.xml" for folder in sequence_folders
                if (folder / "submissionunit.xml").is_file() and not (folder / "submissionunit.xml").is_symlink()
            ]
            if not message_files:
                return RuleHandlerOutcome(
                    "not_evaluable",
                    detail="No regular submissionunit.xml messages were found in numeric sequence folders.",
                )
            produced = []
            for message_file in message_files:
                for detail in validate_v4_message(message_file, selected_schema):
                    try:
                        relative = str(message_file.resolve().relative_to(context.submission_root))
                    except ValueError:
                        relative = str(message_file)
                    produced.append(Finding(
                        rule_id="eCTD4-002",
                        severity="ERROR",
                        message=f"Message is not valid against the selected ICH RPS schema: {detail}",
                        path=relative,
                        recommendation="Correct the eCTD v4.0 message against the exact ICH schema release selected for this regional profile.",
                        category="ICH eCTD v4.0 message schema",
                        source="ICH eCTD v4.0 Implementation Guide package; operator-selected local schema package",
                    ))
            return produced

        def _pmda_package_precheck(context):
            try:
                numeric_children = [
                    path for path in context.submission_root.iterdir()
                    if path.is_dir() and not path.is_symlink() and path.name.isdigit()
                ]
            except OSError:
                return RuleHandlerOutcome(
                    "not_evaluable",
                    detail="The selected PMDA package root could not be enumerated.",
                )
            if numeric_children:
                sequence_folders = numeric_children
            elif (
                context.submission_root.name.isdigit()
                and any((context.submission_root / name).exists()
                        for name in ("submissionunit.xml", "sha256.txt", "m1", "m2", "m3", "m4", "m5"))
            ):
                sequence_folders = [context.submission_root]
            else:
                sequence_folders = []
            if not sequence_folders:
                return RuleHandlerOutcome(
                    "not_evaluable",
                    detail="No numeric Submission Unit folder was found under the selected PMDA package root.",
                )
            try:
                sequence_folders = _pmda_sequence_scope(
                    sequence_folders, context.options.get("jp_validation_mode", "all")
                )
            except ValueError as exc:
                return RuleHandlerOutcome("not_evaluable", detail=str(exc))
            produced: list[Finding] = []
            for sequence_folder in sequence_folders:
                message_file = sequence_folder / "submissionunit.xml"
                for item in validate_pmda_jp_v4_package(
                    context.submission_root, message_file
                ):
                    try:
                        finding_path = str(
                            Path(item.path).resolve().relative_to(context.submission_root)
                        ) if item.path else "."
                    except ValueError:
                        finding_path = item.path or "."
                    produced.append(Finding(
                        rule_id=item.rule_id,
                        severity=item.severity.upper(),
                        message=item.message,
                        path=finding_path,
                        recommendation="Review the PMDA Japan eCTD v4 package rule and correct the identified file or reference.",
                        category=item.category,
                        source="PMDA Japan eCTD v4 domestic checklist v1.6.0.0",
                    ))
            return produced

        def _pmda_cv_precheck(context):
            jp_path = context.options.get("jp_cv_package_path")
            ich_path = context.options.get("ich_cv_package_path")
            if jp_path is None or ich_path is None:
                return RuleHandlerOutcome(
                    "not_evaluable",
                    detail="PMDA CV validation requires both the official Japan CV package and the ICH CV package paths.",
                )
            try:
                from .v4.jp_cv_package import (
                    load_pmda_japan_cv_package,
                    validate_pmda_japan_cv_message,
                    validate_pmda_context_keyword_matrix,
                )
                from .v4.ich_cv_package import load_ich_cv_package
                jp_package = load_pmda_japan_cv_package(jp_path)
                ich_package = load_ich_cv_package(ich_path)
            except Exception as exc:
                return RuleHandlerOutcome(
                    "not_evaluable",
                    detail=f"PMDA/ICH CV package could not be loaded: {type(exc).__name__}: {exc}",
                )

            try:
                numeric_children = [
                    child for child in context.submission_root.iterdir()
                    if child.is_dir() and not child.is_symlink() and child.name.isdigit()
                ]
            except OSError:
                return RuleHandlerOutcome(
                    "not_evaluable",
                    detail="The selected PMDA package root could not be enumerated for CV validation.",
                )
            if numeric_children:
                sequence_folders = numeric_children
            elif (
                context.submission_root.name.isdigit()
                and (context.submission_root / "submissionunit.xml").is_file()
            ):
                sequence_folders = [context.submission_root]
            else:
                sequence_folders = []
            if not sequence_folders:
                return RuleHandlerOutcome(
                    "not_evaluable",
                    detail="No numeric Submission Unit folder with submissionunit.xml was found for PMDA CV validation.",
                )
            try:
                sequence_folders = _pmda_sequence_scope(
                    sequence_folders, context.options.get("jp_validation_mode", "all")
                )
            except ValueError as exc:
                return RuleHandlerOutcome("not_evaluable", detail=str(exc))

            produced: list[Finding] = []
            evaluated = 0
            for sequence_folder in sequence_folders:
                message_file = sequence_folder / "submissionunit.xml"
                if not message_file.is_file() or message_file.is_symlink():
                    continue
                try:
                    cv_findings = validate_pmda_japan_cv_message(
                        message_file, jp_package, application_date=jp_application_date
                    )
                    xml_root = etree.parse(str(message_file), _safe_xml_parser()).getroot()
                    matrix_findings = validate_pmda_context_keyword_matrix(
                        xml_root, jp_package, ich_package,
                        ectd_type=context.options.get("jp_ectd_type"),
                    )
                except (OSError, ValueError, etree.XMLSyntaxError) as exc:
                    produced.append(Finding(
                        rule_id="JP-CV-PRECHECK-001",
                        severity="ERROR",
                        message=f"PMDA CV pre-check could not evaluate submissionunit.xml: {type(exc).__name__}: {exc}",
                        path=str(message_file),
                        recommendation="Correct the message/package input and rerun the Japan CV pre-check.",
                        category="PMDA CV pre-check setup",
                        source="PMDA Japan eCTD v4 domestic package v1.6.0.5",
                    ))
                    continue
                evaluated += 1
                for item in (*cv_findings, *matrix_findings):
                    produced.append(Finding(
                        rule_id=item.rule_id,
                        severity=item.severity.upper(),
                        message=item.message,
                        path=item.path,
                        recommendation="Review the PMDA controlled-vocabulary or Context of Use keyword requirement and correct the message.",
                        category="PMDA CV / Context of Use",
                        source="PMDA Japan eCTD v4 domestic package v1.6.0.5",
                    ))
            if evaluated == 0:
                return RuleHandlerOutcome(
                    "not_evaluable",
                    detail="No regular submissionunit.xml message was available for PMDA CV validation.",
                )
            return produced

        def _fda_history_gated(context, handler):
            manifest_path = context.options.get("fda_history_manifest_path")
            if manifest_path is None:
                return RuleHandlerOutcome(
                    "not_evaluable",
                    detail=(
                        "FDA activity-history validation requires an explicit "
                        "fda_history_manifest_path with a complete operator-attested "
                        "application inventory. Local folder discovery alone is not "
                        "evidence of complete FDA-transmitted history."
                    ),
                )
            selected_manifest = Path(manifest_path).expanduser()
            if not selected_manifest.is_absolute():
                selected_manifest = context.submission_root / selected_manifest
            try:
                projection = load_admitted_fda_activity_projection(
                    context.submission_root, selected_manifest
                )
            except (OSError, ValueError) as exc:
                return RuleHandlerOutcome(
                    "not_evaluable",
                    detail=(
                        "FDA application history admission or normalized activity "
                        f"projection failed; history-wide checks were blocked. {exc}"
                    ),
                )
            return handler(context.submission_root, projection)

        engine_result = execute_profile(
            selected_profile,
            inventory.root,
            handlers={
                "US-eCTD4-530": lambda context: validate_fda_v4_criterion_530(context.submission_root),
                "US-eCTD4-529": lambda context: validate_fda_v4_criterion_529(context.submission_root),
                "US-eCTD4-531": lambda context: validate_fda_v4_criterion_531(context.submission_root),
                "US-eCTD4-532": lambda context: validate_fda_v4_criterion_532(context.submission_root),
                "US-eCTD4-533": lambda context: validate_fda_v4_criterion_533(context.submission_root),
                "US-eCTD4-534": lambda context: validate_fda_v4_criterion_534(context.submission_root),
                "US-eCTD4-535": lambda context: validate_fda_v4_criterion_535(context.submission_root),
                "US-eCTD4-536": lambda context: validate_fda_v4_criterion_536(context.submission_root),
                "US-eCTD4-537": lambda context: validate_fda_v4_criterion_537(context.submission_root),
                "US-eCTD4-538": lambda context: validate_fda_v4_criterion_538(context.submission_root),
                "US-eCTD4-539": lambda context: validate_fda_v4_criterion_539(context.submission_root),
                "US-eCTD4-540": lambda context: validate_fda_v4_criterion_540(context.submission_root),
                "US-eCTD4-541": lambda context: validate_fda_v4_criterion_541(context.submission_root),
                "US-eCTD4-542": lambda context: validate_fda_v4_criterion_542(context.submission_root),
                "US-eCTD4-543": lambda context: validate_fda_v4_criterion_543(context.submission_root),
                "US-eCTD4-544": lambda context: validate_fda_v4_criterion_544(context.submission_root),
                "US-eCTD4-545": lambda context: validate_fda_v4_criterion_545(context.submission_root),
                "US-eCTD4-546": lambda context: validate_fda_v4_criterion_546(context.submission_root),
                "US-eCTD4-547": lambda context: validate_fda_v4_criterion_547(context.submission_root),
                "US-eCTD4-548": lambda context: validate_fda_v4_criterion_548(context.submission_root),
                "US-eCTD4-549": lambda context: validate_fda_v4_criterion_549(context.submission_root),
                "US-eCTD4-551": lambda context: validate_fda_v4_criterion_551(context.submission_root),
                "US-eCTD4-550": lambda context: validate_fda_v4_criterion_550(context.submission_root),
                "US-eCTD4-552": lambda context: validate_fda_v4_criterion_552(context.submission_root),
                "US-eCTD4-553": lambda context: validate_fda_v4_criterion_553(context.submission_root),
                "US-eCTD4-554": lambda context: validate_fda_v4_criterion_554(context.submission_root, context.options.get("ich_cv_package_path")),
                "US-eCTD4-555": lambda context: validate_fda_v4_criterion_555(context.submission_root, context.options.get("ich_cv_package_path")),
                "US-eCTD4-556": lambda context: validate_fda_v4_criterion_556(context.submission_root),
                "US-eCTD4-519": lambda context: validate_fda_v4_criterion_519(context.submission_root, context.options.get("ich_cv_package_path"), context.options.get("fda_history_manifest_path")),
                "US-eCTD4-520": lambda context: validate_fda_v4_criterion_520(context.submission_root, context.options.get("fda_cv_package_path"), context.options.get("fda_history_manifest_path"), context.options.get("fda_approved_label_baseline_path")),
                "US-eCTD4-521": lambda context: validate_fda_v4_criterion_521(context.submission_root, context.options.get("fda_cv_package_path")),
                "US-eCTD4-525": lambda context: validate_fda_v4_criterion_525(context.submission_root),
                "US-eCTD4-526": lambda context: validate_fda_v4_criterion_526(context.submission_root, context.options.get("application_type"), context.options.get("fda_submission_purpose"), context.options.get("fda_center")),
                "US-eCTD4-522": lambda context: validate_fda_v4_criterion_522(context.submission_root, context.options.get("fda_cv_package_path")),
                "US-eCTD4-523": lambda context: validate_fda_v4_criterion_523(context.submission_root, context.options.get("fda_cv_package_path")),
                "US-eCTD4-516": lambda context: validate_fda_v4_criterion_516(
                    context.submission_root,
                    context.options.get("ich_cv_package_path"),
                    context.options.get("application_type"),
                ),
                "US-eCTD4-517": lambda context: validate_fda_v4_criterion_517(
                    context.submission_root,
                    context.options.get("ich_cv_package_path"),
                ),
                "US-eCTD4-518": lambda context: validate_fda_v4_criterion_518(
                    context.submission_root,
                    context.options.get("ich_cv_package_path"),
                ),
                "US-eCTD4-527": lambda context: validate_fda_v4_criterion_527(context.submission_root),
                "US-eCTD4-528": lambda context: validate_fda_v4_criterion_528(context.submission_root),
                "US-eCTD4-558": lambda context: validate_fda_v4_criterion_558(context.submission_root),
                "US-eCTD4-502": _validate_fda_v4_502_profile,
                "US-eCTD4-508": _validate_fda_v4_508_profile,
                "US-eCTD4-503": lambda context: validate_fda_v4_criterion_503(context.submission_root),
                "US-eCTD4-504": lambda context: validate_fda_v4_criterion_504(context.submission_root),
                "US-eCTD4-510": lambda context: validate_fda_v4_criterion_510(context.submission_root),
                "US-eCTD4-513": lambda context: validate_fda_v4_criterion_513(context.submission_root),
                "US-eCTD4-514": lambda context: validate_fda_v4_criterion_514(context.submission_root),
                "US-eCTD4-515": lambda context: validate_fda_v4_criterion_515(context.submission_root),
                "US-eCTD4-524": lambda context: validate_fda_v4_criterion_524(context.submission_root),
                "US-eCTD4-559": lambda context: validate_fda_v4_criterion_559(
                    context.submission_root,
                    history=context.options.get("fda_application_history"),
                    messages=context.options.get("fda_application_messages"),
                ),
                "US-eCTD4-507": lambda context: validate_fda_v4_criterion_507(context.submission_root),
                "US-eCTD4-509": lambda context: validate_fda_v4_criterion_509(context.submission_root),
                "US-eCTD4-560": lambda context: _fda_history_gated(context, evaluate_fda_v4_criterion_560),
                "US-eCTD4-561": lambda context: _fda_history_gated(context, evaluate_fda_v4_criterion_561),
                "US-eCTD4-563": lambda context: _fda_history_gated(context, evaluate_fda_v4_criterion_563),
                "FDA-FC-ALIAS-001": lambda context: _fda_history_gated(context, evaluate_fda_forward_compatibility_legacy_alias),
                "US-eCTD4-505": lambda context: validate_fda_v4_criterion_505(context.submission_root),
                "FDA-CRIT-0002": lambda context: validate_fda_criterion_2(context.submission_root),
                "FDA-CRIT-0004": lambda context: validate_fda_criterion_4(context.submission_root),
                "FDA-CRIT-1306": lambda context: validate_fda_criterion_1306(
                    context.submission_root
                ),
                "EU-M1-001": _eu_presence,
                "DTD-001": _load_dtd,
                "DTD-002": lambda context: _eu_dtd(context, "DTD-002"),
                "ICH-ECTD4-MSG-001": _ich_v4_schema_precheck,
                "JP-ECTD4-MSG-001": _ich_v4_schema_precheck,
                "JP-ECTD4-PKG-PRECHECK": _pmda_package_precheck,
                "JP-ECTD4-CV-PRECHECK": _pmda_cv_precheck,
            },
            generic_rule_ids=(
                frozenset({"SEQ-001", "MD5-003"})
                if selected_profile.ectd_version == "3.2.2"
                else frozenset()
            ),
            options={
                "eu_dtd_path": eu_dtd_path,
                "fda_cv_package_path": fda_cv_package_path,
                "jp_cv_package_path": jp_cv_package_path,
                "ich_cv_package_path": ich_cv_package_path,
                "jp_application_date": jp_application_date,
                "jp_validation_mode": jp_validation_mode,
                "jp_ectd_type": jp_ectd_type,
                "ich_v4_schema_file": ich_v4_schema_file,
                "ich_v4_schema_package_root": ich_v4_schema_package_root,
                "as_of_date": as_of_date,
                "fda_history_manifest_path": fda_history_manifest_path,
                "fda_application_history": fda_application_history,
                "fda_application_messages": fda_application_messages,
                "fda_approved_label_baseline_path": fda_approved_label_baseline_path,
                "application_type": application_type,
                "fda_submission_purpose": fda_submission_purpose,
                "fda_center": fda_center,
            },
        )
        findings.extend(engine_result.findings)
        if execution_log is not None:
            execution_log.extend(
                item.to_dict() for item in _label_delegated_pmda_rules(engine_result)
            )
    if xsd_path is not None and xsd_target is None:
        findings.append(
            Finding(
                rule_id="XSD-000",
                severity="INFO",
                message="An XSD was selected, but no XML target was selected. Schema validation was skipped.",
                path=str(xsd_path),
                recommendation="Select the specific XML document that this schema is intended to validate.",
            )
        )
    elif xsd_path is not None and xsd_target is not None:
        findings.extend(validate_xml_against_xsd(xsd_target, xsd_path, inventory.root))

    return findings
