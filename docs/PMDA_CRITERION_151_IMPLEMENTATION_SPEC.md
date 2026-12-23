# PMDA JP-eCTD4-151: application-scope implementation specification

## Status

**Specification and acceptance criteria only.** Criterion 151 is not implemented by this document and must not be reported as implemented or passed until the application-history evaluator is integrated and tested.

## Authoritative requirement

Source: PMDA, *eCTD v4.0 JP Check Item List*, version 1.6.0.0, criterion 151 (English PDF, page 33):
https://www.pmda.go.jp/files/000275744.pdf#page=33

Criterion 151 relates electronic study-data Contexts of Use (CoUs) to corresponding clinical study report (CSR) CoUs. The checklist requires:

1. The `study_id_study_title` Keyword `code@code` and `code@codeSystem` values to match.
2. At least one corresponding CSR CoU to match the electronic-data CoU for each of:
   - Context of Use `code@code` and `code@codeSystem`;
   - ICH Study Group Order Keyword `code@code` and `code@codeSystem`;
   - indication Keyword `code@code` and `code@codeSystem`.
3. Presence/absence is part of the comparison. A value present on only one side is a mismatch.
4. OID version suffixes for the Context of Use and ICH Study Group Order code systems are explicitly allowed to differ.
5. Type b does not submit CSR CoUs. The comparison is expected to be satisfied at type c. The checklist applicability is types a, b and c.

Supporting PMDA IG context: for a CSR in Module 5, use ICH Document Type `ich_document_type_2` when the CSR is one file; for multiple files, use the appropriate E3-reference document-type codes. Do not classify CSR documents by folder name alone.

## Existing implementation boundary

The current PMDA matrix validator is called separately for each `submissionunit.xml` in `validator.py`. Its inputs are a single XML root, the PMDA CV package, the ICH CV package and the declared eCTD type. That scope cannot reliably establish cross-submission-unit application history or determine whether all relevant prior messages are available.

The v4 model/parser and application-history modules provide reusable foundations, but criterion 151 needs an explicit application-level input assembled from the complete, admitted message history.

## Proposed evaluation model

Build an application-level evaluator that receives:
- the application identifier;
- all admitted and parsed v4 messages in chronological submission order;
- each message's submission-unit type;
- the ICH CV package and the application-scoped Keyword Definition history;
- an explicit history-completeness signal.

For each electronic study-data CoU:
1. Identify the study ID and study title keyword by its authoritative keyword type mapping.
2. Identify corresponding CSR CoUs by resolving the document-type keyword through the ICH CV package and document-reference relationship. For a single-file CSR, recognize `ich_document_type_2`. For multi-file CSR packages, resolve the supported E3-reference codes from the loaded ICH CV package. Never infer CSR status from a directory name.
3. Resolve the ICH Study Group Order and indication keyword types. Indication is sender-defined and must be resolved from application Keyword Definitions and their history.
4. Compare study identifier, Context of Use pair, study-group-order pair and indication pair. Compare presence/absence as a value. Normalize only the explicitly permitted OID version suffixes for the Context of Use and Study Group Order code systems.
5. Require at least one corresponding CSR CoU to match all required dimensions. Multiple CSR CoUs are allowed; one complete match is sufficient.
6. Emit a criterion 151 finding only when the evidence is sufficient to decide. Missing or conflicting mappings, ambiguous CSR classification, missing required history, or absent required counterpart must produce an explicit not-evaluable result rather than a false pass.

## Submission-type handling

- **Type a:** evaluate the relationship only when the corresponding CSR evidence is available in the application history; if it is not available, report not evaluable rather than inventing a match.
- **Type b:** do not fail solely because a CSR CoU is absent at this stage. Defer the cross-document comparison.
- **Type c:** evaluate against the complete admitted application history, including earlier electronic-data CoUs and CSR CoUs. If the history is incomplete, do not report pass.

The exact lifecycle interpretation for type a should be confirmed against the PMDA checklist and applicable IG before enabling a pass/fail result.

## Acceptance test matrix

| Scenario | Expected result |
|---|---|
| Type b, no CSR CoU yet | No criterion 151 failure solely for missing CSR |
| Type c, matching study ID and all three comparison dimensions | Pass |
| Study ID keyword code differs | Finding |
| Context of Use code differs | Finding |
| Study Group Order code differs | Finding |
| Indication code differs | Finding |
| Any compared keyword present on one side only | Finding |
| Permitted OID version suffix differs for Context of Use | Treated as equivalent |
| Permitted OID version suffix differs for Study Group Order | Treated as equivalent |
| Indication keyword definition missing or conflicting | Not evaluable |
| CSR document type cannot be resolved from authoritative mappings | Not evaluable |
| No corresponding CSR CoU at type c | Finding or not evaluable, depending on confirmed checklist semantics; never pass |
| Multiple CSR CoUs, at least one fully matches | Pass |
| Multiple CSR CoUs, none fully matches | Finding |
| Application history incomplete | Not evaluable |
| CSR CoU classified only by path/folder name | Must not be accepted as evidence |

## Integration and release gates

- Add the evaluator as an application-scope function in the v4 PMDA module.
- Keep the existing per-message checks intact.
- Assemble history only from messages belonging to the same application and reject mixed-application input.
- Preserve deterministic ordering and report which source messages/CoUs support each result.
- Add unit tests for all acceptance cases above and integration tests through `validate_submission`.
- Run targeted PMDA tests, the full test suite, static checks and CI on the PR branch.
- Only after successful CI and merge may the capability register be updated. A specification or test fixture alone does not increase the implemented capability count.
