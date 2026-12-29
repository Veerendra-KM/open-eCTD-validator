"""FDA US-eCTD4-554 study identifier to Trial Summary XPT pre-check."""
from __future__ import annotations
import re
import zipfile
from datetime import date
from pathlib import Path
from lxml import etree
from ..models import Finding
from ..rule_engine import RuleHandlerOutcome
from .ich_cv_package import load_ich_cv_package, _sender_defined_keyword_types
from .message_parser import parse_v4_message
from .context_lifecycle import project_current_contexts
from .fda_history_admission import admit_fda_v4_history

def _xml_root(path: Path) -> etree._Element:
    parser = etree.XMLParser(resolve_entities=False, no_network=True, load_dtd=False, recover=False, huge_tree=False)
    return etree.parse(str(path), parser).getroot()

def _sequence_messages(root: Path) -> list[Path]:
    if not root.is_dir():
        return []
    children = sorted((item for item in root.iterdir() if item.is_dir() and not item.is_symlink() and item.name.isdigit()), key=lambda item: int(item.name))
    if not children and root.name.isdigit():
        children = [root]
    return [folder / "submissionunit.xml" for folder in children if (folder / "submissionunit.xml").is_file() and not (folder / "submissionunit.xml").is_symlink()]

def _safe_document_path(sequence_root: Path, package_root: Path, reference: Path) -> Path | None:
    if reference.is_absolute():
        return None
    try:
        resolved = (sequence_root / reference).resolve(strict=True)
        resolved.relative_to(package_root.resolve())
    except (OSError, ValueError):
        return None
    current = sequence_root
    for part in reference.parts:
        if part in {"", "."}:
            continue
        if part == "..":
            return None
        current = current / part
        if current.is_symlink():
            return None
    return resolved if resolved.is_file() else None

def _study_keyword_values(context, ich_package, sender_types) -> list[str]:
    matches = []
    for code, code_system in context.keyword_pairs:
        keyword_type = ich_package.keyword_type_by_oid.get(code_system)
        if keyword_type is None:
            keyword_type = sender_types.get((code, code_system))
        if keyword_type == "ich_keyword_type_8":
            matches.append(code)
    return matches

def _read_trial_summary_ids(path: Path) -> set[str]:
    try:
        import pyreadstat
    except ImportError as exc:
        raise RuntimeError("The pyreadstat XPT reader is unavailable; install the package dependencies.") from exc
    data, _metadata = pyreadstat.read_xport(str(path), output_format="dict")
    columns = {str(name).upper(): name for name in data}
    values: set[str] = set()
    def add_value(value) -> None:
        if value is None:
            return
        text = str(value).strip()
        if text and text.casefold() not in {"nan", "none", "<na>"}:
            values.add(text)
    study_column = columns.get("STUDYID")
    if study_column is not None:
        for value in data[study_column]:
            add_value(value)
    parameter_column, value_column = columns.get("TSPARMCD"), columns.get("TSVAL")
    if parameter_column is not None and value_column is not None:
        for parameter, value in zip(data[parameter_column], data[value_column]):
            if str(parameter).strip().upper() == "SPREFID":
                add_value(value)
    return values

def validate_fda_v4_criterion_554(submission_root: str | Path, ich_cv_package_path: str | Path | None) -> list[Finding] | RuleHandlerOutcome:
    """Compare Study Id keyword values with STUDYID or TS SPREFID in ts.xpt."""
    root = Path(submission_root).expanduser().resolve()
    if ich_cv_package_path is None:
        return RuleHandlerOutcome("not_evaluable", detail="US-eCTD4-554 requires the official ICH eCTD v4.0 CV package to resolve the Study Id and Study Title keyword type.")
    try:
        ich_package = load_ich_cv_package(ich_cv_package_path)
    except (OSError, ValueError, zipfile.BadZipFile) as exc:
        return RuleHandlerOutcome("not_evaluable", detail=f"The selected ICH CV package could not be loaded for US-eCTD4-554: {exc}")
    message_files = _sequence_messages(root)
    if not message_files:
        return RuleHandlerOutcome("not_evaluable", detail="No regular submissionunit.xml was found in a numeric sequence folder.")
    findings: list[Finding] = []
    unevaluable: list[str] = []
    evaluated = 0
    seen: set[tuple[str, str]] = set()
    for message_file in message_files:
        sequence_root = message_file.parent.resolve()
        try:
            message = parse_v4_message(message_file, implementation_guide_version="1.7")
            sender_types = _sender_defined_keyword_types(_xml_root(message_file), ich_package)
        except (OSError, ValueError, etree.XMLSyntaxError) as exc:
            unevaluable.append(f"{message_file.name}: message could not be parsed ({exc}).")
            continue
        documents = {item.document_id: item for item in message.submission_unit.document_references}
        for context in message.submission_unit.context_of_use:
            document = documents.get(context.document_reference_id or "")
            if document is None or document.file_path is None or document.file_path.name.casefold() != "ts.xpt":
                continue
            study_ids = _study_keyword_values(context, ich_package, sender_types)
            if len(study_ids) != 1:
                unevaluable.append(f"{message_file.name}: referenced ts.xpt has {len(study_ids)} Study Id keyword values; exactly one is required.")
                continue
            study_id = study_ids[0]
            target = _safe_document_path(sequence_root, root, document.file_path)
            if target is None:
                unevaluable.append(f"{message_file.name}: referenced ts.xpt path {str(document.file_path)!r} is missing, unsafe, or outside the package.")
                continue
            identity = (target.as_posix(), study_id)
            if identity in seen:
                continue
            seen.add(identity)
            try:
                trial_summary_ids = _read_trial_summary_ids(target)
            except Exception as exc:
                unevaluable.append(f"{message_file.name}: ts.xpt could not be read ({type(exc).__name__}: {exc}).")
                continue
            if not trial_summary_ids:
                unevaluable.append(f"{message_file.name}: ts.xpt contains neither a usable STUDYID value nor a TSPARMCD=SPREFID / TSVAL value.")
                continue
            evaluated += 1
            if study_id not in trial_summary_ids:
                findings.append(Finding(
                    rule_id="US-eCTD4-554", severity="WARNING",
                    message=f"Study Id keyword value {study_id!r} does not exactly match any STUDYID or SPREFID value in the referenced Trial Summary.",
                    path=target.relative_to(root).as_posix(),
                    recommendation="Ensure the Study Id and Study Title Keyword Definition value matches STUDYID or the SPREFID value in the referenced ts.xpt.",
                    category="FDA eCTD v4.0 study-data validation",
                    source="FDA Specifications for eCTD v4.0 Validation Criteria v1.7, US-eCTD4-554; Study Data Technical Conformance Guide v6.2.1.",
                    technical_detail="Exact, case-sensitive comparison; accepted Trial Summary values: " + ", ".join(sorted(trial_summary_ids)),
                ))
    if unevaluable:
        detail = " ".join(unevaluable[:12])
        if len(unevaluable) > 12:
            detail += f" Additional unevaluable items: {len(unevaluable) - 12}."
        return RuleHandlerOutcome("not_evaluable", findings=tuple(findings), detail=detail)
    if evaluated == 0:
        return RuleHandlerOutcome("not_evaluable", detail="No package-local ts.xpt document with a resolvable Study Id and Study Title keyword was found. US-eCTD4-554 was not treated as passed.")
    return findings


def validate_fda_v4_criterion_555(
    submission_root: str | Path,
    ich_cv_package_path: str | Path | None,
) -> list[Finding] | RuleHandlerOutcome:
    """Detect repeated Study Id values within the same active eCTD heading."""
    root = Path(submission_root).expanduser().resolve()
    if ich_cv_package_path is None:
        return RuleHandlerOutcome(
            "not_evaluable",
            detail="US-eCTD4-555 requires the official ICH eCTD v4.0 CV package to resolve sender-defined Study Id and Study Title keywords.",
        )
    try:
        ich_package = load_ich_cv_package(ich_cv_package_path)
    except (OSError, ValueError, zipfile.BadZipFile) as exc:
        return RuleHandlerOutcome(
            "not_evaluable",
            detail=f"The selected ICH CV package could not be loaded for US-eCTD4-555: {exc}",
        )

    message_files = _sequence_messages(root)
    if not message_files:
        return RuleHandlerOutcome(
            "not_evaluable",
            detail="No regular submissionunit.xml was found in a numeric sequence folder.",
        )

    findings: list[Finding] = []
    unevaluable: list[str] = []
    evaluated = 0
    for message_file in message_files:
        try:
            message = parse_v4_message(message_file, implementation_guide_version="1.7")
            sender_types = _sender_defined_keyword_types(_xml_root(message_file), ich_package)
        except (OSError, ValueError, etree.XMLSyntaxError) as exc:
            unevaluable.append(f"{message_file.name}: message could not be parsed ({exc}).")
            continue

        # A CTD heading is the Context of Use code plus its code-system OID.
        # The Study Id keyword is sender-defined, so resolve its value pair
        # through the application Keyword Definitions and official ICH CV.
        by_heading_and_study: dict[tuple[str, str, str], list[str]] = {}
        for context in message.submission_unit.context_of_use:
            study_ids = [
                code
                for code, code_system in context.keyword_pairs
                if sender_types.get((code, code_system)) == "ich_keyword_type_8"
            ]
            if not study_ids:
                continue
            if context.status_code != "active":
                continue
            if not context.code or not context.code_system:
                unevaluable.append(
                    f"{message_file.name}: Study Id keyword is present on Context of Use "
                    f"{context.context_of_use_id!r}, but its CTD heading code or code system is missing."
                )
                continue
            evaluated += len(study_ids)
            heading = (context.code, context.code_system)
            for study_id in study_ids:
                key = (*heading, study_id)
                by_heading_and_study.setdefault(key, []).append(context.context_of_use_id)

        for (heading_code, heading_system, study_id), context_ids in by_heading_and_study.items():
            if len(context_ids) < 2:
                continue
            findings.append(Finding(
                rule_id="US-eCTD4-555",
                severity="WARNING",
                message=(
                    f"Study Id {study_id!r} is used by {len(context_ids)} Study Id and Study Title "
                    f"keywords under the same eCTD heading {heading_code!r}."
                ),
                path=message_file.relative_to(root).as_posix(),
                recommendation=(
                    "Use a unique Study Id and Study Title keyword value for each study under "
                    "the same eCTD heading, or correct the Context of Use heading assignment."
                ),
                category="FDA eCTD v4.0 study-data validation",
                source="FDA Specifications for eCTD v4.0 Validation Criteria v1.7, US-eCTD4-555; ICH eCTD v4.0 Support Documentation.",
                technical_detail=(
                    f"heading_code={heading_code}; heading_code_system={heading_system}; "
                    f"study_id={study_id}; context_of_use_ids={', '.join(context_ids)}"
                ),
            ))

    if unevaluable:
        detail = " ".join(unevaluable[:12])
        if len(unevaluable) > 12:
            detail += f" Additional unevaluable items: {len(unevaluable) - 12}."
        return RuleHandlerOutcome("not_evaluable", findings=tuple(findings), detail=detail)
    if evaluated == 0:
        return RuleHandlerOutcome(
            "not_evaluable",
            detail="No active Context of Use with a resolvable Study Id and Study Title keyword was found. US-eCTD4-555 was not treated as passed.",
        )
    return findings


def validate_fda_v4_criterion_519(
    submission_root: str | Path,
    ich_cv_package_path: str | Path | None,
    history_manifest_path: str | Path | None = None,
) -> RuleHandlerOutcome:
    """Check duplicate active study datasets over an admitted application history.

    The FDA criterion is history-wide. A single-sequence scan is not sufficient
    because active Contexts of Use persist until suspended or replaced.
    """
    root = Path(submission_root).expanduser().resolve()
    if ich_cv_package_path is None:
        return RuleHandlerOutcome(
            "not_evaluable",
            detail="US-eCTD4-519 requires the official ICH CV package to resolve Study Id keyword types.",
        )
    if history_manifest_path is None:
        return RuleHandlerOutcome(
            "not_evaluable",
            detail=(
                "US-eCTD4-519 requires an admitted FDA application-history manifest. "
                "A local single-sequence scan cannot establish the complete active "
                "Context of Use state."
            ),
        )
    try:
        ich_package = load_ich_cv_package(ich_cv_package_path)
    except (OSError, ValueError, zipfile.BadZipFile) as exc:
        return RuleHandlerOutcome(
            "not_evaluable",
            detail=f"The selected ICH CV package could not be loaded for US-eCTD4-519: {exc}",
        )

    manifest = Path(history_manifest_path).expanduser()
    if not manifest.is_absolute():
        manifest = root / manifest
    admission = admit_fda_v4_history(root, manifest)
    if not admission.admitted:
        details = "; ".join(f"{issue.code}: {issue.message}" for issue in admission.issues)
        return RuleHandlerOutcome(
            "not_evaluable",
            detail="FDA application history admission failed; US-eCTD4-519 was blocked. " + details,
        )

    messages = []
    try:
        for message_path in admission.message_files:
            message = parse_v4_message(message_path, implementation_guide_version="1.7")
            if not message.application_id.strip() or message.application_id != admission.application_id:
                raise ValueError(
                    f"Manifest application_id does not match parsed XML application identity in "
                    f"{message_path.relative_to(root)}."
                )
            sequence = message.submission_unit.sequence_number
            if sequence is None or sequence not in admission.sequence_numbers:
                raise ValueError(
                    f"Parsed sequence number is absent from the admitted inventory in {message_path.relative_to(root)}."
                )
            if message_path.parent.name.isdigit() and int(message_path.parent.name) != sequence:
                raise ValueError(
                    f"Parsed sequence number does not match its folder in {message_path.relative_to(root)}."
                )
            messages.append(message)
    except (OSError, ValueError, etree.XMLSyntaxError) as exc:
        return RuleHandlerOutcome(
            "not_evaluable",
            detail=f"An admitted Submission Unit message could not be reconciled: {exc}",
        )

    lifecycle = project_current_contexts(messages, history_complete=True)
    if lifecycle.status != "resolved":
        return RuleHandlerOutcome(
            "not_evaluable",
            detail="Context of Use lifecycle projection failed; no history-wide duplicate claim was made. "
            + "; ".join(lifecycle.errors),
        )

    sender_types_by_message = {
        message.message_id: _sender_defined_keyword_types(
            _xml_root(message_path), ich_package
        )
        for message_path, message in zip(admission.message_files, messages)
    }
    grouped: dict[tuple[str, str, str], dict[str, Path]] = {}
    unevaluable: list[str] = []
    evaluated_datasets = 0

    for event in lifecycle.current_contexts:
        context = event.context
        message = event.message
        sender_types = sender_types_by_message.get(message.message_id, {})
        study_ids = _study_keyword_values(context, ich_package, sender_types)
        if len(study_ids) != 1:
            unevaluable.append(
                f"Active Context of Use {context.context_of_use_id!r} in sequence "
                f"{event.sequence_number} has {len(study_ids)} resolvable Study Id values."
            )
            continue
        documents = {
            item.document_id: item
            for item in message.submission_unit.document_references
        }
        document = documents.get(context.document_reference_id or "")
        if document is None or document.file_path is None:
            unevaluable.append(
                f"Active Context of Use {context.context_of_use_id!r} has no resolvable Document Reference."
            )
            continue
        if document.file_path.suffix.casefold() != ".xpt":
            continue
        sequence_root = root / str(event.sequence_number)
        target = _safe_document_path(sequence_root, root, document.file_path)
        if target is None:
            unevaluable.append(
                f"Active XPT path {str(document.file_path)!r} in sequence {event.sequence_number} "
                "is missing, unsafe, or outside the package."
            )
            continue
        title = (document.title or "").strip()
        if not title:
            unevaluable.append(
                f"Active XPT document {document.document_id!r} in sequence {event.sequence_number} has no usable title."
            )
            continue
        study_id = study_ids[0]
        key = (study_id.casefold(), target.name.casefold(), title.casefold())
        grouped.setdefault(key, {})[target.resolve().as_posix()] = target
        evaluated_datasets += 1

    findings: list[Finding] = []
    for (study_key, filename, title), distinct in grouped.items():
        if len(distinct) < 2:
            continue
        paths = sorted(target.relative_to(root).as_posix() for target in distinct.values())
        findings.append(Finding(
            rule_id="US-eCTD4-519",
            severity="WARNING",
            message=(
                f"Study {study_key!r} has {len(distinct)} active datasets with the same "
                f"filename {filename!r} and document title {title!r}."
            ),
            path=paths[0],
            recommendation=(
                "Ensure that no more than one dataset with the same filename and document "
                "title is active for the study. Suspend or replace the superseded Context of Use."
            ),
            category="FDA eCTD v4.0 study-data validation",
            source="FDA Specifications for eCTD v4.0 Validation Criteria v1.7, US-eCTD4-519.",
            technical_detail="Active package paths: " + ", ".join(paths),
        ))

    detail = (
        "Evaluated current active Contexts of Use across the explicitly admitted "
        "application history. The manifest verifies local inventory and SHA-256 "
        "integrity against an operator attestation; it does not independently "
        "authenticate the attester or prove the inventory was transmitted to FDA."
    )
    if unevaluable:
        detail += " " + " ".join(unevaluable[:10])
        if len(unevaluable) > 10:
            detail += f" Additional unevaluable items: {len(unevaluable) - 10}."
    if evaluated_datasets == 0:
        return RuleHandlerOutcome(
            "not_evaluable",
            detail=detail + " No active XPT documents with an unambiguous Study Id and title were evaluable.",
        )
    return RuleHandlerOutcome("evaluated", findings=tuple(findings), detail=detail)


STUDY_START_DATE_HEADINGS = {
    "4.2.3.1": "STSTDTC",
    "4.2.3.2": "STSTDTC",
    "4.2.3.4": "STSTDTC",
    "5.3.1.1": "SSTDTC",
    "5.3.1.2": "SSTDTC",
    "5.3.3.1": "SSTDTC",
    "5.3.3.2": "SSTDTC",
    "5.3.3.3": "SSTDTC",
    "5.3.3.4": "SSTDTC",
    "5.3.4": "SSTDTC",
    "5.3.5.1": "SSTDTC",
    "5.3.5.2": "SSTDTC",
}


def _read_trial_summary_start_date(
    path: Path,
    study_id: str,
    parameter_code: str,
) -> bool:
    """Return whether the Trial Summary carries a start date or explicit NA."""
    try:
        import pyreadstat
    except ImportError as exc:
        raise RuntimeError("The pyreadstat XPT reader is unavailable; install the package dependencies.") from exc
    data, _metadata = pyreadstat.read_xport(str(path), output_format="dict")
    columns = {str(name).upper(): name for name in data}
    study_column = columns.get("STUDYID")
    parameter_column = columns.get("TSPARMCD")
    value_column = columns.get("TSVAL")
    missing_reason_column = columns.get("TSVALNF")
    if study_column is None or parameter_column is None or value_column is None:
        raise ValueError("ts.xpt must contain STUDYID, TSPARMCD and TSVAL variables.")

    def clean(value) -> str:
        if value is None:
            return ""
        text = str(value).strip()
        return "" if text.casefold() in {"nan", "none", "<na>"} else text

    study_values = [clean(value) for value in data[study_column]]
    parameter_values = [clean(value).upper() for value in data[parameter_column]]
    trial_values = [clean(value) for value in data[value_column]]
    missing_reasons = (
        [clean(value).upper() for value in data[missing_reason_column]]
        if missing_reason_column is not None
        else [""] * len(study_values)
    )

    matched_study_ids = {
        current_study
        for current_study, parameter, value in zip(study_values, parameter_values, trial_values)
        if current_study and (
            current_study == study_id
            or (parameter == "SPREFID" and value == study_id)
        )
    }
    if not matched_study_ids:
        return False

    def valid_iso_start_date(value: str) -> bool:
        if len(value) < 10 or value[4:5] != "-" or value[7:8] != "-":
            return False
        try:
            date.fromisoformat(value[:10])
        except ValueError:
            return False
        return len(value) == 10 or value[10:11] == "T"

    return any(
        current_study in matched_study_ids
        and parameter == parameter_code
        and (valid_iso_start_date(value) or (not value and missing_reason == "NA"))
        for current_study, parameter, value, missing_reason in zip(
            study_values, parameter_values, trial_values, missing_reasons
        )
    )


def _study_report_document_type_codes(ich_package) -> tuple[str | None, set[str]]:
    """Resolve the three FDA study-report trigger document types from ICH CV."""
    vocabulary = next(
        (
            item for item in ich_package.vocabularies
            if "document-type" in item.vocabulary_id.casefold()
            or "document_type" in item.vocabulary_id.casefold()
        ),
        None,
    )
    if vocabulary is None:
        return None, set()
    accepted_labels = {
        "pre clinical study report",
        "preclinical study report",
        "legacy clinical study report",
        "study report body",
    }
    codes = set()
    for code, label in vocabulary.labels.items():
        normalized = " ".join(label.casefold().replace("-", " ").split())
        if normalized in accepted_labels:
            codes.add(code)
    return vocabulary.code_system_oid, codes


def validate_fda_v4_criterion_516(
    submission_root: str | Path,
    ich_cv_package_path: str | Path | None,
    application_type: str | None = None,
) -> RuleHandlerOutcome:
    """Partially check study start-date Trial Summary data for FDA M4/M5 headings."""
    root = Path(submission_root).expanduser().resolve()
    normalized_application_type = "".join(
        character for character in (application_type or "").casefold()
        if character.isalnum()
    )
    if ich_cv_package_path is None:
        return RuleHandlerOutcome(
            "not_evaluable",
            detail="US-eCTD4-516 requires the official ICH CV package to resolve Study Id keywords and CTD heading codes.",
        )
    try:
        ich_package = load_ich_cv_package(ich_cv_package_path)
    except (OSError, ValueError, zipfile.BadZipFile) as exc:
        return RuleHandlerOutcome(
            "not_evaluable",
            detail=f"The selected ICH CV package could not be loaded for US-eCTD4-516: {exc}",
        )

    context_vocabulary = next(
        (item for item in ich_package.vocabularies if item.vocabulary_id == "ich-context-of-use"),
        None,
    )
    document_type_oid, study_report_document_type_codes = _study_report_document_type_codes(ich_package)
    if context_vocabulary is None or not context_vocabulary.code_system_oid:
        return RuleHandlerOutcome(
            "not_evaluable",
            detail="The selected ICH CV package does not expose the ICH Context of Use vocabulary OID.",
        )

    message_files = _sequence_messages(root)
    if not message_files:
        return RuleHandlerOutcome(
            "not_evaluable",
            detail="No regular submissionunit.xml was found in a numeric sequence folder.",
        )

    findings: list[Finding] = []
    unevaluable: list[str] = []
    evaluated_studies = 0
    excluded_commercial_ind = False

    for message_file in message_files:
        sequence_root = message_file.parent.resolve()
        try:
            message = parse_v4_message(message_file, implementation_guide_version="1.7")
            sender_types = _sender_defined_keyword_types(_xml_root(message_file), ich_package)
        except (OSError, ValueError, etree.XMLSyntaxError) as exc:
            unevaluable.append(f"{message_file.name}: message could not be parsed ({exc}).")
            continue

        documents = {item.document_id: item for item in message.submission_unit.document_references}
        study_requirements: dict[tuple[str, str], str] = {}
        study_ts_documents: dict[str, list[Path]] = {}
        study_data_triggers: set[str] = set()

        for context in message.submission_unit.context_of_use:
            if context.status_code != "active":
                continue
            study_ids = _study_keyword_values(context, ich_package, sender_types)
            if not study_ids:
                continue
            if len(study_ids) != 1:
                unevaluable.append(
                    f"{message_file.name}: active Context of Use {context.context_of_use_id!r} "
                    f"has {len(study_ids)} Study Id values; exactly one is required."
                )
                continue
            study_id = study_ids[0]
            document = documents.get(context.document_reference_id or "")
            if document is not None and document.file_path is not None:
                filename = document.file_path.name.casefold()
                if document.file_path.suffix.casefold() == ".xpt" and filename != "ts.xpt":
                    study_data_triggers.add(study_id)
                if filename == "ts.xpt":
                    target = _safe_document_path(sequence_root, root, document.file_path)
                    if target is None:
                        unevaluable.append(
                            f"{message_file.name}: ts.xpt for Study Id {study_id!r} is missing, unsafe, or outside the package."
                        )
                    else:
                        study_ts_documents.setdefault(study_id, []).append(target)
            has_study_report_document_type = bool(
                document_type_oid and any(
                    code_system == document_type_oid and code in study_report_document_type_codes
                    for code, code_system in context.keyword_pairs
                )
            )
            if not context.code or not context.code_system:
                unevaluable.append(
                    f"{message_file.name}: Study Id {study_ids[0]!r} has no CTD heading code or code system."
                )
                continue
            if context.code_system != context_vocabulary.code_system_oid:
                continue
            if context.code not in context_vocabulary.codes:
                unevaluable.append(
                    f"{message_file.name}: Context of Use code {context.code!r} is not present in the selected ICH Context of Use vocabulary."
                )
                continue

            label = context_vocabulary.labels.get(context.code, "")
            heading_text = f"{context.code} {label}"
            heading_values = set(re.findall(r"(?<!\d)([45]\.\d+(?:\.\d+)+)(?!\d)", heading_text))
            requirement = next(
                (
                    (heading, parameter)
                    for heading, parameter in STUDY_START_DATE_HEADINGS.items()
                    if heading in heading_values
                ),
                None,
            )
            if requirement is None:
                continue
            heading, parameter_code = requirement
            if heading.startswith("4") and has_study_report_document_type:
                study_data_triggers.add(study_id)
            if heading.startswith("5"):
                if normalized_application_type == "commercialind":
                    excluded_commercial_ind = True
                    continue
                if normalized_application_type not in {"nda", "bla", "anda"}:
                    unevaluable.append(
                        f"{message_file.name}: clinical Study Id {study_id!r} applicability cannot be resolved without an explicit NDA, BLA or ANDA application type; commercial IND is excluded by FDA TCG Table 6."
                    )
                    continue
            key = (study_id, heading)
            study_requirements[key] = parameter_code

        for (study_id, heading), parameter_code in study_requirements.items():
            if study_id not in study_data_triggers:
                continue
            ts_files = sorted(
                {path.resolve() for path in study_ts_documents.get(study_id, [])},
                key=lambda path: path.as_posix(),
            )
            if not ts_files:
                findings.append(Finding(
                    rule_id="US-eCTD4-516",
                    severity="ERROR",
                    message=(
                        f"Study {study_id!r} in CTD section {heading} has no active, "
                        "package-local ts.xpt Trial Summary dataset."
                    ),
                    path=message_file.relative_to(root).as_posix(),
                    recommendation=(
                        "Submit an active ts.xpt dataset for the study and include the applicable "
                        f"{parameter_code} study start-date parameter."
                    ),
                    category="FDA eCTD v4.0 study-data validation",
                    source="FDA Specifications for eCTD v4.0 Validation Criteria v1.7, US-eCTD4-516.",
                    technical_detail=f"study_id={study_id}; ctd_heading={heading}; required_parameter={parameter_code}",
                ))
                evaluated_studies += 1
                continue
            if len(ts_files) > 1:
                unevaluable.append(
                    f"{message_file.name}: Study Id {study_id!r} in section {heading} has multiple active ts.xpt references."
                )
                continue
            target = ts_files[0]
            try:
                has_start_date = _read_trial_summary_start_date(target, study_id, parameter_code)
            except Exception as exc:
                unevaluable.append(
                    f"{message_file.name}: ts.xpt for Study Id {study_id!r} could not be read ({type(exc).__name__}: {exc})."
                )
                continue
            evaluated_studies += 1
            if not has_start_date:
                findings.append(Finding(
                    rule_id="US-eCTD4-516",
                    severity="ERROR",
                    message=(
                        f"Study {study_id!r} in CTD section {heading} has no usable "
                        f"{parameter_code} study start-date information in ts.xpt."
                    ),
                    path=target.relative_to(root).as_posix(),
                    recommendation=(
                        f"Add the applicable {parameter_code} row to ts.xpt for the study, "
                        "with a study start date in TSVAL or an explicit TSVALNF='NA' reason."
                    ),
                    category="FDA eCTD v4.0 study-data validation",
                    source="FDA Specifications for eCTD v4.0 Validation Criteria v1.7, US-eCTD4-516; FDA Study Data Technical Conformance Guide v6.3.",
                    technical_detail=f"study_id={study_id}; ctd_heading={heading}; required_parameter={parameter_code}",
                ))

    detail = (
        "This partial pre-check evaluates the supplied submissionunit.xml messages only. "
        "It does not reconstruct active study Context of Use state across prior sequences. "
        "It applies the FDA TCG trigger when a non-ts.xpt XPT dataset or one of the "
        "three recognized study-report document types is referenced; full application "
        "type and study-date applicability is not inferred."
    )
    if unevaluable:
        detail += " " + " ".join(unevaluable[:10])
        if len(unevaluable) > 10:
            detail += f" Additional unevaluable items: {len(unevaluable) - 10}."
    if evaluated_studies == 0 and not unevaluable and not findings:
        if excluded_commercial_ind:
            return RuleHandlerOutcome(
                "not_applicable",
                detail="FDA Study Data Technical Conformance Guide Table 6 excludes clinical commercial IND study-data rejection criteria.",
            )
        return RuleHandlerOutcome(
            "not_applicable",
            detail="No active Study Id contexts with FDA Technical Conformance Guide applicability triggers were found in the specified Module 4/5 headings.",
        )
    if evaluated_studies == 0:
        detail += " No active Study Id contexts with FDA Technical Conformance Guide applicability triggers in the specified Module 4/5 headings were evaluable."
    return RuleHandlerOutcome("not_evaluable", findings=tuple(findings), detail=detail)


def _standardized_dataset_document_type(path: Path, heading: str) -> tuple[str | None, str | None]:
    parts = [part.casefold() for part in path.parts]
    if "analysis" in parts and "adam" in parts and (
        "datasets" in parts or "split" in parts
    ):
        return "analysis-dataset-adam", "analysis"
    if "tabulations" in parts and "send" in parts:
        return "data-tabulation-dataset-send", "tabulation"
    if "tabulations" in parts and "sdtm" in parts:
        return "data-tabulation-dataset-sdtm", "tabulation"
    if "tabulations" in parts and "split" in parts:
        if heading.startswith("4"):
            return "data-tabulation-dataset-send", "tabulation"
        return "data-tabulation-dataset-sdtm", "tabulation"
    return None, None


def _expected_define_document_type(path: Path, heading: str) -> str | None:
    parts = [part.casefold() for part in path.parts]
    if "analysis" in parts and "adam" in parts:
        return "analysis-data-definition"
    if "tabulations" in parts and any(value in parts for value in ("send", "sdtm", "split")):
        return "data-tabulation-data-definition"
    return None


def validate_fda_v4_criterion_517(
    submission_root: str | Path,
    ich_cv_package_path: str | Path | None,
) -> RuleHandlerOutcome:
    """Partially validate document type keywords for standardized XPT and define.xml."""
    root = Path(submission_root).expanduser().resolve()
    if ich_cv_package_path is None:
        return RuleHandlerOutcome(
            "not_evaluable",
            detail="US-eCTD4-517 requires the official ICH CV package to resolve CTD headings and document type vocabulary.",
        )
    try:
        ich_package = load_ich_cv_package(ich_cv_package_path)
    except (OSError, ValueError, zipfile.BadZipFile) as exc:
        return RuleHandlerOutcome(
            "not_evaluable",
            detail=f"The selected ICH CV package could not be loaded for US-eCTD4-517: {exc}",
        )

    context_vocabulary = next(
        (item for item in ich_package.vocabularies if item.vocabulary_id == "ich-context-of-use"),
        None,
    )
    document_type_vocabulary = next(
        (
            item for item in ich_package.vocabularies
            if "document-type" in item.vocabulary_id.casefold()
            or "document_type" in item.vocabulary_id.casefold()
        ),
        None,
    )
    expected_codes = {
        "data-tabulation-dataset-sdtm",
        "data-tabulation-dataset-send",
        "analysis-dataset-adam",
        "data-tabulation-data-definition",
        "analysis-data-definition",
    }
    if (
        context_vocabulary is None
        or not context_vocabulary.code_system_oid
        or document_type_vocabulary is None
        or not document_type_vocabulary.code_system_oid
        or not expected_codes.issubset(document_type_vocabulary.codes)
    ):
        return RuleHandlerOutcome(
            "not_evaluable",
            detail="The selected ICH CV package does not contain the required Context of Use and FDA study-data document type codes.",
        )

    message_files = _sequence_messages(root)
    if not message_files:
        return RuleHandlerOutcome(
            "not_evaluable",
            detail="No regular submissionunit.xml was found in a numeric sequence folder.",
        )

    findings: list[Finding] = []
    unevaluable: list[str] = []
    checked_files = 0

    for message_file in message_files:
        sequence_root = message_file.parent.resolve()
        try:
            message = parse_v4_message(message_file, implementation_guide_version="1.7")
            sender_types = _sender_defined_keyword_types(_xml_root(message_file), ich_package)
        except (OSError, ValueError, etree.XMLSyntaxError) as exc:
            unevaluable.append(f"{message_file.name}: message could not be parsed ({exc}).")
            continue

        documents = {item.document_id: item for item in message.submission_unit.document_references}
        study_families: dict[str, set[str]] = {}
        candidates: list[tuple[str, str, str | None, Path, str]] = []

        for context in message.submission_unit.context_of_use:
            if context.status_code != "active":
                continue
            study_ids = _study_keyword_values(context, ich_package, sender_types)
            if len(study_ids) != 1:
                continue
            if context.code_system != context_vocabulary.code_system_oid or not context.code:
                continue
            if context.code not in context_vocabulary.codes:
                unevaluable.append(
                    f"{message_file.name}: Context of Use code {context.code!r} is not present in the selected ICH Context of Use vocabulary."
                )
                continue
            label = context_vocabulary.labels.get(context.code, "")
            heading_text = f"{context.code} {label}"
            heading_values = set(re.findall(r"(?<!\d)([45]\.\d+(?:\.\d+)+)(?!\d)", heading_text))
            heading = next((value for value in STUDY_START_DATE_HEADINGS if value in heading_values), None)
            if heading is None:
                continue

            document = documents.get(context.document_reference_id or "")
            if document is None or document.file_path is None:
                continue
            filename = document.file_path.name.casefold()
            if filename != "define.xml" and document.file_path.suffix.casefold() != ".xpt":
                continue
            if filename == "ts.xpt":
                continue
            target = _safe_document_path(sequence_root, root, document.file_path)
            if target is None:
                unevaluable.append(
                    f"{message_file.name}: standardized dataset path {str(document.file_path)!r} is missing, unsafe, or outside the package."
                )
                continue

            actual_codes = [
                code for code, code_system in context.keyword_pairs
                if code_system == document_type_vocabulary.code_system_oid
            ]
            if filename == "define.xml":
                expected = _expected_define_document_type(document.file_path, heading)
                candidates.append((
                    study_ids[0], document.document_id, expected, target, heading,
                    context.context_of_use_id, actual_codes,
                ))
                continue

            expected, family = _standardized_dataset_document_type(document.file_path, heading)
            if expected is None or family is None:
                continue
            study_families.setdefault(study_ids[0], set()).add(family)
            candidates.append((
                study_ids[0], document.document_id, expected, target, heading,
                context.context_of_use_id, actual_codes,
            ))

        checked = set()
        for study_id, document_id, expected, target, heading, context_id, actual_codes in candidates:
            if expected is None:
                families = study_families.get(study_id, set())
                if families == {"analysis"}:
                    expected = "analysis-data-definition"
                elif families == {"tabulation"}:
                    expected = "data-tabulation-data-definition"
                else:
                    unevaluable.append(
                        f"{message_file.name}: define.xml for Study Id {study_id!r} cannot be associated unambiguously with one standardized dataset family."
                    )
                    continue
            key = (study_id, document_id, context_id, expected)
            if key in checked:
                continue
            checked.add(key)
            checked_files += 1
            if len(actual_codes) != 1 or actual_codes[0] != expected:
                findings.append(Finding(
                    rule_id="US-eCTD4-517",
                    severity="ERROR",
                    message=(
                        f"Standardized study-data document {target.name!r} for Study Id "
                        f"{study_id!r} uses document type {actual_codes!r}; expected {expected!r}."
                    ),
                    path=target.relative_to(root).as_posix(),
                    recommendation=f"Use the document type keyword {expected!r} for this standardized dataset or define.xml.",
                    category="FDA eCTD v4.0 study-data validation",
                    source="FDA Specifications for eCTD v4.0 Validation Criteria v1.7, US-eCTD4-517; FDA Study Data Technical Conformance Guide v6.3.",
                    technical_detail=f"study_id={study_id}; ctd_heading={heading}; actual_document_types={actual_codes}; expected_document_type={expected}",
                ))

    detail = (
        "This partial pre-check examines standardized XPT files and define.xml files "
        "whose folder structure identifies SEND, SDTM or ADaM. It evaluates only the "
        "supplied submissionunit.xml messages and does not reconstruct prior-sequence "
        "active Context of Use state or validate all possible standardized folder layouts."
    )
    if unevaluable:
        detail += " " + " ".join(unevaluable[:10])
        if len(unevaluable) > 10:
            detail += f" Additional unevaluable items: {len(unevaluable) - 10}."
    if checked_files == 0 and not findings and not unevaluable:
        return RuleHandlerOutcome(
            "not_applicable",
            detail="No standardized SEND, SDTM or ADaM dataset/define.xml references in the specified Module 4/5 headings were evaluable.",
        )
    return RuleHandlerOutcome("not_evaluable", findings=tuple(findings), detail=detail)


def validate_fda_v4_criterion_518(
    submission_root: str | Path,
    ich_cv_package_path: str | Path | None,
) -> RuleHandlerOutcome:
    """Partially check required DM/ADSL and define.xml files for standardized studies."""
    root = Path(submission_root).expanduser().resolve()
    if ich_cv_package_path is None:
        return RuleHandlerOutcome(
            "not_evaluable",
            detail="US-eCTD4-518 requires the official ICH CV package to resolve Study Id keywords and CTD headings.",
        )
    try:
        ich_package = load_ich_cv_package(ich_cv_package_path)
    except (OSError, ValueError, zipfile.BadZipFile) as exc:
        return RuleHandlerOutcome(
            "not_evaluable",
            detail=f"The selected ICH CV package could not be loaded for US-eCTD4-518: {exc}",
        )

    context_vocabulary = next(
        (item for item in ich_package.vocabularies if item.vocabulary_id == "ich-context-of-use"),
        None,
    )
    if context_vocabulary is None or not context_vocabulary.code_system_oid:
        return RuleHandlerOutcome(
            "not_evaluable",
            detail="The selected ICH CV package does not expose the ICH Context of Use vocabulary OID.",
        )

    message_files = _sequence_messages(root)
    if not message_files:
        return RuleHandlerOutcome(
            "not_evaluable",
            detail="No regular submissionunit.xml was found in a numeric sequence folder.",
        )

    findings: list[Finding] = []
    unevaluable: list[str] = []
    evaluated_families = 0

    for message_file in message_files:
        sequence_root = message_file.parent.resolve()
        try:
            message = parse_v4_message(message_file, implementation_guide_version="1.7")
            sender_types = _sender_defined_keyword_types(_xml_root(message_file), ich_package)
        except (OSError, ValueError, etree.XMLSyntaxError) as exc:
            unevaluable.append(f"{message_file.name}: message could not be parsed ({exc}).")
            continue

        documents = {item.document_id: item for item in message.submission_unit.document_references}
        family_files: dict[tuple[str, str], dict[str, Path]] = {}
        define_files: dict[tuple[str, str], set[Path]] = {}
        root_defines: dict[str, set[Path]] = {}
        ambiguous_root_define_studies: set[str] = set()

        for context in message.submission_unit.context_of_use:
            if context.status_code != "active":
                continue
            study_ids = _study_keyword_values(context, ich_package, sender_types)
            if len(study_ids) != 1:
                continue
            study_id = study_ids[0]
            if context.code_system != context_vocabulary.code_system_oid or not context.code:
                continue
            if context.code not in context_vocabulary.codes:
                unevaluable.append(
                    f"{message_file.name}: Context of Use code {context.code!r} is not present in the selected ICH Context of Use vocabulary."
                )
                continue
            label = context_vocabulary.labels.get(context.code, "")
            heading_text = f"{context.code} {label}"
            heading_values = set(re.findall(r"(?<!\d)([45]\.\d+(?:\.\d+)+)(?!\d)", heading_text))
            heading = next((value for value in STUDY_START_DATE_HEADINGS if value in heading_values), None)
            if heading is None:
                continue

            document = documents.get(context.document_reference_id or "")
            if document is None or document.file_path is None:
                continue
            filename = document.file_path.name.casefold()
            if filename != "define.xml" and document.file_path.suffix.casefold() != ".xpt":
                continue
            target = _safe_document_path(sequence_root, root, document.file_path)
            if target is None:
                unevaluable.append(
                    f"{message_file.name}: study-data file {str(document.file_path)!r} is missing, unsafe, or outside the package."
                )
                continue

            if filename == "define.xml":
                path_parts = [part.casefold() for part in document.file_path.parts]
                if "analysis" in path_parts and "adam" in path_parts:
                    family = "adam"
                elif "tabulations" in path_parts and "send" in path_parts:
                    family = "send"
                elif "tabulations" in path_parts and "sdtm" in path_parts:
                    family = "sdtm"
                elif "tabulations" in path_parts and "split" in path_parts:
                    family = "send" if heading.startswith("4") else "sdtm"
                else:
                    root_defines.setdefault(study_id, set()).add(target)
                    continue
                define_files.setdefault((study_id, family), set()).add(target)
                continue

            expected, _family_kind = _standardized_dataset_document_type(document.file_path, heading)
            if expected == "data-tabulation-dataset-send":
                family = "send"
            elif expected == "data-tabulation-dataset-sdtm":
                family = "sdtm"
            elif expected == "analysis-dataset-adam":
                family = "adam"
            else:
                continue
            family_files.setdefault((study_id, family), {})[target.name.casefold()] = target

        for study_id, paths in root_defines.items():
            families = {
                family for current_study, family in family_files
                if current_study == study_id
            }
            if len(families) != 1:
                ambiguous_root_define_studies.add(study_id)
                unevaluable.append(
                    f"{message_file.name}: root-level define.xml for Study Id {study_id!r} cannot be associated unambiguously with one SEND, SDTM or ADaM family."
                )
                continue
            family = next(iter(families))
            define_files.setdefault((study_id, family), set()).update(paths)

        for (study_id, family), files in family_files.items():
            evaluated_families += 1
            required_dataset = "adsl.xpt" if family == "adam" else "dm.xpt"
            representative = next(iter(files.values()))
            if required_dataset not in files:
                findings.append(Finding(
                    rule_id="US-eCTD4-518",
                    severity="ERROR",
                    message=f"Study {study_id!r} has standardized {family.upper()} data but is missing the required {required_dataset} dataset.",
                    path=representative.relative_to(root).as_posix(),
                    recommendation=f"Submit the required {required_dataset} dataset for the {family.upper()} study-data family.",
                    category="FDA eCTD v4.0 study-data validation",
                    source="FDA Specifications for eCTD v4.0 Validation Criteria v1.7, US-eCTD4-518.",
                    technical_detail=f"study_id={study_id}; family={family}; required_dataset={required_dataset}",
                ))
            if not define_files.get((study_id, family)) and study_id not in ambiguous_root_define_studies:
                findings.append(Finding(
                    rule_id="US-eCTD4-518",
                    severity="ERROR",
                    message=f"Study {study_id!r} has standardized {family.upper()} data but no corresponding define.xml file.",
                    path=representative.relative_to(root).as_posix(),
                    recommendation=f"Submit the corresponding define.xml file for the {family.upper()} study-data family.",
                    category="FDA eCTD v4.0 study-data validation",
                    source="FDA Specifications for eCTD v4.0 Validation Criteria v1.7, US-eCTD4-518.",
                    technical_detail=f"study_id={study_id}; family={family}; required_file=define.xml",
                ))

    detail = (
        "This partial pre-check checks active standardized SEND, SDTM and ADaM "
        "folder references in the supplied submissionunit.xml messages only. "
        "It does not reconstruct prior-sequence active Context of Use state or "
        "resolve every possible folder layout."
    )
    if unevaluable:
        detail += " " + " ".join(unevaluable[:10])
        if len(unevaluable) > 10:
            detail += f" Additional unevaluable items: {len(unevaluable) - 10}."
    if evaluated_families == 0 and not findings and not unevaluable:
        return RuleHandlerOutcome(
            "not_applicable",
            detail="No active standardized SEND, SDTM or ADaM dataset folders were evaluable in the specified Module 4/5 headings.",
        )
    return RuleHandlerOutcome("not_evaluable", findings=tuple(findings), detail=detail)
