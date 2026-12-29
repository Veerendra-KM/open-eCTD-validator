"""FDA US-eCTD4-522 promotional material issue-date pre-check.

The evaluator is deliberately gated by the supplied FDA Regional CV package.
It resolves the FDA context and keyword-definition vocabularies instead of
guessing from filenames, titles, or literal code values.
"""
from __future__ import annotations

import re
import zipfile
from datetime import datetime
from pathlib import Path

from lxml import etree

from ..models import Finding
from ..rule_engine import RuleHandlerOutcome
from .fda_cv_validation import FDA_SUBMISSION_TYPE_OID, load_fda_cv_applicability
from .message_parser import parse_v4_message


def _local(node: etree._Element) -> str:
    return etree.QName(node).localname if isinstance(node.tag, str) else ""


def _norm(value: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", value.casefold()).strip("-")


def _genericode_lists(package_path: str | Path) -> list[dict]:
    """Read code/description rows and canonical OIDs from an FDA CV ZIP."""
    result: list[dict] = []
    with zipfile.ZipFile(package_path) as archive:
        for name in archive.namelist():
            if not name.lower().endswith((".xml", ".gc")):
                continue
            try:
                root = etree.fromstring(archive.read(name))
            except (etree.XMLSyntaxError, KeyError):
                continue
            if _local(root) != "CodeList":
                continue
            oid = next(
                ((node.text or "").strip().removeprefix("urn:oid:")
                 for node in root.iter() if _local(node) == "CanonicalVersionUri"),
                "",
            )
            rows = []
            for row in root.iter():
                if _local(row) != "Row":
                    continue
                values = {}
                for value in row:
                    if _local(value) != "Value":
                        continue
                    column = value.get("ColumnRef")
                    simple = next(
                        ((child.text or "").strip() for child in value if _local(child) == "SimpleValue"),
                        "",
                    )
                    if column:
                        values[column.casefold()] = simple
                code = values.get("code", "")
                label = next(
                    (values.get(key, "") for key in ("description", "label", "displayname", "name")
                     if values.get(key, "")),
                    "",
                )
                status = values.get("status", "active")
                if code:
                    rows.append({"code": code, "label": label, "status": status})
            if oid and rows:
                result.append({"name": name, "oid": oid, "rows": rows})
    return result


def _select_list(lists: list[dict], *, filename_terms: tuple[str, ...], label_predicate):
    candidates = []
    for item in lists:
        filename = _norm(Path(item["name"]).name)
        if not all(term in filename for term in filename_terms):
            continue
        matches = [row for row in item["rows"] if row["status"].casefold() == "active" and label_predicate(_norm(row["label"]))]
        if matches:
            candidates.append((item, matches))
    if len(candidates) != 1:
        raise ValueError(
            f"FDA CV list selection was ambiguous for {filename_terms}: found {len(candidates)} matching lists."
        )
    return candidates[0]


def _resolve_cv_evidence(package_path: str | Path) -> dict:
    lists = _genericode_lists(package_path)
    keyword_list, keyword_rows = _select_list(
        lists,
        filename_terms=("keyword", "definition", "type"),
        label_predicate=lambda label: "issue-date" in label or ("promotional-material" in label and ("doc-type" in label or "document-type" in label)),
    )
    context_list, context_rows = _select_list(
        lists,
        filename_terms=("context", "use"),
        label_predicate=lambda label: "material" in label and ("1-15-2-1" in label or label == "material"),
    )
    promotional_list, promotional_rows = _select_list(
        lists,
        filename_terms=("promotional",),
        label_predicate=lambda label: label == "promotional-2253",
    )
    issue_rows = [row for row in keyword_rows if "issue-date" in _norm(row["label"])]
    promotional_type_rows = [row for row in keyword_rows if "promotional-material-doc-type" in _norm(row["label"])]
    material_rows = [
        row for row in context_rows
        if "1-15-2-1" in _norm(row["label"]) or _norm(row["label"]) == "material"
    ]
    promo_rows = [row for row in promotional_rows if _norm(row["label"]) == "promotional-2253"]
    if any(len(items) != 1 for items in (issue_rows, promotional_type_rows, material_rows, promo_rows)):
        raise ValueError("FDA promotional CV values are missing or ambiguous in the selected package.")
    return {
        "keyword_type_oid": keyword_list["oid"],
        "issue_date_type": issue_rows[0]["code"],
        "promotional_doc_type_type": promotional_type_rows[0]["code"],
        "context_oid": context_list["oid"],
        "material_context_code": material_rows[0]["code"],
        "promotional_doc_oid": promotional_list["oid"],
        "promotional_2253_code": promo_rows[0]["code"],
    }


def _resolve_form_evidence(package_path: str | Path) -> dict:
    """Resolve the FDA form-type keyword and Form FDA 2253 from Regional CV."""
    lists = _genericode_lists(package_path)
    keyword_list, keyword_rows = _select_list(
        lists,
        filename_terms=("keyword", "definition", "type"),
        label_predicate=lambda label: label == "form-type",
    )
    form_list, form_rows = _select_list(
        lists,
        filename_terms=("form", "type"),
        label_predicate=lambda label: "2253" in label,
    )
    form_type_rows = [row for row in keyword_rows if _norm(row["label"]) == "form-type"]
    form_2253_rows = [row for row in form_rows if "2253" in _norm(row["label"])]
    if len(form_type_rows) != 1 or len(form_2253_rows) != 1:
        raise ValueError("FDA Form Type keyword or Form FDA 2253 CV value is missing or ambiguous.")
    return {
        "keyword_type_oid": keyword_list["oid"],
        "form_type_type": form_type_rows[0]["code"],
        "form_oid": form_list["oid"],
        "form_2253_code": form_2253_rows[0]["code"],
    }


def validate_fda_v4_criterion_522(
    submission_root: str | Path,
    fda_cv_package_path: str | Path | None,
) -> RuleHandlerOutcome:
    """Check issue-date keywords on promotional Material Contexts of Use."""
    root = Path(submission_root).expanduser().resolve()
    if not fda_cv_package_path:
        return RuleHandlerOutcome(
            "not_evaluable",
            detail="US-eCTD4-522 requires the official FDA Regional CV package v1.2.",
        )
    try:
        cv = load_fda_cv_applicability(fda_cv_package_path)
        evidence = _resolve_cv_evidence(fda_cv_package_path)
    except (OSError, ValueError, zipfile.BadZipFile, etree.XMLSyntaxError) as exc:
        return RuleHandlerOutcome(
            "not_evaluable",
            detail=f"FDA promotional controlled-vocabulary evidence could not be resolved: {exc}",
        )

    messages = sorted(
        path for path in root.rglob("submissionunit.xml")
        if path.is_file() and not path.is_symlink()
    )
    if not messages:
        return RuleHandlerOutcome(
            "not_evaluable",
            detail="No submissionunit.xml files were found for US-eCTD4-522.",
        )

    findings: list[Finding] = []
    applicable_messages = 0
    evaluated_materials = 0
    unevaluable: list[str] = []

    for message_path in messages:
        try:
            message = parse_v4_message(message_path, implementation_guide_version="1.9")
        except (OSError, ValueError, etree.XMLSyntaxError) as exc:
            unevaluable.append(f"{message_path.name}: {exc}")
            continue

        submission_codes = [
            item.code for item in message.submission_unit.submissions
            if item.code_system == FDA_SUBMISSION_TYPE_OID and item.code
        ]
        if not submission_codes:
            continue
        if len(submission_codes) != 1:
            unevaluable.append(
                f"{message_path.name}: promotional applicability is ambiguous because "
                f"{len(submission_codes)} FDA Submission Type codes were found."
            )
            continue
        submission_label = cv.submission_type_labels.get(submission_codes[0])
        if submission_label is None:
            unevaluable.append(
                f"{message_path.name}: FDA Submission Type {submission_codes[0]!r} "
                "is not present in the supplied active CV v1.2 table."
            )
            continue
        if "promotional" not in submission_label.casefold():
            continue

        definitions: dict[tuple[str, str], list[tuple[str, str]]] = {}
        for definition in message.keyword_definitions:
            if definition.code_system != evidence["keyword_type_oid"]:
                continue
            for value in definition.values:
                if value.code and value.code_system:
                    definitions.setdefault((value.code, value.code_system), []).append(
                        (definition.code or "", value.display_name or "")
                    )

        promotional_2253_present = False
        for context in message.submission_unit.context_of_use:
            if context.status_code != "active":
                continue
            for pair in context.keyword_pairs:
                for type_code, _display in definitions.get(pair, []):
                    if (
                        type_code == evidence["promotional_doc_type_type"]
                        and pair[1] == evidence["promotional_doc_oid"]
                        and pair[0] == evidence["promotional_2253_code"]
                    ):
                        promotional_2253_present = True

        if not promotional_2253_present:
            unevaluable.append(
                f"{message_path.name}: promotional Submission Type was identified, but "
                "no active promotional-material-doc-type=promotional 2253 evidence was resolved."
            )
            continue

        for context in message.submission_unit.context_of_use:
            if (
                context.status_code != "active"
                or context.code_system != evidence["context_oid"]
                or context.code != evidence["material_context_code"]
            ):
                continue
            evaluated_materials += 1
            issue_date_present = False
            for pair in context.keyword_pairs:
                for type_code, _display in definitions.get(pair, []):
                    if type_code == evidence["issue_date_type"]:
                        issue_date_present = True
            if not issue_date_present:
                findings.append(Finding(
                    rule_id="US-eCTD4-522",
                    severity="WARNING",
                    message="An active promotional Material Context of Use in a 2253 submission is missing its issue-date keyword.",
                    path=message_path.relative_to(root).as_posix(),
                    recommendation="Add the FDA issue-date sender-defined keyword to each applicable promotional Material Context of Use.",
                    category="FDA eCTD v4.0 promotional-material validation",
                    source="FDA Specifications for eCTD v4.0 Validation Criteria v1.7, US-eCTD4-522.",
                    technical_detail=f"Context of Use ID: {context.context_of_use_id or 'unresolved'}",
                ))
        applicable_messages += 1

    if applicable_messages == 0 and not unevaluable:
        return RuleHandlerOutcome(
            "not_applicable",
            detail="No applicable FDA Promotional Labeling Advertising submission was found.",
        )
    if evaluated_materials == 0 and not findings:
        return RuleHandlerOutcome(
            "not_evaluable",
            detail="Promotional 2253 applicability was identified, but no active Material Contexts of Use could be evaluated. "
            + " ".join(unevaluable[:8]),
        )
    detail = (
        f"Evaluated {evaluated_materials} active Material Context(s) across "
        f"{applicable_messages} applicable promotional submission message(s), using FDA Regional CV v1.2."
    )
    if unevaluable:
        detail += " Some messages were not evaluable: " + " ".join(unevaluable[:8])
    return RuleHandlerOutcome("evaluated", findings=tuple(findings), detail=detail)


def validate_fda_v4_criterion_523(
    submission_root: str | Path,
    fda_cv_package_path: str | Path | None,
) -> RuleHandlerOutcome:
    """Check the display-name format of issue-date keywords in 2253 materials."""
    root = Path(submission_root).expanduser().resolve()
    if not fda_cv_package_path:
        return RuleHandlerOutcome(
            "not_evaluable",
            detail="US-eCTD4-523 requires the official FDA Regional CV package v1.2.",
        )
    try:
        cv = load_fda_cv_applicability(fda_cv_package_path)
        evidence = _resolve_cv_evidence(fda_cv_package_path)
    except (OSError, ValueError, zipfile.BadZipFile, etree.XMLSyntaxError) as exc:
        return RuleHandlerOutcome(
            "not_evaluable",
            detail=f"FDA promotional controlled-vocabulary evidence could not be resolved: {exc}",
        )

    messages = sorted(
        path for path in root.rglob("submissionunit.xml")
        if path.is_file() and not path.is_symlink()
    )
    if not messages:
        return RuleHandlerOutcome(
            "not_evaluable",
            detail="No submissionunit.xml files were found for US-eCTD4-523.",
        )

    findings: list[Finding] = []
    applicable_messages = 0
    evaluated_dates = 0
    unevaluable: list[str] = []

    for message_path in messages:
        try:
            message = parse_v4_message(message_path, implementation_guide_version="1.9")
        except (OSError, ValueError, etree.XMLSyntaxError) as exc:
            unevaluable.append(f"{message_path.name}: {exc}")
            continue

        submission_codes = [
            item.code for item in message.submission_unit.submissions
            if item.code_system == FDA_SUBMISSION_TYPE_OID and item.code
        ]
        if not submission_codes:
            continue
        if len(submission_codes) != 1:
            unevaluable.append(
                f"{message_path.name}: promotional applicability is ambiguous because "
                f"{len(submission_codes)} FDA Submission Type codes were found."
            )
            continue
        submission_label = cv.submission_type_labels.get(submission_codes[0])
        if submission_label is None:
            unevaluable.append(
                f"{message_path.name}: FDA Submission Type {submission_codes[0]!r} "
                "is not present in the supplied active CV v1.2 table."
            )
            continue
        if "promotional" not in submission_label.casefold():
            continue

        definitions: dict[tuple[str, str], list[tuple[str, str]]] = {}
        for definition in message.keyword_definitions:
            if definition.code_system != evidence["keyword_type_oid"]:
                continue
            for value in definition.values:
                if value.code and value.code_system:
                    definitions.setdefault((value.code, value.code_system), []).append(
                        (definition.code or "", value.display_name or "")
                    )

        promotional_2253_present = any(
            type_code == evidence["promotional_doc_type_type"]
            and pair[1] == evidence["promotional_doc_oid"]
            and pair[0] == evidence["promotional_2253_code"]
            for context in message.submission_unit.context_of_use
            if context.status_code == "active"
            for pair in context.keyword_pairs
            for type_code, _display in definitions.get(pair, [])
        )
        if not promotional_2253_present:
            unevaluable.append(
                f"{message_path.name}: promotional Submission Type was identified, but "
                "no active promotional-material-doc-type=promotional 2253 evidence was resolved."
            )
            continue

        applicable_messages += 1
        for context in message.submission_unit.context_of_use:
            if (
                context.status_code != "active"
                or context.code_system != evidence["context_oid"]
                or context.code != evidence["material_context_code"]
            ):
                continue
            issue_values = [
                display
                for pair in context.keyword_pairs
                for type_code, display in definitions.get(pair, [])
                if type_code == evidence["issue_date_type"]
            ]
            if not issue_values:
                # Missing values belong to US-eCTD4-522, not this format rule.
                continue
            if len(issue_values) != 1:
                unevaluable.append(
                    f"{message_path.name}: Material Context of Use "
                    f"{context.context_of_use_id!r} has {len(issue_values)} issue-date values."
                )
                continue
            display = issue_values[0]
            evaluated_dates += 1
            valid_format = bool(re.fullmatch(r"\d{8}", display))
            if valid_format:
                try:
                    datetime.strptime(display, "%Y%m%d")
                except ValueError:
                    valid_format = False
            if not valid_format:
                findings.append(Finding(
                    rule_id="US-eCTD4-523",
                    severity="WARNING",
                    message=(
                        "A promotional Material Context of Use has an issue-date "
                        "Keyword Definition display name that is not a valid YYYYMMDD date."
                    ),
                    path=message_path.relative_to(root).as_posix(),
                    recommendation="Set the issue-date Keyword Definition display name to a valid calendar date in YYYYMMDD format.",
                    category="FDA eCTD v4.0 promotional-material validation",
                    source="FDA Specifications for eCTD v4.0 Validation Criteria v1.7, US-eCTD4-523.",
                    technical_detail=(
                        f"Context of Use ID: {context.context_of_use_id or 'unresolved'}; "
                        f"display name: {display!r}"
                    ),
                ))

    if applicable_messages == 0 and not unevaluable:
        return RuleHandlerOutcome(
            "not_applicable",
            detail="No applicable FDA Promotional Labeling Advertising submission was found.",
        )
    if evaluated_dates == 0 and not findings:
        status = "not_evaluable" if unevaluable else "not_applicable"
        return RuleHandlerOutcome(
            status,
            detail=(
                "No issue-date value was available for format checking; missing issue-date "
                "keywords are handled separately by US-eCTD4-522. "
                + " ".join(unevaluable[:8])
            ),
        )
    detail = (
        f"Evaluated {evaluated_dates} issue-date display name(s) across "
        f"{applicable_messages} applicable promotional submission message(s), "
        "using FDA Regional CV v1.2."
    )
    if unevaluable:
        detail += " Some messages or values were not evaluable: " + " ".join(unevaluable[:8])
    return RuleHandlerOutcome("evaluated", findings=tuple(findings), detail=detail)


def validate_fda_v4_criterion_521(
    submission_root: str | Path,
    fda_cv_package_path: str | Path | None,
) -> RuleHandlerOutcome:
    """Check that promotional labeling submissions include no non-2253 FDA form."""
    root = Path(submission_root).expanduser().resolve()
    if not fda_cv_package_path:
        return RuleHandlerOutcome(
            "not_evaluable",
            detail="US-eCTD4-521 requires the official FDA Regional CV package v1.2.",
        )
    try:
        cv = load_fda_cv_applicability(fda_cv_package_path)
        issue_evidence = _resolve_cv_evidence(fda_cv_package_path)
        form_evidence = _resolve_form_evidence(fda_cv_package_path)
    except (OSError, ValueError, zipfile.BadZipFile, etree.XMLSyntaxError) as exc:
        return RuleHandlerOutcome(
            "not_evaluable",
            detail=f"FDA promotional controlled-vocabulary evidence could not be resolved: {exc}",
        )

    messages = sorted(
        path for path in root.rglob("submissionunit.xml")
        if path.is_file() and not path.is_symlink()
    )
    if not messages:
        return RuleHandlerOutcome(
            "not_evaluable",
            detail="No submissionunit.xml files were found for US-eCTD4-521.",
        )

    findings: list[Finding] = []
    applicable_messages = 0
    evaluated_forms = 0
    unevaluable: list[str] = []

    for message_path in messages:
        try:
            message = parse_v4_message(message_path, implementation_guide_version="1.9")
        except (OSError, ValueError, etree.XMLSyntaxError) as exc:
            unevaluable.append(f"{message_path.name}: {exc}")
            continue

        submission_codes = [
            item.code for item in message.submission_unit.submissions
            if item.code_system == FDA_SUBMISSION_TYPE_OID and item.code
        ]
        if not submission_codes:
            continue
        if len(submission_codes) != 1:
            unevaluable.append(
                f"{message_path.name}: promotional applicability is ambiguous because "
                f"{len(submission_codes)} FDA Submission Type codes were found."
            )
            continue
        submission_label = cv.submission_type_labels.get(submission_codes[0])
        if submission_label is None:
            unevaluable.append(
                f"{message_path.name}: FDA Submission Type {submission_codes[0]!r} "
                "is not present in the supplied active CV v1.2 table."
            )
            continue
        if "promotional" not in submission_label.casefold():
            continue

        definitions: dict[tuple[str, str], list[tuple[str, str]]] = {}
        for definition in message.keyword_definitions:
            if definition.code_system not in {
                issue_evidence["keyword_type_oid"],
                form_evidence["keyword_type_oid"],
            }:
                continue
            for value in definition.values:
                if value.code and value.code_system:
                    definitions.setdefault((value.code, value.code_system), []).append(
                        (definition.code or "", value.display_name or "")
                    )

        promotional_2253_present = any(
            type_code == issue_evidence["promotional_doc_type_type"]
            and pair[1] == issue_evidence["promotional_doc_oid"]
            and pair[0] == issue_evidence["promotional_2253_code"]
            for context in message.submission_unit.context_of_use
            if context.status_code == "active"
            for pair in context.keyword_pairs
            for type_code, _display in definitions.get(pair, [])
        )
        if not promotional_2253_present:
            unevaluable.append(
                f"{message_path.name}: promotional Submission Type was identified, but "
                "no active promotional-material-doc-type=promotional 2253 evidence was resolved."
            )
            continue

        applicable_messages += 1
        for context in message.submission_unit.context_of_use:
            if context.status_code != "active":
                continue
            for pair in context.keyword_pairs:
                matching_types = [
                    type_code for type_code, _display in definitions.get(pair, [])
                    if type_code == form_evidence["form_type_type"]
                ]
                if not matching_types:
                    continue
                evaluated_forms += 1
                if (
                    pair[1] != form_evidence["form_oid"]
                    or pair[0] != form_evidence["form_2253_code"]
                ):
                    findings.append(Finding(
                        rule_id="US-eCTD4-521",
                        severity="ERROR",
                        message="A promotional labeling submission contains an FDA Form Type other than Form FDA 2253.",
                        path=message_path.relative_to(root).as_posix(),
                        recommendation="Remove the non-2253 FDA Form Type and include only Form FDA 2253 in the Promotional Labeling submission.",
                        category="FDA eCTD v4.0 promotional-material validation",
                        source="FDA Specifications for eCTD v4.0 Validation Criteria v1.7, US-eCTD4-521.",
                        technical_detail=(
                            f"Context of Use ID: {context.context_of_use_id or 'unresolved'}; "
                            f"Form Type code: {pair[0]!r}; code system: {pair[1]!r}"
                        ),
                    ))

    if applicable_messages == 0 and not unevaluable:
        return RuleHandlerOutcome(
            "not_applicable",
            detail="No applicable FDA Promotional Labeling Advertising submission was found.",
        )
    if evaluated_forms == 0 and not findings:
        status = "not_evaluable" if unevaluable else "not_applicable"
        return RuleHandlerOutcome(
            status,
            detail=(
                "No active FDA Form Type keyword was found to evaluate. "
                "Missing required forms are handled by the separate FDA fillable-form criterion. "
                + " ".join(unevaluable[:8])
            ),
        )
    detail = (
        f"Evaluated {evaluated_forms} active FDA Form Type keyword(s) across "
        f"{applicable_messages} applicable promotional submission message(s), "
        "using FDA Regional CV v1.2."
    )
    if unevaluable:
        detail += " Some messages or values were not evaluable: " + " ".join(unevaluable[:8])
    return RuleHandlerOutcome("evaluated", findings=tuple(findings), detail=detail)
