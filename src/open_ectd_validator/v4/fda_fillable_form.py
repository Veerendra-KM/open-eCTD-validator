"""FDA US-eCTD4-526 fillable-form presence pre-check.

The handler identifies the expected FDA form from explicit submission
context. It verifies that the corresponding PDF exposes interactive form
fields; it does not assess whether the form is complete, signed, current,
or accepted by FDA.
"""
from __future__ import annotations

import re
from pathlib import Path

from pypdf import PdfReader

from ..models import Finding
from ..rule_engine import RuleHandlerOutcome

_SOURCE = "FDA Specifications for eCTD v4.0 Validation Criteria v1.7, US-eCTD4-526"
_FORM_PATTERNS = {
    "356h": re.compile(r"\b(?:FORM\s*(?:FDA\s*)?|FDA\s+FORM\s*)356\s*h\b", re.IGNORECASE),
    "2252": re.compile(r"\b(?:FORM\s*(?:FDA\s*)?|FDA\s+FORM\s*)2252\b", re.IGNORECASE),
    "1571": re.compile(r"\b(?:FORM\s*(?:FDA\s*)?|FDA\s+FORM\s*)1571\b", re.IGNORECASE),
    "2253": re.compile(r"\b(?:FORM\s*(?:FDA\s*)?|FDA\s+FORM\s*)2253\b", re.IGNORECASE),
}


def _expected_form(
    application_type: str | None,
    submission_purpose: str | None,
    fda_center: str | None,
) -> tuple[str | None, str]:
    app = (application_type or "").strip().casefold()
    purpose = (submission_purpose or "application").strip().casefold().replace("_", "-")
    center = (fda_center or "").strip().upper()

    if purpose in {"annual-report", "annual report"}:
        if app not in {"nda", "anda", "bla"}:
            return None, "FDA Form 2252 applicability requires an NDA, ANDA, or BLA annual report."
        return "2252", "FDA guidance identifies Form 2252 for annual reports."
    if purpose in {"promotional", "promotional-labeling", "promotional labeling"}:
        if center == "CDER":
            return None, "CDER promotional submissions are outside this US-eCTD4-526 2253 (CBER-only) branch; review the promotional-specific criteria."
        if center != "CBER" or app != "bla":
            return None, "Form 2253 applicability under US-eCTD4-526 requires an explicitly identified CBER BLA promotional submission."
        return "2253", "FDA criterion text identifies Form 2253 as CBER-only for this criterion."
    if purpose not in {"application", "other", "submission"}:
        return None, f"Unsupported FDA submission purpose: {submission_purpose!r}."
    if app in {"nda", "anda", "bla"}:
        return "356h", "FDA guidance identifies Form 356h for non-annual NDA, ANDA, and BLA submissions."
    if app in {"commercial ind", "ind"}:
        return "1571", "FDA guidance identifies Form 1571 for IND submissions."
    return None, "Application type is required to determine the appropriate FDA fillable form; no form was inferred."


def _pdf_form_evidence(path: Path) -> tuple[set[str], bool, str | None]:
    """Return detected form numbers, whether PDF has interactive fields, and parse issue."""
    reader = PdfReader(str(path), strict=False)
    if reader.is_encrypted:
        try:
            reader.decrypt("")
        except Exception:
            return set(), False, "PDF is encrypted and could not be opened."
    text_parts: list[str] = []
    for page in reader.pages:
        try:
            text_parts.append(page.extract_text() or "")
        except Exception as exc:
            return set(), False, f"PDF text extraction failed: {type(exc).__name__}: {exc}"
    text = "\n".join(text_parts)
    name = path.name
    detected = {
        form for form, pattern in _FORM_PATTERNS.items()
        if pattern.search(text) or re.search(rf"(?<![0-9]){re.escape(form)}(?![0-9])", name, re.IGNORECASE)
    }
    try:
        fields = reader.get_fields() or {}
    except Exception as exc:
        return detected, False, f"Interactive PDF fields could not be inspected: {type(exc).__name__}: {exc}"
    return detected, bool(fields), None


def validate_fda_v4_criterion_526(
    submission_root: str | Path,
    application_type: str | None = None,
    submission_purpose: str | None = None,
    fda_center: str | None = None,
) -> RuleHandlerOutcome:
    """Check presence of the applicable FDA fillable PDF form (not its contents)."""
    root = Path(submission_root).expanduser().resolve()
    if not root.is_dir():
        return RuleHandlerOutcome("not_evaluable", detail="The selected package root is not a directory.")
    expected, rationale = _expected_form(application_type, submission_purpose, fda_center)
    if expected is None:
        if submission_purpose and submission_purpose.strip().casefold() in {
            "promotional", "promotional-labeling", "promotional labeling"
        } and (fda_center or "").strip().upper() == "CDER":
            return RuleHandlerOutcome("not_applicable", detail=rationale)
        return RuleHandlerOutcome("not_evaluable", detail=rationale)

    pdfs = sorted(
        (p for p in root.rglob("*") if p.is_file() and not p.is_symlink() and p.suffix.casefold() == ".pdf"),
        key=lambda p: p.as_posix().casefold(),
    )
    if not pdfs:
        finding = Finding(
            rule_id="US-eCTD4-526",
            severity="ERROR",
            message=f"FDA validation criterion US-eCTD4-526 (High Error): required fillable Form FDA {expected} was not found.",
            path=".",
            recommendation=f"Include the appropriate interactive, fillable Form FDA {expected} PDF in the submission package.",
            category="FDA eCTD v4.0 validation criterion",
            source=_SOURCE,
            technical_detail=rationale,
        )
        return RuleHandlerOutcome("evaluated", findings=(finding,), detail=f"No PDF documents were available; expected Form FDA {expected}.")

    matching: list[tuple[Path, bool]] = []
    unevaluable: list[str] = []
    for path in pdfs:
        try:
            forms, fillable, issue = _pdf_form_evidence(path)
        except Exception as exc:
            if _FORM_PATTERNS[expected].search(path.name):
                unevaluable.append(f"{path.relative_to(root).as_posix()}: {type(exc).__name__}: {exc}")
            continue
        if expected in forms:
            if issue:
                unevaluable.append(f"{path.relative_to(root).as_posix()}: {issue}")
            else:
                matching.append((path, fillable))

    if any(fillable for _, fillable in matching):
        return RuleHandlerOutcome(
            "evaluated",
            detail=f"Found interactive Form FDA {expected} in {sum(1 for _, ok in matching if ok)} PDF file(s). {rationale} Field presence only; completeness and signature are not assessed.",
        )

    if matching:
        paths = [p.relative_to(root).as_posix() for p, _ in matching]
        findings = (Finding(
            rule_id="US-eCTD4-526",
            severity="ERROR",
            message=f"FDA validation criterion US-eCTD4-526 (High Error): Form FDA {expected} was found, but no interactive fillable fields were detected.",
            path="; ".join(paths[:8]),
            recommendation=f"Replace the static or flattened Form FDA {expected} with the current FDA fillable PDF form and include it in the submission.",
            category="FDA eCTD v4.0 validation criterion",
            source=_SOURCE,
            technical_detail=rationale,
        ),)
        return RuleHandlerOutcome("evaluated", findings=findings, detail=f"Detected Form FDA {expected}, but no interactive fields were exposed.")

    if unevaluable:
        return RuleHandlerOutcome(
            "not_evaluable",
            detail=f"Could not determine whether Form FDA {expected} is present: " + " | ".join(unevaluable[:8]),
        )

    finding = Finding(
        rule_id="US-eCTD4-526",
        severity="ERROR",
        message=f"FDA validation criterion US-eCTD4-526 (High Error): required fillable Form FDA {expected} was not found.",
        path=".",
        recommendation=f"Include the appropriate interactive, fillable Form FDA {expected} PDF in the submission package.",
        category="FDA eCTD v4.0 validation criterion",
        source=_SOURCE,
        technical_detail=rationale + " Searched readable PDF text and PDF filenames.",
    )
    return RuleHandlerOutcome("evaluated", findings=(finding,), detail=f"Required Form FDA {expected} was not detected.")
