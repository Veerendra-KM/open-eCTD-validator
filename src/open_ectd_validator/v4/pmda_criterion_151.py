"""Conservative application-scope foundation for PMDA JP-eCTD4-151.

This module deliberately returns not-evaluable when document classification,
sender-defined keyword mapping, or history completeness is uncertain. It does
not replace the existing per-message PMDA CV/matrix validator.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Iterable

from .ich_cv_package import ICHCVPackage
from .models import V4ContextOfUse, V4Message


# PMDA JP IG v1.6.0, section 12.1: codes whose ICH Document Type
# E3-Reference identifies a CSR section. Code 2 is the one-file legacy CSR.
# The multi-file section codes are explicitly enumerated in PMDA's published
# ICH Document Type/E3-Reference examples; do not infer CSR status from any
# arbitrary document-type code.
CSR_E3_REFERENCE_DOCUMENT_TYPE_CODES = frozenset(
    {f"ich_document_type_{number}" for number in range(3, 25)}
    | {"ich_document_type_44"}
)


@dataclass(frozen=True, slots=True)
class PMDA151Evaluation:
    status: str
    message: str
    application_id: str
    evaluated_data_contexts: int = 0
    matching_csr_contexts: int = 0
    evidence: tuple[str, ...] = ()


def _pairs(context: V4ContextOfUse) -> tuple[tuple[str, str], ...]:
    if context.keyword_pairs:
        return context.keyword_pairs
    result = []
    for key in context.keywords:
        if "|" not in key:
            continue
        oid, code = key.split("|", 1)
        if oid and code:
            result.append((code, oid))
    return tuple(result)


def _sender_keyword_types(
    messages: tuple[V4Message, ...],
    ich_package: ICHCVPackage,
) -> tuple[dict[tuple[str, str], str], bool, bool]:
    """Resolve sender-defined values using the loaded ICH type vocabulary.

    A matching code string alone is insufficient: the Keyword Definition's
    codeSystem must be the OID of the loaded ICH Keyword Definition Type list.
    Unknown or mismatched type systems remain unresolved, never guessed.
    """
    vocabularies = getattr(ich_package, "vocabularies", ())
    type_vocabulary = next(
        (
            item for item in vocabularies
            if item.vocabulary_id == "ich-keyword-definition-type"
        ),
        None,
    )
    type_oid = type_vocabulary.code_system_oid if type_vocabulary else None
    candidates: dict[tuple[str, str], set[str]] = {}
    unresolved = False
    for message in messages:
        for definition in message.keyword_definitions:
            if not definition.code or not definition.code_system:
                continue
            keyword_type = getattr(ich_package, "keyword_type_by_code", {}).get(definition.code)
            if keyword_type not in {"ich_keyword_type_1", "ich_keyword_type_8"}:
                continue
            if not type_oid or definition.code_system != type_oid:
                unresolved = True
                continue
            for value in definition.values:
                if value.code and value.code_system:
                    candidates.setdefault(
                        (value.code, value.code_system), set()
                    ).add(keyword_type)
    ambiguous = any(len(types) > 1 for types in candidates.values())
    return {
        pair: next(iter(types))
        for pair, types in candidates.items()
        if len(types) == 1
    }, ambiguous, unresolved


def _keyword_type(
    pair: tuple[str, str],
    ich_package: ICHCVPackage,
    sender_types: dict[tuple[str, str], str],
) -> str | None:
    code, oid = pair
    if oid in ich_package.keyword_type_by_oid:
        return ich_package.keyword_type_by_oid[oid]
    for known_oid, keyword_type in ich_package.keyword_type_by_oid.items():
        if _same_oid_family(oid, known_oid, known_oid):
            return keyword_type
    return sender_types.get((code, oid))


def _context_keywords_by_type(
    context: V4ContextOfUse,
    ich_package: ICHCVPackage,
    sender_types: dict[tuple[str, str], str],
) -> dict[str, tuple[tuple[str, str], ...]]:
    result: dict[str, list[tuple[str, str]]] = {}
    for pair in _pairs(context):
        kind = _keyword_type(pair, ich_package, sender_types)
        if kind:
            result.setdefault(kind, []).append(pair)
    return {kind: tuple(values) for kind, values in result.items()}


def _is_electronic_study_data(message: V4Message, context: V4ContextOfUse) -> bool:
    documents = {
        item.document_id: item
        for item in message.submission_unit.document_references
    }
    document = documents.get(context.document_reference_id or "")
    if document is None or document.file_path is None:
        return False
    parts = tuple(part.casefold() for part in document.file_path.parts)
    return any(
        parts[index:index + 2] == ("m5", "datasets")
        for index in range(max(0, len(parts) - 1))
    )


def _single_keyword_pair(
    typed: dict[str, tuple[tuple[str, str], ...]],
    keyword_type: str,
) -> tuple[tuple[str, str] | None, bool]:
    values = typed.get(keyword_type, ())
    if len(values) > 1:
        return None, True
    return (values[0] if values else None), False


def _same_oid_family(left: str, right: str, authoritative_oid: str | None) -> bool:
    """Allow only a terminal numeric version difference anchored to the loaded CV OID."""
    if not authoritative_oid:
        return False
    parts = authoritative_oid.rsplit(".", 1)
    if len(parts) != 2 or not parts[1].isdigit():
        return False
    family = parts[0]
    for candidate in (left, right):
        candidate_parts = candidate.rsplit(".", 1)
        if (
            len(candidate_parts) != 2
            or candidate_parts[0] != family
            or not candidate_parts[1].isdigit()
        ):
            return False
    return True


def _same_coded_value(
    left: tuple[str, str] | None,
    right: tuple[str, str] | None,
    *,
    allow_oid_version: bool = False,
    authoritative_oid: str | None = None,
) -> bool:
    if left is None or right is None:
        return left is None and right is None
    if left[0] != right[0]:
        return False
    return left[1] == right[1] or (
        allow_oid_version and _same_oid_family(left[1], right[1], authoritative_oid)
    )


def _vocabulary_oid(ich_package: ICHCVPackage, vocabulary_id: str) -> str | None:
    for vocabulary in getattr(ich_package, "vocabularies", ()):
        if vocabulary.vocabulary_id == vocabulary_id:
            return vocabulary.code_system_oid
    return None


def evaluate_pmda_criterion_151(
    messages: Iterable[V4Message],
    ich_package: ICHCVPackage,
    *,
    ectd_type: str,
    history_complete: bool,
) -> PMDA151Evaluation:
    """Evaluate only evidence that can be established from supplied v4 messages.

    This evaluator requires complete application history and a resolved
    Context of Use lifecycle projection before comparing current evidence.
    It does not infer CSR classification from filenames or folders.
    """
    supplied = tuple(messages)
    app_ids = {item.application_id for item in supplied}
    application_id = next(iter(app_ids)) if len(app_ids) == 1 else ""
    if ectd_type not in {"a", "b", "c"}:
        raise ValueError("ectd_type must be 'a', 'b', or 'c'.")
    if not supplied or len(app_ids) != 1 or not application_id:
        return PMDA151Evaluation(
            "not_evaluable", "Messages are empty or do not belong to one identified application.",
            application_id,
        )
    if ectd_type == "b":
        return PMDA151Evaluation(
            "deferred", "Type b does not submit CSR CoUs; criterion 151 cross-document comparison is deferred.",
            application_id,
        )
    if not history_complete:
        return PMDA151Evaluation(
            "not_evaluable", "Application history is not established as complete; no criterion 151 pass can be issued.",
            application_id,
        )

    from .context_lifecycle import project_current_contexts

    lifecycle = project_current_contexts(supplied, history_complete=history_complete)
    if lifecycle.status != "resolved":
        return PMDA151Evaluation(
            "not_evaluable",
            "Application-wide Context of Use lifecycle could not be resolved: "
            + "; ".join(lifecycle.errors),
            application_id,
        )
    current_events = lifecycle.current_contexts
    if not current_events:
        return PMDA151Evaluation(
            "not_evaluable",
            "No active, unreplaced Contexts of Use remain in the supplied application history.",
            application_id,
        )

    sender_types, ambiguous, unresolved = _sender_keyword_types(supplied, ich_package)
    if unresolved:
        return PMDA151Evaluation(
            "not_evaluable",
            "A relevant Keyword Definition could not be verified against the loaded ICH Keyword Definition Type vocabulary.",
            application_id,
        )
    if ambiguous:
        return PMDA151Evaluation(
            "not_evaluable", "Conflicting sender-defined study/indication keyword mappings were found.",
            application_id,
        )

    electronic: list[tuple[V4Message, V4ContextOfUse, dict[str, tuple[tuple[str, str], ...]]]] = []
    for event in current_events:
        message, context = event.message, event.context
        if _is_electronic_study_data(message, context):
            typed = _context_keywords_by_type(context, ich_package, sender_types)
            electronic.append((message, context, typed))
    if not electronic:
        return PMDA151Evaluation(
            "not_evaluable", "No electronic study-data Context of Use could be identified from document references.",
            application_id,
        )

    evidence = tuple(
        f"sequence={message.submission_unit.sequence_number};context={context.context_of_use_id}"
        for message, context, _ in electronic
    )

    # Resolve document-type values against the loaded ICH CV, not just the
    # keyword's code-system OID. Unknown or inactive values cannot be classified.
    document_vocabulary = next(
        (
            item for item in getattr(ich_package, "vocabularies", ())
            if item.vocabulary_id == "ich-document"
        ),
        None,
    )
    if document_vocabulary is None:
        return PMDA151Evaluation(
            "not_evaluable",
            "CSR CoU classification is not established because the loaded ICH package does not expose the ich-document vocabulary.",
            application_id,
            evaluated_data_contexts=len(electronic),
            evidence=evidence,
        )

    csr_contexts: list[tuple[V4Message, V4ContextOfUse, dict[str, tuple[tuple[str, str], ...]]]] = []
    for event in current_events:
        message, context = event.message, event.context
        typed = _context_keywords_by_type(context, ich_package, sender_types)
        document_types = typed.get("ich-document", ())
        if not document_types:
            continue
        if len(document_types) > 1:
            return PMDA151Evaluation(
                "not_evaluable",
                "A Context of Use contains multiple document-type keywords; CSR classification is ambiguous.",
                application_id,
                evaluated_data_contexts=len(electronic),
                evidence=evidence,
            )
        document_code = document_types[0][0]
        if document_code not in document_vocabulary.codes:
            return PMDA151Evaluation(
                "not_evaluable",
                f"Document-type code {document_code!r} is not present in the loaded ICH document vocabulary.",
                application_id,
                evaluated_data_contexts=len(electronic),
                evidence=evidence,
            )
        document_status = document_vocabulary.statuses.get(document_code, "").strip().lower()
        if document_status and document_status != "active":
            return PMDA151Evaluation(
                "not_evaluable",
                f"Document-type code {document_code!r} is not active in the loaded ICH document vocabulary.",
                application_id,
                evaluated_data_contexts=len(electronic),
                evidence=evidence,
            )
        if document_code == "ich_document_type_2" or document_code in CSR_E3_REFERENCE_DOCUMENT_TYPE_CODES:
            csr_contexts.append((message, context, typed))

    if not csr_contexts:
        return PMDA151Evaluation(
            "not_evaluable",
            "CSR CoU classification is not established using the loaded ICH document-type vocabulary.",
            application_id,
            evaluated_data_contexts=len(electronic),
            evidence=evidence,
        )

    cou_oid = _vocabulary_oid(ich_package, "ich-context-of-use")
    study_order_oid = _vocabulary_oid(ich_package, "ich-study-group-order")
    matches = 0
    unmatched: list[str] = []
    for _data_message, data_context, data_typed in electronic:
        data_study_id, data_study_ambiguous = _single_keyword_pair(data_typed, "ich_keyword_type_8")
        data_indication, data_indication_ambiguous = _single_keyword_pair(data_typed, "ich_keyword_type_1")
        data_study_order, data_order_ambiguous = _single_keyword_pair(data_typed, "ich-study-group-order")
        data_cou = (
            (data_context.code, data_context.code_system)
            if data_context.code and data_context.code_system else None
        )
        if (
            data_study_ambiguous or data_indication_ambiguous or data_order_ambiguous
            or data_study_id is None or data_cou is None
        ):
            return PMDA151Evaluation(
                "not_evaluable",
                "An electronic study-data CoU has missing or duplicate study ID/title or Context of Use evidence.",
                application_id,
                evaluated_data_contexts=len(electronic),
                matching_csr_contexts=matches,
                evidence=evidence,
            )

        matched = False
        for _csr_message, csr_context, csr_typed in csr_contexts:
            csr_study_id, csr_study_ambiguous = _single_keyword_pair(csr_typed, "ich_keyword_type_8")
            csr_indication, csr_indication_ambiguous = _single_keyword_pair(csr_typed, "ich_keyword_type_1")
            csr_study_order, csr_order_ambiguous = _single_keyword_pair(csr_typed, "ich-study-group-order")
            csr_cou = (
                (csr_context.code, csr_context.code_system)
                if csr_context.code and csr_context.code_system else None
            )
            if csr_study_ambiguous or csr_indication_ambiguous or csr_order_ambiguous:
                return PMDA151Evaluation(
                    "not_evaluable",
                    "A CSR CoU contains duplicate study ID/title, indication, or study-group-order keywords.",
                    application_id,
                    evaluated_data_contexts=len(electronic),
                    matching_csr_contexts=matches,
                    evidence=evidence,
                )
            if not _same_coded_value(data_study_id, csr_study_id):
                continue
            if not _same_coded_value(
                data_cou, csr_cou, allow_oid_version=True, authoritative_oid=cou_oid
            ):
                continue
            if not _same_coded_value(
                data_study_order, csr_study_order,
                allow_oid_version=True, authoritative_oid=study_order_oid,
            ):
                continue
            if not _same_coded_value(data_indication, csr_indication):
                continue
            matched = True
            break

        if matched:
            matches += 1
        else:
            unmatched.append(data_context.context_of_use_id)

    if unmatched:
        return PMDA151Evaluation(
            "fail",
            "No corresponding single-file or E3-Reference multi-file CSR CoU matched the required study ID/title, Context of Use, study-group-order, and indication evidence for every electronic study-data CoU.",
            application_id,
            evaluated_data_contexts=len(electronic),
            matching_csr_contexts=matches,
            evidence=evidence + tuple(f"unmatched={item}" for item in unmatched),
        )
    return PMDA151Evaluation(
        "pass",
        "Every identified electronic study-data CoU has at least one corresponding single-file or E3-Reference multi-file CSR CoU matching the required PMDA 151 coded evidence.",
        application_id,
        evaluated_data_contexts=len(electronic),
        matching_csr_contexts=matches,
        evidence=evidence,
    )


def evaluate_pmda_criterion_151_from_admitted_history(
    history,
    messages: Iterable[V4Message],
    ich_package: ICHCVPackage,
    *,
    ectd_type: str,
) -> PMDA151Evaluation:
    """Evaluate PMDA 151 only after exact source-verified history admission.

    The supplied parsed messages must be the exact snapshot inventory assembled
    by the source-verification and reviewer-admission workflow. This function
    does not elevate local inventory completeness to authority-wide proof.
    """
    from .context_lifecycle import project_admitted_application_history

    supplied = tuple(messages)
    projection = project_admitted_application_history(history, supplied)
    application_id = history.application_id
    if projection.status != "resolved":
        return PMDA151Evaluation(
            "not_evaluable",
            "Source-verified admitted history could not be projected: "
            + "; ".join(projection.errors),
            application_id,
        )
    return evaluate_pmda_criterion_151(
        supplied, ich_package, ectd_type=ectd_type, history_complete=True
    )
