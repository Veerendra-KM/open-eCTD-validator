"""FDA eCTD v4.0 PDF pre-checks US-eCTD4-533 through -537.

Criterion text: FDA Specifications for eCTD v4.0 Validation Criteria v1.7.
These are independent pre-checks and never modify the submitted documents.
"""

from __future__ import annotations

import re
from pathlib import Path, PureWindowsPath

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



def _resolve_destination(reader, destination):
    """Resolve an internal PDF destination without guessing at missing names."""
    if isinstance(destination, (str, bytes)):
        name = str(destination)
        resolved = reader.named_destinations.get(name)
        if resolved is None:
            return None, f"unresolved named destination: {name}"
        destination = resolved
    if hasattr(destination, "dest_array"):
        destination = destination.dest_array
    if hasattr(destination, "get_object"):
        destination = destination.get_object()
    if not isinstance(destination, (list, tuple)):
        return None, "destination is not an inspectable array"
    if len(destination) < 2:
        return None, "destination array is incomplete"
    if str(destination[1]) != "/XYZ":
        return True, None
    if len(destination) < 5:
        return None, "XYZ destination is missing its zoom operand"
    zoom = destination[4]
    if zoom is None or zoom.__class__.__name__ == "NullObject":
        return False, None
    return True, None


def _flatten_outline(items):
    for item in items:
        if isinstance(item, list):
            yield from _flatten_outline(item)
        else:
            yield item


def _has_optimal_opening_settings(path: Path):
    """Check catalog navigation mode and inherited zoom for internal destinations.

    PDF viewer preferences are not portable across readers. This pre-check
    inspects the document-level structures that express the FDA requested
    initial navigation mode and inherited zoom behavior.
    """
    with path.open("rb") as stream:
        reader = PdfReader(stream, strict=False)
        if reader.is_encrypted and not reader.decrypt(""):
            return "password protected (see US-eCTD4-535)"

        try:
            outlines = list(_flatten_outline(reader.outline))
        except Exception as exc:
            return f"bookmark tree could not be interpreted: {type(exc).__name__}: {exc}"

        has_bookmarks = bool(outlines)
        root = reader.trailer["/Root"].get_object()
        page_mode = root.get("/PageMode", "/UseNone")
        expected_mode = "/UseOutlines" if has_bookmarks else "/UseNone"
        violation = str(page_mode) != expected_mode

        destinations = []
        for item in outlines:
            if not hasattr(item, "dest_array"):
                return "bookmark destination could not be interpreted"
            destinations.append(item.dest_array)

        for page in reader.pages:
            annotations = page.get("/Annots")
            if annotations is None:
                continue
            for reference in annotations.get_object():
                annotation = reference.get_object()
                if str(annotation.get("/Subtype", "")) != "/Link":
                    continue
                destination = annotation.get("/Dest")
                if destination is None:
                    action = annotation.get("/A")
                    if action is not None:
                        action = action.get_object()
                        if str(action.get("/S", "")) == "/GoTo":
                            destination = action.get("/D")
                if destination is not None:
                    destinations.append(destination)

        open_action = root.get("/OpenAction")
        if open_action is not None:
            action = open_action.get_object() if hasattr(open_action, "get_object") else open_action
            if isinstance(action, dict):
                if str(action.get("/S", "")) != "/GoTo":
                    return "document open action is not an inspectable internal destination"
                action = action.get("/D")
            destinations.append(action)

        for destination in destinations:
            result, error = _resolve_destination(reader, destination)
            if error:
                return error
            violation = violation or bool(result)

        return violation


def validate_fda_v4_criterion_534(submission_root):
    return _run(
        submission_root,
        "US-eCTD4-534",
        "PDF opening settings are not optimal.",
        "Set the initial navigation panel to Bookmarks and Pages when bookmarks exist, otherwise Pages only; use inherited zoom for bookmarks and internal links.",
        _has_optimal_opening_settings,
    )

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


def _broken_external_bookmark_file(path: Path, submission_root: Path):
    """Check GoToR bookmark targets that should resolve inside the local package."""
    reader = PdfReader(str(path), strict=False)
    if reader.is_encrypted and not reader.decrypt(""):
        return "password protected (see US-eCTD4-535)"
    root = reader.trailer["/Root"].get_object()
    outline_root = root.get("/Outlines")
    if outline_root is None:
        return False

    pending = [outline_root.get_object().get("/First")]
    visited = set()
    while pending:
        reference = pending.pop()
        if reference is None:
            continue
        node = reference.get_object() if hasattr(reference, "get_object") else reference
        identity = (getattr(reference, "idnum", None), getattr(reference, "generation", None))
        if identity == (None, None):
            identity = id(node)
        if identity in visited:
            continue
        visited.add(identity)

        child = node.get("/First")
        sibling = node.get("/Next")
        if child is not None:
            pending.append(child)
        if sibling is not None:
            pending.append(sibling)

        action = node.get("/A")
        if action is None:
            continue
        action = action.get_object() if hasattr(action, "get_object") else action
        if str(action.get("/S", "")) != "/GoToR":
            continue

        file_spec = action.get("/F")
        if hasattr(file_spec, "get_object"):
            file_spec = file_spec.get_object()
        if isinstance(file_spec, dict):
            file_spec = file_spec.get("/UF") or file_spec.get("/F")
        if file_spec is None:
            return "remote bookmark has no interpretable file specification"
        if isinstance(file_spec, bytes):
            try:
                file_spec = file_spec.decode("utf-8")
            except UnicodeDecodeError:
                return "remote bookmark file specification is not UTF-8 text"
        target_text = str(file_spec)
        target_path = Path(target_text)
        if target_path.is_absolute() or "://" in target_text:
            return "absolute or URI bookmark target cannot be safely resolved within the package"
        target = (path.parent / target_path).resolve()
        try:
            target.relative_to(submission_root.resolve())
        except ValueError:
            return "bookmark target escapes the selected submission package"
        if not target.is_file():
            return True
    return False


def validate_fda_v4_criterion_538(submission_root):
    root = Path(submission_root).resolve()
    return _run(
        root,
        "US-eCTD4-538",
        "Bookmark points to a file that does not exist.",
        "Restore the referenced file within the submission package or correct/remove the broken bookmark.",
        lambda path: _broken_external_bookmark_file(path, root),
    )


def _corrupt_external_bookmark_file(path: Path, submission_root: Path):
    """Check package-local remote PDF bookmark targets for parseability."""
    reader = PdfReader(str(path), strict=False)
    if reader.is_encrypted and not reader.decrypt(""):
        return "password protected (see US-eCTD4-535)"
    root = reader.trailer["/Root"].get_object()
    outline_root = root.get("/Outlines")
    if outline_root is None:
        return False

    pending = [outline_root.get_object().get("/First")]
    visited = set()
    while pending:
        reference = pending.pop()
        if reference is None:
            continue
        node = reference.get_object() if hasattr(reference, "get_object") else reference
        identity = (getattr(reference, "idnum", None), getattr(reference, "generation", None))
        if identity == (None, None):
            identity = id(node)
        if identity in visited:
            continue
        visited.add(identity)

        child = node.get("/First")
        sibling = node.get("/Next")
        if child is not None:
            pending.append(child)
        if sibling is not None:
            pending.append(sibling)

        action = node.get("/A")
        if action is None:
            continue
        action = action.get_object() if hasattr(action, "get_object") else action
        if str(action.get("/S", "")) != "/GoToR":
            continue

        file_spec = action.get("/F")
        if hasattr(file_spec, "get_object"):
            file_spec = file_spec.get_object()
        if isinstance(file_spec, dict):
            file_spec = file_spec.get("/UF") or file_spec.get("/F")
        if file_spec is None:
            return "remote bookmark has no interpretable file specification"
        if isinstance(file_spec, bytes):
            try:
                file_spec = file_spec.decode("utf-8")
            except UnicodeDecodeError:
                return "remote bookmark file specification is not UTF-8 text"
        target_text = str(file_spec)
        target_path = Path(target_text)
        if target_path.is_absolute() or "://" in target_text:
            return "absolute or URI bookmark target cannot be safely resolved within the package"
        target = (path.parent / target_path).resolve()
        try:
            target.relative_to(submission_root.resolve())
        except ValueError:
            return "bookmark target escapes the selected submission package"
        if not target.is_file():
            continue  # Missing targets are handled separately by US-eCTD4-538.
        if target.suffix.casefold() != ".pdf":
            return "remote bookmark target is not a PDF and cannot be checked with the PDF parser"
        try:
            linked_pdf = PdfReader(str(target), strict=True)
            if linked_pdf.is_encrypted and not linked_pdf.decrypt(""):
                return "remote PDF target is password protected"
            if len(linked_pdf.pages) < 1:
                return True
        except Exception:
            return True
    return False


def validate_fda_v4_criterion_539(submission_root):
    root = Path(submission_root).resolve()
    return _run(
        root,
        "US-eCTD4-539",
        "Bookmark points to a PDF file that cannot be opened.",
        "Replace the referenced PDF with a readable file or correct/remove the corrupt bookmark.",
        lambda path: _corrupt_external_bookmark_file(path, root),
    )


def _bookmark_destination_exists(reader, destination):
    """Return whether a local bookmark destination resolves to a page."""
    try:
        if isinstance(destination, (str, bytes)):
            name = destination.decode("utf-8") if isinstance(destination, bytes) else str(destination)
            destination = reader.named_destinations.get(name)
            if destination is None:
                return False
        if hasattr(destination, "dest_array"):
            destination = destination.dest_array
        if hasattr(destination, "get_object"):
            destination = destination.get_object()
        if not isinstance(destination, (list, tuple)) or len(destination) < 2:
            return "internal bookmark destination is not an inspectable destination array"
        page_ref = destination[0]
        page_object = page_ref.get_object() if hasattr(page_ref, "get_object") else page_ref
        return reader.get_page_number(page_object) >= 0
    except Exception as exc:
        return f"internal bookmark destination could not be resolved: {type(exc).__name__}: {exc}"


def _has_missing_bookmark_destination(path: Path):
    """Detect local PDF bookmarks whose named destination or page is absent."""
    with path.open("rb") as stream:
        reader = PdfReader(stream, strict=False)
        if reader.is_encrypted and not reader.decrypt(""):
            return "password protected (see US-eCTD4-535)"
        outline_root = reader.trailer["/Root"].get_object().get("/Outlines")
        if outline_root is None:
            return False
        pending = [outline_root.get_object().get("/First")]
        visited = set()
        while pending:
            reference = pending.pop()
            if reference is None:
                continue
            try:
                node = reference.get_object() if hasattr(reference, "get_object") else reference
                identity = (getattr(reference, "idnum", None), getattr(reference, "generation", None))
                if identity == (None, None):
                    identity = id(node)
                if identity in visited:
                    continue
                visited.add(identity)
                if node.get("/First") is not None:
                    pending.append(node.get("/First"))
                if node.get("/Next") is not None:
                    pending.append(node.get("/Next"))
                destination = node.get("/Dest")
                action = node.get("/A")
                if action is not None:
                    action = action.get_object() if hasattr(action, "get_object") else action
                    if str(action.get("/S", "")) == "/GoTo":
                        destination = action.get("/D")
                if destination is None:
                    continue
                result = _bookmark_destination_exists(reader, destination)
                if isinstance(result, str):
                    return result
                if not result:
                    return True
            except Exception as exc:
                return f"bookmark tree could not be interpreted: {type(exc).__name__}: {exc}"
    return False


def validate_fda_v4_criterion_540(submission_root):
    return _run(
        submission_root,
        "US-eCTD4-540",
        "Bookmark has a non-existent named destination or page.",
        "Update or remove the bookmark so it points to an existing named destination or page in the PDF.",
        _has_missing_bookmark_destination,
    )

def _bookmark_has_multiple_actions(action):
    """Return True for an action chain, False for one action, or a detail string."""
    try:
        if hasattr(action, "get_object"):
            action = action.get_object()
        if isinstance(action, (list, tuple)):
            return len(action) > 1
        if not hasattr(action, "get"):
            return "bookmark action is not an inspectable dictionary"
        next_action = action.get("/Next")
        if next_action is None:
            return False
        return True
    except Exception as exc:
        return f"bookmark action chain could not be interpreted: {type(exc).__name__}: {exc}"


def _has_multiple_action_bookmark(path: Path):
    """Detect PDF outline entries that trigger more than one action."""
    with path.open("rb") as stream:
        reader = PdfReader(stream, strict=False)
        if reader.is_encrypted and not reader.decrypt(""):
            return "password protected (see US-eCTD4-535)"
        outline_root = reader.trailer["/Root"].get_object().get("/Outlines")
        if outline_root is None:
            return False
        pending = [outline_root.get_object().get("/First")]
        visited = set()
        while pending:
            reference = pending.pop()
            if reference is None:
                continue
            try:
                node = reference.get_object() if hasattr(reference, "get_object") else reference
                identity = (getattr(reference, "idnum", None), getattr(reference, "generation", None))
                if identity == (None, None):
                    identity = id(node)
                if identity in visited:
                    continue
                visited.add(identity)
                if node.get("/First") is not None:
                    pending.append(node.get("/First"))
                if node.get("/Next") is not None:
                    pending.append(node.get("/Next"))
                action = node.get("/A")
                if action is None:
                    continue
                result = _bookmark_has_multiple_actions(action)
                if isinstance(result, str):
                    return result
                if result:
                    return True
            except Exception as exc:
                return f"bookmark tree could not be interpreted: {type(exc).__name__}: {exc}"
    return False


def validate_fda_v4_criterion_541(submission_root):
    return _run(
        submission_root,
        "US-eCTD4-541",
        "Bookmark contains multiple actions.",
        "Edit the bookmark so it performs only one action, removing any chained /Next actions.",
        _has_multiple_action_bookmark,
    )

def _external_bookmark_action(action, source_path: Path, submission_root: Path):
    """Classify external bookmark actions without mistaking package-local GoToR files.

    URI and Launch actions leave the submitted application. GoToR is external
    only when its target is absolute, a URI, or resolves outside the package.
    Missing relative targets remain the responsibility of US-eCTD4-538.
    """
    try:
        if hasattr(action, "get_object"):
            action = action.get_object()
        if isinstance(action, (list, tuple)):
            for item in action:
                result = _external_bookmark_action(item, source_path, submission_root)
                if result is not False:
                    return result
            return False
        if not hasattr(action, "get"):
            return "bookmark action is not an inspectable dictionary"

        action_type = str(action.get("/S", ""))
        if action_type in {"/URI", "/Launch"}:
            return True
        external = False
        if action_type == "/GoToR":
            file_spec = action.get("/F")
            if hasattr(file_spec, "get_object"):
                file_spec = file_spec.get_object()
            if isinstance(file_spec, dict):
                file_spec = file_spec.get("/UF") or file_spec.get("/F")
            if file_spec is None:
                return "remote bookmark has no interpretable file specification"
            if isinstance(file_spec, bytes):
                file_spec = file_spec.decode("utf-8")
            target_text = str(file_spec).strip()
            target_path = Path(target_text)
            windows_path = PureWindowsPath(target_text)
            if (target_path.is_absolute() or windows_path.is_absolute()
                    or re.match(r"^[A-Za-z][A-Za-z0-9+.-]*:", target_text)
                    or target_text.startswith(("\\\\", "//"))):
                external = True
            else:
                target = (source_path.parent / target_path).resolve()
                try:
                    target.relative_to(submission_root.resolve())
                except ValueError:
                    external = True
                # A package-local relative GoToR is part of this application.
                # A missing one is separately reported by criterion 538.
        next_action = action.get("/Next")
        if next_action is not None:
            next_result = _external_bookmark_action(next_action, source_path, submission_root)
            if isinstance(next_result, str) or next_result:
                return next_result
        return external
    except Exception as exc:
        return f"bookmark action could not be interpreted: {type(exc).__name__}: {exc}"


def _has_external_bookmark(path: Path, submission_root: Path):
    """Detect PDF outline actions that leave the submitted application."""
    with path.open("rb") as stream:
        reader = PdfReader(stream, strict=False)
        if reader.is_encrypted and not reader.decrypt(""):
            return "password protected (see US-eCTD4-535)"
        outline_root = reader.trailer["/Root"].get_object().get("/Outlines")
        if outline_root is None:
            return False
        pending = [outline_root.get_object().get("/First")]
        visited = set()
        while pending:
            reference = pending.pop()
            if reference is None:
                continue
            try:
                node = reference.get_object() if hasattr(reference, "get_object") else reference
                identity = (getattr(reference, "idnum", None), getattr(reference, "generation", None))
                if identity == (None, None):
                    identity = id(node)
                if identity in visited:
                    continue
                visited.add(identity)
                if node.get("/First") is not None:
                    pending.append(node.get("/First"))
                if node.get("/Next") is not None:
                    pending.append(node.get("/Next"))
                action = node.get("/A")
                if action is None:
                    continue
                result = _external_bookmark_action(action, path, submission_root)
                if isinstance(result, str) or result:
                    return result
            except Exception as exc:
                return f"bookmark tree could not be interpreted: {type(exc).__name__}: {exc}"
    return False



def _has_inactive_bookmark(path: Path):
    """Detect leaf outline entries with neither a destination nor an action.

    Parent outline nodes may intentionally act as section headings, so only
    leaf entries are classified as inactive. Malformed trees remain
    not-evaluable through the shared _run wrapper.
    """
    with path.open("rb") as stream:
        reader = PdfReader(stream, strict=False)
        if reader.is_encrypted and not reader.decrypt(""):
            return "password protected (see US-eCTD4-535)"
        outline_root = reader.trailer["/Root"].get_object().get("/Outlines")
        if outline_root is None:
            return False
        pending = [outline_root.get_object().get("/First")]
        visited = set()
        while pending:
            reference = pending.pop()
            if reference is None:
                continue
            try:
                node = reference.get_object() if hasattr(reference, "get_object") else reference
                identity = (getattr(reference, "idnum", None), getattr(reference, "generation", None))
                if identity == (None, None):
                    identity = id(node)
                if identity in visited:
                    continue
                visited.add(identity)
                first_child = node.get("/First")
                if first_child is not None:
                    pending.append(first_child)
                if node.get("/Next") is not None:
                    pending.append(node.get("/Next"))
                if first_child is None:
                    destination = node.get("/Dest")
                    action = node.get("/A")
                    if destination is None and action is None:
                        return True
            except Exception as exc:
                return f"bookmark tree could not be interpreted: {type(exc).__name__}: {exc}"
    return False


def validate_fda_v4_criterion_543(submission_root):
    return _run(
        submission_root,
        "US-eCTD4-543",
        "PDF contains an inactive leaf bookmark with no destination or action.",
        "Assign the bookmark a valid internal destination or action, or remove the inactive bookmark.",
        _has_inactive_bookmark,
    )

def validate_fda_v4_criterion_542(submission_root):
    root = Path(submission_root).resolve()
    return _run(
        root,
        "US-eCTD4-542",
        "Bookmark references content external to the submission application.",
        "Replace external URI, application-launch or out-of-package bookmark actions with references to content within the submitted application.",
        lambda path: _has_external_bookmark(path, root),
    )


def _non_relative_bookmark_action(action):
    """Return True for an absolute GoToR file target, False for relative targets.

    URI/Launch actions are handled by US-eCTD4-542. This rule is limited to
    rooted or drive-qualified file paths, as described by FDA PDF guidance.
    """
    if hasattr(action, "get_object"):
        action = action.get_object()
    if isinstance(action, (list, tuple)):
        for item in action:
            result = _non_relative_bookmark_action(item)
            if isinstance(result, str) or result:
                return result
        return False
    if not hasattr(action, "get"):
        return "bookmark action is not an inspectable dictionary"
    action_type = str(action.get("/S", ""))
    if action_type == "/GoToR":
        file_spec = action.get("/F")
        if hasattr(file_spec, "get_object"):
            file_spec = file_spec.get_object()
        if isinstance(file_spec, dict):
            file_spec = file_spec.get("/UF") or file_spec.get("/F")
        if file_spec is None:
            return "remote bookmark has no interpretable file specification"
        if isinstance(file_spec, bytes):
            try:
                file_spec = file_spec.decode("utf-8")
            except UnicodeDecodeError:
                return "remote bookmark file specification is not UTF-8 text"
        target_text = str(file_spec).strip()
        target_path = Path(target_text)
        windows_path = PureWindowsPath(target_text)
        if (target_path.is_absolute() or windows_path.is_absolute()
                or re.match(r"^[A-Za-z]:[\\/]", target_text)
                or target_text.startswith(("\\\\", "//"))):
            return True
    next_action = action.get("/Next")
    if next_action is not None:
        return _non_relative_bookmark_action(next_action)
    return False


def _has_non_relative_bookmark(path: Path):
    """Detect bookmarks whose remote file target is an absolute/rooted path."""
    with path.open("rb") as stream:
        reader = PdfReader(stream, strict=False)
        if reader.is_encrypted and not reader.decrypt(""):
            return "password protected (see US-eCTD4-535)"
        outline_root = reader.trailer["/Root"].get_object().get("/Outlines")
        if outline_root is None:
            return False
        pending = [outline_root.get_object().get("/First")]
        visited = set()
        while pending:
            reference = pending.pop()
            if reference is None:
                continue
            try:
                node = reference.get_object() if hasattr(reference, "get_object") else reference
                identity = (getattr(reference, "idnum", None), getattr(reference, "generation", None))
                if identity == (None, None):
                    identity = id(node)
                if identity in visited:
                    continue
                visited.add(identity)
                if node.get("/First") is not None:
                    pending.append(node.get("/First"))
                if node.get("/Next") is not None:
                    pending.append(node.get("/Next"))
                action = node.get("/A")
                if action is not None:
                    result = _non_relative_bookmark_action(action)
                    if isinstance(result, str) or result:
                        return result
            except Exception as exc:
                return f"bookmark tree could not be interpreted: {type(exc).__name__}: {exc}"
    return False


def validate_fda_v4_criterion_544(submission_root):
    return _run(
        submission_root,
        "US-eCTD4-544",
        "PDF contains a bookmark with an absolute (non-relative) file path.",
        "Replace rooted or drive-qualified bookmark file paths with relative paths that remain valid when the submission is moved to the Agency's network environment.",
        _has_non_relative_bookmark,
    )



def _bookmark_destination(reader, value):
    """Resolve an outline destination array, including named destinations."""
    if hasattr(value, "get_object"):
        value = value.get_object()
    if isinstance(value, (str, bytes)):
        key = value.decode("utf-8") if isinstance(value, bytes) else value
        named = reader.named_destinations.get(key)
        if named is None:
            # PDF name objects stringify with a leading slash; try that form too.
            named = reader.named_destinations.get(str(key).lstrip("/"))
        if named is None:
            return "named bookmark destination could not be resolved"
        value = getattr(named, "dest_array", None)
        if value is None:
            return "named bookmark destination has no explicit destination array"
    if hasattr(value, "get_object"):
        value = value.get_object()
    if not isinstance(value, (list, tuple)):
        return "bookmark destination is not a PDF destination array"
    if len(value) < 2:
        return "bookmark destination array is incomplete"
    mode = str(value[1])
    if mode == "/XYZ":
        if len(value) < 5:
            return "XYZ bookmark destination has no zoom operand"
        zoom = value[4]
        if hasattr(zoom, "get_object"):
            zoom = zoom.get_object()
        if zoom is None or str(zoom) == "NullObject":
            return False
        try:
            return float(zoom) != 0
        except (TypeError, ValueError):
            return "XYZ bookmark zoom operand is malformed"
    # Fit, FitH, FitV, FitR and other destination modes choose a view
    # rather than preserving the reviewer's current magnification.
    return True


def _has_non_inherit_zoom_bookmark(path: Path):
    """Detect outline destinations that set a zoom instead of inheriting it."""
    with path.open("rb") as stream:
        reader = PdfReader(stream, strict=False)
        if reader.is_encrypted and not reader.decrypt(""):
            return "password protected (see US-eCTD4-535)"
        outline_root = reader.trailer["/Root"].get_object().get("/Outlines")
        if outline_root is None:
            return False
        pending = [outline_root.get_object().get("/First")]
        visited = set()
        while pending:
            reference = pending.pop()
            if reference is None:
                continue
            try:
                node = reference.get_object() if hasattr(reference, "get_object") else reference
                identity = (getattr(reference, "idnum", None), getattr(reference, "generation", None))
                if identity == (None, None):
                    identity = id(node)
                if identity in visited:
                    continue
                visited.add(identity)
                if node.get("/First") is not None:
                    pending.append(node.get("/First"))
                if node.get("/Next") is not None:
                    pending.append(node.get("/Next"))
                destination = node.get("/Dest")
                action = node.get("/A")
                if destination is None and action is not None:
                    if hasattr(action, "get_object"):
                        action = action.get_object()
                    if not hasattr(action, "get"):
                        return "bookmark action is not an inspectable dictionary"
                    action_type = str(action.get("/S", ""))
                    if action_type in {"/GoTo", "/GoToR"}:
                        destination = action.get("/D")
                if destination is None:
                    continue
                result = _bookmark_destination(reader, destination)
                if isinstance(result, str) or result:
                    return result
            except Exception as exc:
                return f"bookmark tree could not be interpreted: {type(exc).__name__}: {exc}"
    return False


def validate_fda_v4_criterion_545(submission_root):
    return _run(
        submission_root,
        "US-eCTD4-545",
        "PDF contains a bookmark that does not inherit the current zoom level.",
        "Set each bookmark destination to inherit the current magnification, using an XYZ destination with a null or zero zoom operand.",
        _has_non_inherit_zoom_bookmark,
    )


def _resolve_relative_link_file_target(file_spec, pdf_path: Path, submission_root: Path):
    """Resolve a package-relative GoToR file specification without opening it."""
    if hasattr(file_spec, "get_object"):
        file_spec = file_spec.get_object()
    if isinstance(file_spec, dict):
        file_spec = file_spec.get("/UF") or file_spec.get("/F")
    if file_spec is None:
        return "remote hyperlink has no interpretable file specification"
    if isinstance(file_spec, bytes):
        try:
            file_spec = file_spec.decode("utf-8")
        except UnicodeDecodeError:
            return "hyperlink file specification is not UTF-8 text"
    target_text = str(file_spec).strip()
    if not target_text:
        return "remote hyperlink file specification is empty"
    windows_path = PureWindowsPath(target_text)
    if Path(target_text).is_absolute() or windows_path.is_absolute():
        return "absolute hyperlink target is outside the relative-file check (see US-eCTD4-552)"
    if re.match(r"^[A-Za-z][A-Za-z0-9+.-]*:", target_text) or target_text.startswith("//"):
        return None
    normalized = target_text.replace(chr(92), "/")
    target = (pdf_path.parent / Path(normalized)).resolve()
    try:
        target.relative_to(submission_root.resolve())
    except ValueError:
        return "hyperlink target escapes the selected submission package"
    return target


def _relative_link_file_target(file_spec, pdf_path: Path, submission_root: Path):
    """Return whether a package-relative file target is absent."""
    target = _resolve_relative_link_file_target(file_spec, pdf_path, submission_root)
    if isinstance(target, str):
        return target
    if target is None:
        return False
    return not target.is_file()


def _broken_link_action(action, pdf_path: Path, submission_root: Path, visited=None):
    """Inspect file-navigation actions without treating URI or internal links as files."""
    if visited is None:
        visited = set()
    if hasattr(action, "get_object"):
        action = action.get_object()
    if isinstance(action, (list, tuple)):
        for item in action:
            result = _broken_link_action(item, pdf_path, submission_root, visited)
            if isinstance(result, str) or result:
                return result
        return False
    if not hasattr(action, "get"):
        return "hyperlink action is not an inspectable dictionary"
    identity = id(action)
    if identity in visited:
        return "hyperlink action chain contains a cycle"
    visited.add(identity)
    action_type = str(action.get("/S", ""))
    result = False
    if action_type == "/GoToR":
        result = _relative_link_file_target(action.get("/F"), pdf_path, submission_root)
    next_action = action.get("/Next")
    if next_action is not None:
        next_result = _broken_link_action(next_action, pdf_path, submission_root, visited)
        if isinstance(next_result, str) or next_result:
            return next_result
    return result


def _has_broken_hyperlink(path: Path, submission_root: Path):
    """Detect package-relative PDF link annotations whose target file is absent."""
    with path.open("rb") as stream:
        reader = PdfReader(stream, strict=False)
        if reader.is_encrypted and not reader.decrypt(""):
            return "password protected (see US-eCTD4-535)"
        for page in reader.pages:
            annotations = page.get("/Annots")
            if annotations is None:
                continue
            for reference in annotations.get_object():
                annotation = reference.get_object() if hasattr(reference, "get_object") else reference
                if str(annotation.get("/Subtype", "")) != "/Link":
                    continue
                action = annotation.get("/A")
                if action is None:
                    # /Dest is an internal page/name destination, not a file hyperlink.
                    continue
                result = _broken_link_action(action, path, submission_root)
                if isinstance(result, str) or result:
                    return result
    return False


def _target_file_open_error(target: Path):
    """Return a diagnostic only when an existing linked file cannot be opened."""
    try:
        with target.open("rb") as stream:
            if target.suffix.casefold() == ".pdf":
                head = stream.read(1024)
                if b"%PDF-" not in head:
                    return True
                stream.seek(0)
                reader = PdfReader(stream, strict=False)
                if reader.is_encrypted and not reader.decrypt(""):
                    return "linked PDF is encrypted and cannot be opened without a password"
                # Force page-tree resolution. An empty or unreadable page tree is
                # a corrupt target, not a successful open.
                if len(reader.pages) < 1:
                    return True
            else:
                stream.read(1)
    except Exception as exc:
        return f"linked file cannot be opened ({type(exc).__name__}: {exc})"
    return False


def _corrupt_link_action(action, pdf_path: Path, submission_root: Path, visited=None):
    """Inspect package-relative file actions for existing but unreadable targets."""
    if visited is None:
        visited = set()
    if hasattr(action, "get_object"):
        action = action.get_object()
    if isinstance(action, (list, tuple)):
        for item in action:
            result = _corrupt_link_action(item, pdf_path, submission_root, visited)
            if isinstance(result, str) or result:
                return result
        return False
    if not hasattr(action, "get"):
        return "hyperlink action is not an inspectable dictionary"
    identity = id(action)
    if identity in visited:
        return "hyperlink action chain contains a cycle"
    visited.add(identity)
    result = False
    if str(action.get("/S", "")) == "/GoToR":
        target = _resolve_relative_link_file_target(action.get("/F"), pdf_path, submission_root)
        if isinstance(target, str):
            return target
        if target is not None and target.is_file():
            result = _target_file_open_error(target)
    next_action = action.get("/Next")
    if next_action is not None:
        next_result = _corrupt_link_action(next_action, pdf_path, submission_root, visited)
        if isinstance(next_result, str) or next_result:
            return next_result
    return result


def _has_corrupt_hyperlink(path: Path, submission_root: Path):
    """Detect links to existing package files that cannot be opened."""
    with path.open("rb") as stream:
        reader = PdfReader(stream, strict=False)
        if reader.is_encrypted and not reader.decrypt(""):
            return "password protected (see US-eCTD4-535)"
        for page in reader.pages:
            annotations = page.get("/Annots")
            if annotations is None:
                continue
            for reference in annotations.get_object():
                annotation = reference.get_object() if hasattr(reference, "get_object") else reference
                if str(annotation.get("/Subtype", "")) != "/Link":
                    continue
                action = annotation.get("/A")
                if action is None:
                    continue
                result = _corrupt_link_action(action, path, submission_root)
                if isinstance(result, str) or result:
                    return result
    return False



def _link_destination_exists(reader, destination):
    """Resolve a local hyperlink destination to a page or named destination."""
    try:
        if isinstance(destination, (str, bytes)):
            name = destination.decode("utf-8") if isinstance(destination, bytes) else str(destination)
            named = reader.named_destinations.get(name)
            if named is None:
                named = reader.named_destinations.get(name.lstrip("/"))
            if named is None:
                return False
            destination = getattr(named, "dest_array", None)
            if destination is None:
                return "named hyperlink destination has no inspectable destination array"
        if hasattr(destination, "dest_array"):
            destination = destination.dest_array
        if hasattr(destination, "get_object"):
            destination = destination.get_object()
        if not isinstance(destination, (list, tuple)) or len(destination) < 2:
            return "hyperlink destination is not an inspectable destination array"
        page_ref = destination[0]
        page_object = page_ref.get_object() if hasattr(page_ref, "get_object") else page_ref
        try:
            reader.get_page_number(page_object)
        except (ValueError, IndexError):
            return False
        return True
    except Exception as exc:
        return f"hyperlink destination could not be resolved: {type(exc).__name__}: {exc}"


def _has_missing_link_destination(path: Path):
    """Detect Link annotations with missing local named destinations or pages."""
    with path.open("rb") as stream:
        reader = PdfReader(stream, strict=False)
        if reader.is_encrypted and not reader.decrypt(""):
            return "password protected (see US-eCTD4-535)"
        for page in reader.pages:
            annotations = page.get("/Annots")
            if annotations is None:
                continue
            for reference in annotations.get_object():
                annotation = reference.get_object() if hasattr(reference, "get_object") else reference
                if str(annotation.get("/Subtype", "")) != "/Link":
                    continue
                destination = annotation.get("/Dest")
                if destination is None:
                    action = annotation.get("/A")
                    if action is None:
                        continue
                    action = action.get_object() if hasattr(action, "get_object") else action
                    if not hasattr(action, "get"):
                        return "hyperlink action is not an inspectable dictionary"
                    # Remote-file and URI actions have separate FDA criteria.
                    if str(action.get("/S", "")) != "/GoTo":
                        continue
                    destination = action.get("/D")
                if destination is None:
                    return "internal hyperlink action has no destination"
                result = _link_destination_exists(reader, destination)
                if isinstance(result, str) or not result:
                    return result if isinstance(result, str) else True
    return False



def _has_multiple_action_hyperlink(path: Path):
    """Detect PDF Link annotations whose action chains trigger multiple actions."""
    with path.open("rb") as stream:
        reader = PdfReader(stream, strict=False)
        if reader.is_encrypted and not reader.decrypt(""):
            return "password protected (see US-eCTD4-535)"
        for page in reader.pages:
            annotations = page.get("/Annots")
            if annotations is None:
                continue
            for reference in annotations.get_object():
                try:
                    annotation = reference.get_object() if hasattr(reference, "get_object") else reference
                    if str(annotation.get("/Subtype", "")) != "/Link":
                        continue
                    action = annotation.get("/A")
                    if action is None:
                        continue
                    result = _bookmark_has_multiple_actions(action)
                    if isinstance(result, str):
                        return result.replace("bookmark", "hyperlink")
                    if result:
                        return True
                except Exception as exc:
                    return f"hyperlink annotation could not be interpreted: {type(exc).__name__}: {exc}"
    return False


def _external_hyperlink_action(action):
    """Return True for a URI hyperlink action, False for internal/non-URI actions."""
    try:
        if hasattr(action, "get_object"):
            action = action.get_object()
        if isinstance(action, (list, tuple)):
            for item in action:
                result = _external_hyperlink_action(item)
                if isinstance(result, str) or result:
                    return result
            return False
        if not hasattr(action, "get"):
            return "hyperlink action is not an inspectable dictionary"
        if str(action.get("/S", "")) == "/URI":
            return True
        next_action = action.get("/Next")
        if next_action is not None:
            return _external_hyperlink_action(next_action)
        return False
    except Exception as exc:
        return f"hyperlink action could not be interpreted: {type(exc).__name__}: {exc}"


def _has_external_hyperlink(path: Path):
    """Detect PDF Link annotations that reference external web or email URIs."""
    with path.open("rb") as stream:
        reader = PdfReader(stream, strict=False)
        if reader.is_encrypted and not reader.decrypt(""):
            return "password protected (see US-eCTD4-535)"
        for page in reader.pages:
            annotations = page.get("/Annots")
            if annotations is None:
                continue
            for reference in annotations.get_object():
                try:
                    annotation = reference.get_object() if hasattr(reference, "get_object") else reference
                    if str(annotation.get("/Subtype", "")) != "/Link":
                        continue
                    action = annotation.get("/A")
                    if action is None:
                        continue
                    result = _external_hyperlink_action(action)
                    if isinstance(result, str) or result:
                        return result
                except Exception as exc:
                    return f"hyperlink annotation could not be interpreted: {type(exc).__name__}: {exc}"
    return False


def _has_inactive_hyperlink(path: Path):
    """Detect Link annotations with neither a direct destination nor an action."""
    with path.open("rb") as stream:
        reader = PdfReader(stream, strict=False)
        if reader.is_encrypted and not reader.decrypt(""):
            return "password protected (see US-eCTD4-535)"
        for page in reader.pages:
            annotations = page.get("/Annots")
            if annotations is None:
                continue
            for reference in annotations.get_object():
                try:
                    annotation = reference.get_object() if hasattr(reference, "get_object") else reference
                    if str(annotation.get("/Subtype", "")) != "/Link":
                        continue
                    # A link annotation with neither destination form is inactive.
                    # Existing but unresolved destinations are handled by US-eCTD4-548.
                    if annotation.get("/Dest") is None and annotation.get("/A") is None:
                        return True
                except Exception as exc:
                    return f"hyperlink annotation could not be interpreted: {type(exc).__name__}: {exc}"
    return False


def _absolute_hyperlink_action(action):
    """Detect absolute file targets in GoToR actions, including chained actions."""
    try:
        if isinstance(action, (list, tuple)):
            for item in action:
                result = _absolute_hyperlink_action(item)
                if isinstance(result, str) or result:
                    return result
            return False
        if hasattr(action, "get_object"):
            action = action.get_object()
        if not hasattr(action, "get"):
            return "hyperlink action is not an inspectable dictionary"
        if str(action.get("/S", "")) == "/GoToR":
            file_spec = action.get("/F")
            if hasattr(file_spec, "get_object"):
                file_spec = file_spec.get_object()
            if isinstance(file_spec, dict):
                file_spec = file_spec.get("/UF") or file_spec.get("/F")
            if file_spec is None:
                return "remote hyperlink has no interpretable file specification"
            if isinstance(file_spec, bytes):
                file_spec = file_spec.decode("utf-8")
            target = str(file_spec).strip()
            if target.casefold().startswith("file://"):
                return True
            if Path(target).is_absolute() or PureWindowsPath(target).is_absolute():
                return True
        next_action = action.get("/Next")
        if next_action is not None:
            return _absolute_hyperlink_action(next_action)
        return False
    except Exception as exc:
        return f"hyperlink action could not be interpreted: {type(exc).__name__}: {exc}"


def _has_non_relative_hyperlink(path: Path):
    """Detect absolute file targets in PDF Link annotation actions."""
    with path.open("rb") as stream:
        reader = PdfReader(stream, strict=False)
        if reader.is_encrypted and not reader.decrypt(""):
            return "password protected (see US-eCTD4-535)"
        for page in reader.pages:
            annotations = page.get("/Annots")
            if annotations is None:
                continue
            for reference in annotations.get_object():
                try:
                    annotation = reference.get_object() if hasattr(reference, "get_object") else reference
                    if str(annotation.get("/Subtype", "")) != "/Link":
                        continue
                    action = annotation.get("/A")
                    if action is None:
                        continue
                    result = _absolute_hyperlink_action(action)
                    if isinstance(result, str) or result:
                        return result
                except Exception as exc:
                    return f"hyperlink annotation could not be interpreted: {type(exc).__name__}: {exc}"
    return False


def _link_zoom_action(reader, action):
    """Inspect local or remote navigation actions for explicit zoom settings."""
    try:
        if hasattr(action, "get_object"):
            action = action.get_object()
        if isinstance(action, (list, tuple)):
            for item in action:
                result = _link_zoom_action(reader, item)
                if isinstance(result, str) or result:
                    return result
            return False
        if not hasattr(action, "get"):
            return "hyperlink action is not an inspectable dictionary"
        action_type = str(action.get("/S", ""))
        if action_type in {"/GoTo", "/GoToR"}:
            destination = action.get("/D")
            if destination is not None:
                result = _bookmark_destination(reader, destination)
                if isinstance(result, str) or result:
                    return result
        next_action = action.get("/Next")
        if next_action is not None:
            return _link_zoom_action(reader, next_action)
        return False
    except Exception as exc:
        return f"hyperlink zoom action could not be interpreted: {type(exc).__name__}: {exc}"


def _has_non_inherit_zoom_hyperlink(path: Path):
    """Detect PDF Link annotations whose explicit destination changes zoom."""
    with path.open("rb") as stream:
        reader = PdfReader(stream, strict=False)
        if reader.is_encrypted and not reader.decrypt(""):
            return "password protected (see US-eCTD4-535)"
        for page in reader.pages:
            annotations = page.get("/Annots")
            if annotations is None:
                continue
            for reference in annotations.get_object():
                try:
                    annotation = reference.get_object() if hasattr(reference, "get_object") else reference
                    if str(annotation.get("/Subtype", "")) != "/Link":
                        continue
                    destination = annotation.get("/Dest")
                    if destination is not None:
                        result = _bookmark_destination(reader, destination)
                        if isinstance(result, str) or result:
                            return result
                    action = annotation.get("/A")
                    if action is not None:
                        result = _link_zoom_action(reader, action)
                        if isinstance(result, str) or result:
                            return result
                except Exception as exc:
                    return f"hyperlink annotation could not be interpreted: {type(exc).__name__}: {exc}"
    return False


def validate_fda_v4_criterion_553(submission_root):
    return _run(
        submission_root,
        "US-eCTD4-553",
        "PDF contains a hyperlink destination that does not inherit the current zoom level.",
        "Set each hyperlink destination to inherit the current magnification, using an XYZ destination with a null or zero zoom operand.",
        _has_non_inherit_zoom_hyperlink,
    )


def validate_fda_v4_criterion_552(submission_root):
    return _run(
        submission_root,
        "US-eCTD4-552",
        "PDF hyperlink references an absolute file location rather than a relative target.",
        "Replace absolute file targets with paths relative to the containing PDF and within the submission package.",
        _has_non_relative_hyperlink,
    )


def validate_fda_v4_criterion_551(submission_root):
    return _run(
        submission_root,
        "US-eCTD4-551",
        "PDF contains a link annotation with no destination or action.",
        "Add a valid internal destination or action to the hyperlink, or remove the inactive link annotation.",
        _has_inactive_hyperlink,
    )


def validate_fda_v4_criterion_550(submission_root):
    return _run(
        submission_root,
        "US-eCTD4-550",
        "PDF hyperlink references an external web or email URI.",
        "Remove external web/email hyperlinks or replace them with references to content within the submitted application.",
        _has_external_hyperlink,
    )


def validate_fda_v4_criterion_549(submission_root):
    return _run(
        submission_root,
        "US-eCTD4-549",
        "PDF hyperlink contains multiple chained actions.",
        "Edit the hyperlink so it performs only one action and remove any chained /Next actions.",
        _has_multiple_action_hyperlink,
    )



def validate_fda_v4_criterion_548(submission_root):
    return _run(
        submission_root,
        "US-eCTD4-548",
        "PDF hyperlink points to a named destination or page that does not exist.",
        "Update the hyperlink to reference an existing named destination or page, or remove the invalid link.",
        _has_missing_link_destination,
    )



def validate_fda_v4_criterion_547(submission_root):
    root = Path(submission_root).resolve()
    return _run(
        root,
        "US-eCTD4-547",
        "PDF contains a hyperlink to a file that exists but cannot be opened.",
        "Replace the unreadable linked file or correct/remove the hyperlink.",
        lambda path: _has_corrupt_hyperlink(path, root),
    )


def validate_fda_v4_criterion_546(submission_root):
    root = Path(submission_root).resolve()
    return _run(
        root,
        "US-eCTD4-546",
        "PDF contains a hyperlink pointing to a file that does not exist.",
        "Restore the referenced file within the submission package or correct/remove the broken hyperlink.",
        lambda path: _has_broken_hyperlink(path, root),
    )
