"""FDA eCTD v4.0 PDF pre-checks US-eCTD4-533, -535 and -537.

Criterion text: FDA Specifications for eCTD v4.0 Validation Criteria v1.7.
These are independent pre-checks and never modify the submitted documents.
"""

from __future__ import annotations

import re
from pathlib import Path

from pypdf import PdfReader

from ..models import Finding
from ..rule_engine import RuleHandlerOutcome
from .fda_pdf_security import _FORM_PATTERN, _looks_like_fda_form

_SOURCE = "FDA Specifications for eCTD v4.0 Validation Criteria v1.7"


def _run(submission_root, rule_id: str, message: str, recommendation: str, inspect):
    """Apply inspect(path) -> True (violation) / False / str (not evaluable) to each PDF."""
    root = Path(submission_root).resolve()
    if not root.is_dir():
        return RuleHandlerOutcome(
            "not_evaluable",
            detail=f"The selected package root is not a directory; {rule_id} was not evaluated.",
        )
    pdf_files = sorted(
        (p for p in root.rglob("*")
         if not p.is_symlink() and p.is_file() and p.suffix.casefold() == ".pdf"),
        key=lambda p: p.as_posix().casefold(),
    )
    if not pdf_files:
        return RuleHandlerOutcome(
            "not_applicable", detail="No PDF files were found in the selected package."
        )
    findings: list[Finding] = []
    unevaluable: list[str] = []
    for path in pdf_files:
        relative = path.relative_to(root).as_posix()
        try:
            result = inspect(path)
        except Exception as exc:  # malformed PDFs are reported, never passed
            result = f"{type(exc).__name__}: {exc}"
        if isinstance(result, str):
            unevaluable.append(f"{relative}: {result}")
        elif result:
            findings.append(Finding(
                rule_id=rule_id, severity="WARNING",
                message=f"FDA validation criterion {rule_id} (Warning): {message}",
                path=relative, recommendation=recommendation,
                category="FDA eCTD v4.0 validation criterion", source=_SOURCE,
            ))
    if unevaluable:
        return RuleHandlerOutcome(
            "not_evaluable", findings=tuple(findings),
            detail="Some PDF files could not be evaluated: " + " | ".join(unevaluable),
        )
    return findings


def _lacks_fast_web_view(path: Path):
    with path.open("rb") as stream:
        head = stream.read(2048)
    if b"%PDF-" not in head[:1024]:
        return "no PDF header found"
    # The linearization dictionary is the first object and lies in the first 1024 bytes.
    first_object = re.search(rb"\d+\s+\d+\s+obj\s*<<(.*?)>>", head[:1024], re.DOTALL)
    if first_object is None or b"/Linearized" not in first_object.group(1):
        return True
    length = re.search(rb"/L\s+(\d+)", first_object.group(1))
    # A length mismatch means the file was changed after it was linearized.
    return length is None or int(length.group(1)) != path.stat().st_size


def _is_password_protected(path: Path):
    with path.open("rb") as stream:
        reader = PdfReader(stream, strict=False)
        if not reader.is_encrypted or reader.decrypt(""):
            return False
    # FDA excludes FDA Forms. Metadata is unreadable here, so only the file name is used.
    return not _FORM_PATTERN.search(path.name)


def _has_image(resources, seen: set) -> bool:
    if resources is None:
        return False
    xobjects = resources.get_object().get("/XObject")
    if xobjects is None:
        return False
    for reference in xobjects.get_object().values():
        item = reference.get_object()
        if id(item) in seen:
            continue
        seen.add(id(item))
        if item.get("/Subtype") == "/Image":
            return True
        if item.get("/Subtype") == "/Form" and _has_image(item.get("/Resources"), seen):
            return True
    return False


def _is_image_only(path: Path):
    with path.open("rb") as stream:
        reader = PdfReader(stream, strict=False)
        if reader.is_encrypted and not reader.decrypt(""):
            return "password protected (see US-eCTD4-535)"
        has_image = False
        for page in reader.pages:
            if (page.extract_text() or "").strip():
                return False
            has_image = has_image or _has_image(page.get("/Resources"), set())
    return True if has_image else "no extractable text and no image object was found"


def validate_fda_v4_criterion_533(submission_root):
    return _run(submission_root, "US-eCTD4-533", "PDF does not have Fast Web View enabled.",
                "Save the PDF with Fast Web View (linearization) enabled.", _lacks_fast_web_view)


def validate_fda_v4_criterion_535(submission_root):
    return _run(submission_root, "US-eCTD4-535", "Document has password protection.",
                "Submit the document without password protection.", _is_password_protected)


def _has_annotations(path: Path):
    """Return True when a page contains one or more PDF annotation entries."""
    with path.open("rb") as stream:
        reader = PdfReader(stream, strict=False)
        if reader.is_encrypted and not reader.decrypt(""):
            return "password protected (see US-eCTD4-535)"
        for page in reader.pages:
            annotations = page.get("/Annots")
            if annotations is None:
                continue
            resolved = annotations.get_object() if hasattr(annotations, "get_object") else annotations
            if not isinstance(resolved, (list, tuple)) and not hasattr(resolved, "__len__"):
                return "annotation array could not be interpreted"
            if len(resolved):
                return (
                    "PDF annotations detected, but the FDA exceptions for Module 1 "
                    "sections 1.14 and 1.15 and Annotated Case Report Forms cannot "
                    "be resolved from the PDF alone; placement is not evaluable"
                )
    return False


def validate_fda_v4_criterion_536(submission_root):
    return _run(
        submission_root,
        "US-eCTD4-536",
        "Document has annotations.",
        "Review and remove annotations from the submitted PDF when they are not part of the intended final document.",
        _has_annotations,
    )


def validate_fda_v4_criterion_537(submission_root):
    return _run(submission_root, "US-eCTD4-537", "Document is an image and contains no text.",
                "Submit a text-searchable document and minimise scanned pages.", _is_image_only)
