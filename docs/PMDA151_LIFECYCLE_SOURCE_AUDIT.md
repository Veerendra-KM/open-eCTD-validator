# PMDA 151 and ICH Context of Use lifecycle source audit

**Review date:** 2026-12-23  
**Scope:** Evidence needed before implementing lifecycle-aware PMDA JP-eCTD4-151 evaluation and multi-document CSR grouping.

## 1. Sources inspected

| Source | Version/status | Relevant evidence | Limitation |
|---|---|---|---|
| ICH eCTD v4.0 Support Documentation | v1.6.0, official ICH PDF | CoU status, suspension, replacement, context groups and multiple files for one clinical study | Supplemental explanatory material, not a substitute for the current v1.7 Implementation Guide |
| ICH eCTD v4.0 Implementation Guide | v1.7, current ICH-endorsed guide as listed by ICH | Governing harmonized message specification | The current package ZIP was not directly inspectable through this review channel; exact v1.7 section-level confirmation remains open |
| PMDA domestic implementation package | v1.6.0.5, published 2026-12-18 | Current Japanese package and 2026-12 CV/Genericode/OID inventory | The domestic package update does not by itself establish the missing ICH-wide lifecycle mapping |
| PMDA JP eCTD v4.0 Check Item List | v1.6.0.0 | Criterion 151 coded comparison requirements | Does not by itself resolve every multi-file CSR grouping interpretation |

## 2. Confirmed lifecycle semantics from ICH support documentation v1.6.0

The official ICH support presentation states:

- A Context of Use is active when relevant and suspended when removed.
- A replaced Context of Use becomes obsolete in the receiving system; obsolete is not a status sent in the XML message.
- A suspended CoU is represented by a later message using the same CoU identifier and `statusCode="suspended"`. The suspension message may omit document reference and keyword content.
- A replacement is represented by a new CoU that carries `relatedContextOfUse` references to the CoU(s) being replaced.
- Replacement may be one-to-one, one-to-many, many-to-one or many-to-many.
- Documents have no independent lifecycle status; a document is relevant to review when referenced by an active CoU.
- Context groups use the combination of CoU code and keyword code(s). One stated use is organizing multiple files related to one clinical study in Modules 4 and 5.

Official source: [ICH eCTD v4.0 Support Documentation v1.6.0](https://admin.ich.org/sites/default/files/inline-files/eCTDv4_0_SupportDocumentation_v1_6_0.pdf), pages 29-33, especially sections 9.2.6, 9.2.7, 9.2.11.3.3 and 9.2.11.3.4.

## 3. Implications for the current parser/model

The repository model already has:

- `V4ContextOfUse.status_code`
- `V4ContextOfUse.related_context_of_use_ids`
- `V4ContextOfUse.document_reference_id`
- `V4ContextOfUse.keyword_pairs` preserving repeated pairs and source order
- `V4Message.submission_unit.sequence_number`

The parser extracts statusCode and relatedContextOfUse identifiers. This is useful groundwork, but the PMDA 151 evaluator currently consumes the supplied Context of Use records without a dedicated application-wide lifecycle projection.

A safe lifecycle projection needs to:
1. Keep the original message/CoU evidence intact.
2. Resolve each relatedContextOfUse reference to exactly one prior CoU in the same application history.
3. Mark the referenced CoU as replaced in the effective view, even though the replacement message does not send an XML status of obsolete.
4. Exclude explicitly suspended CoUs from the effective current view.
5. Treat missing, duplicate, unresolved or contradictory identifiers/statuses as not_evaluable where they affect the criterion.
6. Preserve one-to-many and many-to-many replacement edges; do not flatten them into a one-to-one replacement assumption.
7. Keep document identity separate from CoU lifecycle state.

The implementation must not simply select the highest sequence number for each document, because documents can be reused and CoUs can be split, merged or replaced independently of document identity.

## 4. Multi-file CSR grouping hypothesis and guardrail

ICH support documentation v1.6.0 confirms that Context of Use code plus keyword code(s) define context groups and that context groups can organize multiple files related to one clinical study. This is relevant to the multi-file CSR problem, but it is not sufficient evidence to classify every grouped document as an E3-reference CSR.

Therefore:
- A future grouping implementation may use the exact coded context-group identity only after confirming the applicable v1.7 semantics and PMDA criterion mapping.
- It must separately identify which document types are part of the CSR representation using loaded authoritative vocabulary values and source-defined relationships.
- It must not infer that a group is a CSR solely because it contains multiple files, shares a study ID, or resides in a clinical-study-report folder.
- The PMDA criterion's required coded comparisons must be applied to the appropriate CoU(s) in the group, retaining per-CoU evidence and multiplicity.

## 5. Current code-review findings

- The parser already preserves Context of Use status and related-context identifiers.
- The PMDA 151 evaluator does not yet use these fields to build an effective application-wide current CoU view.
- The current single-file matching tests use synthetic ICH vocabulary fixtures. They do not verify all document-type mappings against the current official ICH package.
- The current single-file pass is therefore a bounded implementation result, not complete PMDA criterion 151 coverage.
- No lifecycle filtering or multi-file grouping should be added until the ICH v1.7 guide and PMDA criterion mapping have been checked against source package artifacts and source-derived fixtures.

## 6. Current official package-page reconciliation (2026-12-23)\n\nThe official ICH implementation page now explicitly identifies IG v1.7 and CV package v1.0.3 as endorsed in June 2026. The direct archive endpoint is recorded in [ICH v1.7 Source Audit](ICH_V4_IG_V17_SOURCE_AUDIT.md), but the ZIP could not be retrieved through the review channel, so section-level v1.7 verification remains open. The official PMDA page independently confirms domestic package v1.6.0.5, updated 2026-12-18, with JP CV 2026-12 and OID workbook dated 2026-12-18. The repository's previously inspected archive and fingerprints remain the evidence source for its 14 Genericode sets and 13 OID-bearing vocabularies. PMDA's official CV index lists six code sets revised in the December 2026 release: Category Event, Initial Submission Type, Context of Use, Substance Name Type, Application and Analysis Type. The package inventory records the corresponding versions and hashes.\n\n## 7. Next source-gated implementation tasks

1. Obtain and inspect the official ICH v1.7 Implementation Guide package and its schema files. Compare the relevant CoU status, replacement and context-group sections with v1.6 support documentation.
2. Extract the actual ICH `ich-context-of-use-status` and `ich-document` vocabulary codes/statuses from the official CV v1.0.3 package and record package fingerprints.
3. Obtain source-derived PMDA examples or authoritative implementation instructions that distinguish single-file and multi-file CSR representations and define the relevant E3-reference document types.
4. Build a lifecycle graph from application history with explicit unresolved-reference, duplicate-ID, cycle and conflicting-state handling.
5. Build multi-file CSR groups from verified semantics, then implement criterion 151 comparisons with source-derived positive, negative and boundary fixtures.
6. Verify the rule through the application pipeline and official-package integration tests before promoting its profile status.

## 7. Decision

**Lifecycle-aware PMDA 151 implementation is source-gated, not ready for an unqualified code change.** The current official ICH support documentation gives clear lifecycle concepts, but the exact current v1.7 and PMDA multi-file CSR mapping must be verified before the evaluator changes its population semantics. Preserve fail-closed behavior until that evidence is obtained.


## 8. PMDA JP-eCTD4-151 multi-file CSR mapping (verified 2026-12-29)

The current PMDA JP Check Items List v1.6.0.0 defines JP-eCTD4-151 on page 33. It requires the study ID/title keyword code and codeSystem to match, and requires the listed Context of Use / ICH Study Group Order / indication information, including presence or absence, to match against at least one corresponding CSR Context of Use. The note says a type-b initial submission does not contain the corresponding CSR CoU; the comparison is therefore due at the later type-c submission.

The PMDA JP Implementation Guide v1.6.0, section 12.1 (page 78), explicitly distinguishes:
- A one-file CSR: assign `ich_document_type_2`.
- A multi-file CSR: assign each file an ICH Document Type whose E3-Reference column identifies the relevant CSR section.

The same guide, section 11 (page 76), clarifies that where multiple reports correspond to electronic study data, only one of the CoUs referencing those reports needs to match the specified criteria. Section 12.2 describes Context Groups as one or more CoUs and their referenced Documents.

The evaluator now recognizes the PMDA-published E3-Reference document-type codes `ich_document_type_3` through `ich_document_type_24`, plus `ich_document_type_44`, alongside the one-file code `ich_document_type_2`. This list is explicit rather than a broad prefix match, so unrelated or unknown document types are not silently treated as CSR evidence. Every code is still required to exist and be active in the loaded ICH document vocabulary.

Sources:
- PMDA JP Check Items List v1.6.0.0, JP-eCTD4-151, page 33: https://www.pmda.go.jp/files/000275744.pdf
- PMDA JP Implementation Guide v1.6.0, sections 11 and 12.1-12.2, pages 76-78: https://www.pmda.go.jp/files/000274433.pdf
- PMDA eCTD v4.0 vendor Q&A, Q4-2 and ICH Document Type/E3-Reference table: https://www.pmda.go.jp/files/000237177.pdf
- PMDA M5 CSR document-type presentation, including document-type codes 18-24 and 44: https://www.pmda.go.jp/files/000267858.pdf

**Boundary:** This implements CSR CoU classification for the criterion. It does not claim complete multi-sequence lifecycle selection, full E3-reference metadata ingestion from the ICH workbook, or PMDA acceptance equivalence. The evaluator still requires the caller to establish complete application history.


## 9. PMDA 151 lifecycle projection integration (2026-12-29)

The PMDA 151 evaluator now consumes the existing evidence-preserving
`project_current_contexts` projection before classifying electronic study-data
and CSR Contexts of Use. Only active, unreplaced CoU events are considered.
Unresolved history graphs return `not_evaluable`; the evaluator does not
silently fall back to raw message records.

Regression coverage includes a replaced CSR whose successor has mismatching
coded evidence, and a suspended CSR. These cases ensure obsolete/suspended
CSR evidence cannot satisfy the current comparison.

**Boundary:** the caller must still establish that the supplied history is
complete and correctly scoped. The lifecycle projection validates the supplied
history graph; it cannot discover omitted submissions or independently prove
that the operator supplied every historical message. Source-derived official
ICH v1.7 lifecycle fixtures and PMDA-authoritative end-to-end history examples
remain required before claiming complete criterion coverage.
