"""FDA US-eCTD4-531 PDF permission-restriction pre-check."""

from __future__ import annotations

import re
from pathlib import Path

from pypdf import PdfReader

from ..models import Finding
from ..rule_engine import RuleHandlerOutcome


# PDF Standard Security Handler permission bits (ISO 32000-1, Table 22).
# The FDA PDF specification expects reviewers to print, select/copy text and
# graphics, and make changes to text, notes and form fields.
_REQUIRED_REVIEWER_PERMISSIONS = {
    3: "printing",
    4: "document modification",
    5: "text and graphics extraction",
    6: "annotation modification",
    9: "form filling",
}
_FORM_PATTERN = re.compile(
    r"\b(?:FDA\s*)?FORM\s*(?:FDA\s*)?(?:NO\.?\s*)?"
    r"(?:\d{3,4}[A-Z]?|\d{3,4}-\d{3,4})\b",
    re.IGNORECASE,
)


def _resolve_pdf_object(value):
    getter = getattr(value, "get_object", None)
    return getter() if callable(getter) else value


def _looks_like_fda_form(path: Path, reader: PdfReader) -> bool:
    """Recognize explicit FDA form identifiers; do not infer from folder alone."""
    candidates = [path.name]
    try:
        metadata = reader.metadata
        if metadata:
            candidates.extend(str(value) for value in metadata.values() if value)
    except Exception:
        return False
    return any(_FORM_PATTERN.search(value) for value in candidates)


def _restricted_permissions(reader: PdfReader) -> list[str] | None:
    """Return restricted reviewer actions, or None when permissions are unknown."""
    try:
        encryption = _resolve_pdf_object(reader.trailer.get("/Encrypt"))
        if encryption is None:
            return None
        raw_permissions = encryption.get("/P")
        if raw_permissions is None:
            return None
        permissions = int(raw_permissions)
    except Exception:
        return None

    return [
        action
        for bit, action in _REQUIRED_REVIEWER_PERMISSIONS.items()
        if not (permissions & (1 << (bit - 1)))
    ]


def validate_fda_v4_criterion_531(submission_root: str | Path):
    """Warn when a PDF restricts reviewer actions described by FDA criterion 531.

    Recognized FDA Forms are excluded. Password-protected PDFs that cannot be
    opened with an empty password are not evaluated here; US-eCTD4-535 is the
    separate password-protection criterion. This handler does not attempt to
    remove security or modify submitted documents.
    """
    root = Path(submission_root).resolve()
    if not root.is_dir():
        return RuleHandlerOutcome(
            "not_evaluable",
            detail="The selected package root is not a directory; US-eCTD4-531 was not evaluated.",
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
        raise ValueError(f"Could not inspect US-eCTD4-531 PDF files: {exc}") from exc

    if not pdf_files:
        return RuleHandlerOutcome(
            "not_applicable",
            detail="No PDF files were found in the selected package.",
        )

    findings: list[Finding] = []
    unevaluable: list[str] = []
    for path in pdf_files:
        relative = str(path.relative_to(root))
        try:
            with path.open("rb") as stream:
                reader = PdfReader(stream, strict=False)
                if reader.is_encrypted:
                    try:
                        decrypted = reader.decrypt("")
                    except Exception:
                        decrypted = 0
                    if not decrypted:
                        unevaluable.append(
                            f"{relative}: password protected; evaluate separately under US-eCTD4-535"
                        )
                        continue
                if _looks_like_fda_form(path, reader):
                    continue
                if not reader.is_encrypted:
                    continue
                restricted = _restricted_permissions(reader)
                if restricted is None:
                    unevaluable.append(
                        f"{relative}: encrypted PDF permissions could not be resolved"
                    )
                    continue
                if restricted:
                    findings.append(Finding(
                        rule_id="US-eCTD4-531",
                        severity="WARNING",
                        message=(
                            "FDA validation criterion US-eCTD4-531 (Warning): "
                            "PDF security settings restrict reviewer actions: "
                            + ", ".join(restricted)
                            + "."
                        ),
                        path=relative,
                        recommendation=(
                            "Submit an unrestricted PDF that permits printing, text and graphics "
                            "extraction, document changes, annotation changes and form filling. "
                            "Do not remove security settings from FDA Forms."
                        ),
                        category="FDA eCTD v4.0 validation criterion",
                        source="FDA Portable Document Format Specifications v4.1, Security section",
                        technical_detail="restricted_permissions=" + ", ".join(restricted),
                    ))
        except Exception as exc:
            unevaluable.append(f"{relative}: {type(exc).__name__}: {exc}")

    if unevaluable:
        return RuleHandlerOutcome(
            "not_evaluable",
            findings=tuple(findings),
            detail="Some PDF security settings could not be evaluated: " + " | ".join(unevaluable),
        )
    return findings
