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


def evaluate_pmda_criterion_151(
    messages: Iterable[V4Message],
    ich_package: ICHCVPackage,
    *,
    ectd_type: str,
    history_complete: bool,
) -> PMDA151Evaluation:
    """Evaluate only evidence that can be established from supplied v4 messages.

    This first-stage evaluator intentionally does not infer CSR classification
    from filenames or folders. Until the ICH document-type mapping and full
    application history are unambiguous, the result is not-evaluable.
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
    for message in supplied:
        for context in message.submission_unit.context_of_use:
            if _is_electronic_study_data(message, context):
                typed = _context_keywords_by_type(context, ich_package, sender_types)
                electronic.append((message, context, typed))
    if not electronic:
        return PMDA151Evaluation(
            "not_evaluable", "No electronic study-data Context of Use could be identified from document references.",
            application_id,
        )

    # CSR classification is deliberately gated: a document-type keyword must
    # be resolved on the CoU, and the current normalized model does not retain
    # a reliable semantic link from every document fragment to a parent CSR.
    # Do not substitute path-name heuristics for this missing evidence.
    return PMDA151Evaluation(
        "not_evaluable",
        "Electronic study-data CoUs were identified, but CSR CoU classification and complete four-dimension matching require an authoritative document-fragment relationship not yet represented by the normalized model.",
        application_id,
        evaluated_data_contexts=len(electronic),
        evidence=tuple(
            f"sequence={message.submission_unit.sequence_number};context={context.context_of_use_id}"
            for message, context, _ in electronic
        ),
    )
