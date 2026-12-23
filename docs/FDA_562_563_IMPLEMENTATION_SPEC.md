# FDA US-eCTD4-562 / 563: source-derived implementation specification

**Review date:** 2026-12-23  
**Validation Criteria:** FDA eCTD v4.0 Validation Criteria v1.7 (October 2026)  
**Regional implementation source:** FDA eCTD v4.0 Module 1 Implementation Guide v1.9  
**Supporting guidance:** FDA eCTD v4.0 Technical Conformance Guide v1.5 (June 2026)  
**Effective date:** 2027-01-16 for both criteria

## 1. Authoritative requirement

### US-eCTD4-562

High Error: the Submission identifier that starts a new regulatory activity must be unique in the application. The criterion's problem statement is a previously submitted identifier being used where the Submission Unit Type indicates the start of a new regulatory activity.

### US-eCTD4-563

High Error: all sequences within a regulatory activity must reference the same unique Submission identifier. For a regulatory activity initiated under eCTD v3.2.2 and continued under v4.0, the legacy v3.2.2 sequence number is supplied only in the first v4.0 Submission Unit for that open activity.

Official sources:
- FDA Validation Criteria v1.7: https://www.fda.gov/media/194434/download?attachment=
- FDA Regional Module 1 IG v1.9: https://www.fda.gov/media/194432/download?attachment=
- FDA Technical Conformance Guide v1.5: https://www.fda.gov/media/179700/download?attachment=

## 2. Identifier semantics that the implementation must preserve

The FDA Regional IG defines Submission identity through `submission/id/item`:
- A new v4.0 regulatory activity carries one UUID item.
- The first v4.0 message continuing an open v3.2.2 activity carries two items: a new UUID and a legacy FDA Center OID plus the original v3.2.2 activity's first sequence number in the legacy item's extension.
- Subsequent v4.0 messages for that activity reference the established UUID only.
- Multiple Submission elements in one Submission Unit are permitted for grouped submissions.

The parser/projection must therefore retain every item, its source order, root and extension, plus the boundary of each individual Submission declaration. It must not flatten all IDs into a single string or infer activity identity from filenames, directory names, sequence numbers, or Submission Type labels.

## 3. Required evaluation model

The implementation should operate on admitted, application-scoped history and evaluate each individual Submission declaration before producing activity-level findings.

### 3.1 Canonical activity identity

- A valid UUID is the canonical v4 activity key.
- A legacy OID/sequence pair is a cross-version alias supplied only with the first v4 message for an open v3.2.2 activity.
- When both are present in one declaration, bind the legacy alias to that UUID.
- A later UUID-only declaration resolves to the same activity.
- Missing, malformed, conflicting, or multiply assigned identifiers must result in `not_evaluable`, not inferred grouping.

### 3.2 Criterion 562

- Determine whether the declaration's Submission Unit Type represents the start of a new regulatory activity using the exact FDA Regional CV/IG semantics.
- Compare its UUID against all prior activity-start UUIDs in the same application history.
- If a start declaration reuses a UUID already assigned to a different activity start, emit a High Error finding.
- Do not treat every repeat of a UUID as a violation: ordinary subsequent sequences in the same activity must reuse the established UUID.
- Do not infer the start/continuation classification from the four one-time types used by US-eCTD4-560 unless the exact source mapping independently establishes that classification.
- Grouped Submission declarations must be evaluated independently, with their application association retained.

### 3.3 Criterion 563

For every activity:
- Each sequence declaration must resolve to the same unique UUID.
- The first v4.0 declaration for a v3.2.2-open activity must contain the UUID plus exactly the applicable legacy OID/sequence alias.
- Later v4.0 declarations for that activity must reference the UUID and must not repeat the legacy sequence alias.
- A legacy alias attached to multiple declarations, attached to a different UUID, missing where the admitted history says the activity is a forward-compatible continuation, or repeated after the first v4.0 declaration is a High Error or `not_evaluable` according to whether the authoritative evidence establishes a definite violation or leaves the activity identity uncertain.
- A new v4.0 activity must not be misclassified as a forward-compatible continuation merely because an OID appears in malformed or unrelated metadata.

## 4. Data completeness and provenance gate

The current manifest-based admission checks local message inventory and SHA-256 integrity but relies on an operator assertion that the history is complete. It does not authenticate that assertion or independently reconcile the dossier against FDA transmission records.

History-wide 562/563 results must remain `not_evaluable` unless:
1. all required application messages have been admitted;
2. the sequence inventory is contiguous under the supported history model;
3. source hashes and parsed application identities reconcile;
4. grouped applications and Submission declarations are unambiguously associated; and
5. the run report records the evidence source and completeness limitation.

A passing local folder scan is not proof of complete FDA-transmitted history.

## 5. Regression acceptance matrix

| Scenario | 562 expected | 563 expected |
|---|---|---|
| Two distinct new activities with distinct UUIDs | Pass | Pass |
| Two new-activity starts in one application reuse one UUID | High Error | Evaluate only if the activity mapping remains unambiguous; otherwise not evaluable |
| Subsequent sequence repeats the existing activity UUID | Pass | Pass |
| First v4 message continues v3.2.2 activity with UUID + valid legacy OID/sequence | Pass | Pass |
| Second and later v4 messages use UUID only | Pass | Pass |
| Legacy OID/sequence alias repeated on a later v4 message | Not applicable unless it is also a new start | High Error |
| Legacy alias links to two UUIDs | Not evaluable | Not evaluable |
| Activity-start classification cannot be established from the exact source mapping | Not evaluable | Evaluate only the independently proven identifier invariants |
| Grouped message contains separate Submission declarations with different UUIDs | Evaluate each activity separately | Evaluate each activity separately |
| Missing prior history, sequence gap, duplicate/conflicting message identity | Not evaluable | Not evaluable |

## 6. Implementation gates

1. Verify the exact FDA CV v1.2 code-to-label mappings for Submission Unit Type and Submission Type, including any source-defined activity-start classification.
2. Extend the normalized projection to retain per-declaration identifiers and source-order index. PR #118 introduces this data-model foundation.
3. Add an application-level declaration ledger that does not prematurely merge repeated UUIDs before criterion 562 can detect duplicate activity starts.
4. Implement explicit forward-compatibility state for legacy OID/sequence aliases.
5. Add source-derived positive, negative, grouped, duplicate, legacy-continuation and incomplete-history fixtures.
6. Wire the scoped 563 declaration UUID check through the public FDA profile and verify effective-date behavior at 2027-01-15 / 2027-01-16; keep 562 unimplemented until the exact activity-start mapping is sourced. (The date-gate regression is maintained in `tests/test_rule_engine_effective_dates.py`.)
7. Require full CI on the exact merged commit and independent review of every expected finding.

## 7. Current status

- The parser preserves ordered Submission elements and all identifier items.
- The activity projection connects explicit UUID/legacy aliases and fails closed on identifier reuse ambiguity within a grouped message.
- PR #120 merged per-declaration identifier and source-order retention after superseding PR #118.
- US-eCTD4-562 remains **not implemented** because the exact source-derived activity-start classification is not yet established.
- US-eCTD4-563 now has a scoped declaration-level UUID consistency precheck: each declaration must carry exactly one UUID matching the normalized activity UUID. Missing UUIDs produce a High Error finding; multiple UUIDs or ambiguous activity identity remain not evaluable. The check is effective-date gated to 2027-01-16 and requires admitted application history.
- This scoped 563 implementation does not yet complete all legacy-alias state and application-history edge cases or establish the completeness of FDA-transmitted history.
- No FDA compliance, certification, or release-qualified claim is made.


## 8. Implemented supporting precheck (not criterion completion)

The internal rule `FDA-FC-ALIAS-001` is a scoped warning precheck based on FDA Regional IG v1.9 sections 8.2.8.2 and 8.2.8.6. It checks that a v3.2.2-forward-compatible activity carries exactly one UUID plus one FDA Center OID/sequence alias in its first v4.0 declaration, and warns if that legacy alias is repeated in a later v4.0 declaration. The rule is wired to the same admitted-history manifest gate as 560/561/563.

The numbered rule `US-eCTD4-563` additionally checks every retained Submission declaration for exactly one UUID matching its normalized activity UUID. Missing declaration UUIDs produce a High Error finding; multiple UUIDs in one declaration remain not evaluable. This closes a specific declaration-level gap, but does not claim complete criterion coverage across all FDA history and grouped-submission edge cases.

This supporting rule is not assigned an FDA regulatory criterion number and does not claim full US-eCTD4-563 coverage. It does not establish the full relationship between all possible activity declarations or resolve the 562 activity-start classification. The profile records 563 as an `implemented_independent_precheck` with a 2027-01-16 effective date; 562 remains `not_implemented` pending complete source-derived semantics and regression coverage.

Repository state note: PR #120 was merged; PR #118 was closed as superseded.

## 9. Lossless FDA 562 declaration ledger foundation

The application-level ledger is implemented in `src/open_ectd_validator/v4/fda_562_declaration_ledger.py`. It creates one record for each individual `Submission` declaration before activity grouping and retains application identity, sequence number, message ID, source XML reference, declaration order, Submission Unit Type code/system, Submission Type code/system, and all identifier items including legacy aliases.

The ledger deliberately does not classify any Submission Unit Type as an activity start or continuation. Its `activity_start_classification` remains `not_evaluable`, and `evaluable_for_562` remains false until both admitted-history completeness and an explicit source-derived classification with provenance are present. Duplicate sequence numbers, missing Submission elements, and missing history attestation are surfaced as ledger issues.

Six focused regression tests cover grouped declaration ordering, repeated UUID preservation, UUID plus legacy alias retention, the unclassified state, missing history attestation, and missing Submission elements. These tests validate the data-model foundation only. They do not implement or validate criterion 562.

The original PR #126 branch was based on the pre-PR-125 main commit. This rebased branch carries the same two implementation files on top of the updated main commit, while retaining the corrected criterion status and effective-date documentation already merged through PR #125.

## 10. Source review: FDA Regional CV v1.2 and TCG v1.5

The repository's CI workflow supplies `docs/usfda_cv_package_v1_2.zip` through `FDA_CV_PACKAGE_V1_2`, so the official-package integration test is enabled during the full test run rather than skipped for a missing environment variable. The test asserts CV package version 1.2, workbook version 1.7, seven active Submission Unit Types, and eleven Submission Type applicability rows, then exercises allowed and prohibited pairs through the public validation path.

That integration test establishes Submission Unit Type / Submission Type applicability. It does not establish which unit types start a new regulatory activity. The current loader reads the CL13 code list and the workbook's Submission Type applicability matrix; it does not extract or validate a source-defined activity-start classification.

FDA TCG v1.5 Appendix A, Table 2 describes allowed Submission Type / Submission Unit Type combinations. Table 3 describes the uses of Presubmission, Application, Amendment, and related unit types. Those descriptions provide context, but the tables do not state an exhaustive, normative mapping of every Submission Unit Type to the criterion 562 states `new activity` or `continuation`. The 560 rule's one-time types are a separate uniqueness check and must not be repurposed as a 562 classification map.

Accordingly, no mapping has been inferred from labels, descriptive prose, or 560. Criterion 562 remains not implemented until an explicit authoritative mapping or an unambiguous normative rule is located and versioned. Sources reviewed:
- FDA TCG v1.5, Appendix A, Tables 2 and 3 (PDF pages 34-35): https://www.fda.gov/media/179700/download?attachment=
- FDA Validation Criteria v1.7, US-eCTD4-560 description (PDF page 21): https://www.fda.gov/media/194434/download?attachment=
- FDA Regional CV / eCTD v4.0 standards version history (CV package v1.2 support begins 2026-09-28): https://www.fda.gov/drugs/electronic-regulatory-submission-and-review/ectd-submission-standards-ectd-v40-and-regional-m1


## 11. Additional lifecycle source review: FDA Regional IG v1.9 and TCG v1.5

A follow-up review of the current FDA Regional Module 1 IG v1.9 and TCG v1.5 clarifies the examples and semantics relevant to future 562 classification, but still does not provide a complete normative mapping from every Submission Unit Type to `new activity` versus `continuation`.

### 11.1 Regional IG v1.9 examples

Section 8.2.8.5.1 is explicitly titled **New Regulatory Activities – Submitted as v4.0 Messages**. Its example contains one UUID item and a Submission Type code of `us_submission_type_1`. Section 8.2.8.6 is explicitly titled **Open Regulatory Activities Initiated with eCTD v3.2.2 – Initial v4.0 Message**. Its example contains a UUID plus the FDA Center OID / legacy sequence alias and a Submission Type code of `us_submission_type_3`. The latter section says subsequent v4.0 submission units for that activity reference the established UUID.

These are authoritative positive examples for two lifecycle scenarios. They are not an exhaustive mapping of all Submission Unit Type codes. In particular, the examples show **Submission Type** codes, while criterion 562's problem statement keys the classification to **Submission Unit Type**. The examples must not be misread as a complete unit-type lookup table.

### 11.2 TCG v1.5 Appendix A

Table 2 defines allowable Submission Type / Submission Unit Type combinations. Table 3 describes the unit types, including:
- **Presubmission:** material sent before the full application, including rolling-review or reviewable units.
- **Application:** primary supportive material for the application, with only one Application subtype in a submission group.
- **Amendment:** additional supportive material augmenting information previously submitted.
- **Resubmission:** additional information following an FDA action communication.
- **Report, Original, and Correspondence:** defined by their stated reporting, promotional/postmarketing, and routine correspondence purposes.

These definitions distinguish use cases, but do not state that every unit type always starts or always continues a regulatory activity. For example, the same Submission Type may be paired with multiple unit types, and a Resubmission follows an action communication but the table does not itself specify the criterion 562 start/continuation classification. The word “Application” in a unit-type description is not by itself sufficient proof of the 562 state.

### 11.3 Implementation consequence

Do not implement a hard-coded mapping from these descriptions. Preserve the exact CV code, code system, Submission Type, declaration order, and source message in the ledger. A candidate mapping may be promoted to executable rule data only when an FDA source explicitly defines the activity-start semantics for the relevant code/version, or when FDA sample messages plus normative text establish the classification without inference. Record source URL, document version, section/table, effective interval, and test fixture provenance for every promoted mapping.

The current evidence therefore improves lifecycle fixture design but does **not** change the status of US-eCTD4-562: not implemented / not evaluable. It also does not broaden the scoped US-eCTD4-563 precheck.

Sources reviewed:
- FDA Regional Module 1 IG v1.9, sections 8.2.8.5.1 and 8.2.8.6 (PDF pages 26-27): https://www.fda.gov/media/194432/download?attachment=
- FDA eCTD v4.0 Technical Conformance Guide v1.5, Appendix A, Tables 2 and 3 (PDF pages 34-37): https://www.fda.gov/media/179700/download?attachment=
- FDA Validation Criteria v1.7, US-eCTD4-562 and US-eCTD4-563 (PDF page 36): https://www.fda.gov/media/194434/download?attachment=


## 12. Official FDA forward-compatibility sample package identified

The FDA eCTD v4.0 standards page lists **FDA Regional Forward Compatibility XML Samples**, version 1.0, under Supportive Files. The version-history entry says these samples were added on 2026-07-09. The same standards page separately lists FDA Regional Module 1 XML Samples version 3.0. This is a primary-source fixture source and should be included in the next source-artifact acquisition and review pass.

FDA's sample-submission process also explicitly distinguishes two requested test types: **eCTD v4.0 new application** and **eCTD v4.0 Forward Compatibility**. FDA says the sample submissions are technical conformance tests, not official submissions or scientific review. This reinforces the need to maintain separate new-activity and legacy-open-activity fixture families.

Important evidence boundary: the standards page confirms that the forward-compatibility sample archive exists and identifies its version, but the archive's individual XML files have not yet been acquired and inspected in this repository review. Therefore, no unit-type mapping or criterion 562 classification is inferred from the package listing alone. Once the archive is obtained, each message should be parsed and inventoried with its package path, message ID, sequence number, Submission Unit Type, Submission Type, all Submission identifiers, and any accompanying FDA explanatory documentation. Sample observations should be treated as corroborating examples, not as a complete normative mapping unless the accompanying FDA guidance explicitly establishes the semantics.

Sources:
- FDA eCTD Submission Standards for eCTD v4.0 and Regional M1, 2026 version history (2026-07-09) and Supportive Files listing: https://www.fda.gov/drugs/electronic-regulatory-submission-and-review/ectd-submission-standards-ectd-v40-and-regional-m1
- FDA Regional Forward Compatibility XML Samples v1.0 archive: https://www.fda.gov/media/193528/download?attachment=
- FDA, Submit an eCTD v4.0 or Standardized Data Sample to the FDA, sample process and sample type choices: https://www.fda.gov/drugs/electronic-regulatory-submission-and-review/submit-ectd-v40-or-standardized-data-sample-fda

**Status impact:** this identifies the next authoritative fixture source, but US-eCTD4-562 remains not implemented / not evaluable until the archive is inspected and a complete, versioned, source-supported activity-start classification is established.


## 13. Machine-readable forward-compatibility sample inventory

The package-level inventory contract is maintained at
`profiles/fda_forward_compatibility_sample_inventory.yaml`. It records the
official archive identity and source URLs, acquisition and inspection state,
sample-family distinctions, required sample/message/Submission-declaration
fields, extraction requirements, and the evidence gates for any future 562
classification.

The `samples` collection is intentionally empty while the archive remains
unacquired and uninspected. Null counts mean unknown, not zero. The inventory
must be populated only from exact archive members after recording the archive
and extracted-artifact SHA-256 fingerprints. Each individual Submission
declaration must remain separate and retain its source order and all
identifier items.

This is an inventory contract and acquisition checkpoint, not evidence that
the sample XML has been parsed. US-eCTD4-562 remains not implemented / not
evaluable. Sample observations may corroborate lifecycle semantics but cannot
be promoted into a normative code mapping without an authoritative FDA source
and reviewed regression fixtures.


## 14. FDA recommended forward-compatibility sample contents

A separate FDA document, **Recommended Contents of a Sample eCTD v4.0 Forward Compatibility Submission**, updated 2026-10-16, supplies a concrete checklist for inspecting forward-compatibility test material. It is distinct from the Regional Forward Compatibility XML Samples v1.0 archive and does not replace the normative Regional IG, CV, TCG, or Validation Criteria.

### 14.1 Minimum requirements

FDA specifies that at least Module 1 information must be included; Modules 2-5 are optional at the minimum-requirement level. The v4.0 sample must include submissionunit.xml according to the FDA Implementation Guide. The message and applicable FDA form (examples include 356h, 1571, and 3938) must agree on the six-digit application number, submission type, submission subtype, and submission date. FDA states that NDA, BLA, ANDA, and Commercial IND samples require a fillable FDA form.

These fields should be captured as cross-artifact reconciliation observations in the sample inventory. A mismatch can be surfaced as a sample-review issue, but must not be promoted to a numbered validation criterion unless the applicable authoritative criterion independently requires it.

### 14.2 Recommended module observations

The guidance recommends the following representative content:
- **Module 1:** a cover letter identifying the sample type and the appropriate FDA form.
- **Module 2:** at least one context of use using a forward-compatibility reference.
- **Module 3:** at least one context of use using a forward-compatibility reference within section 3.2.p, with appropriate keywords.
- **Module 4:** one study in section 4.2.3.1, 4.2.3.2, or 4.3.2.4.
- **Module 5:** one study in section 5.3.1.1, 5.3.1.2, 5.3.3.1, 5.3.3.2, 5.3.3.3, 5.3.3.4, 5.3.4, 5.3.5.1, or 5.3.5.2.

The inventory should record presence, source location, parse/review status, and the exact evidence supporting each observation. Since the guidance distinguishes minimum requirements from recommended representative module content, absence of optional Modules 2-5 must not automatically be treated as a regulatory failure.

### 14.3 Criterion 562 boundary

The recommended sample contents document helps identify where forward-compatibility references and representative lifecycle content may appear. It does **not** define a complete mapping from Submission Unit Type codes to `new regulatory activity` versus `continuation`, nor does it independently establish the criterion 562 UUID uniqueness decision. Do not infer that mapping from module placement, context-of-use references, sample structure, or FDA form fields.

The machine-readable inventory records these requirements under `sample_structure_expectations` as sample-content observations only. The 562 promotion gate remains unchanged: an explicit normative FDA mapping or unambiguous normative semantics, versioned source citation, and reviewed positive/negative fixtures are still required.

Source:
- FDA, *Recommended Contents of a Sample eCTD v4.0 Forward Compatibility Submission*, updated 2026-10-16: https://www.fda.gov/media/195900/download


## 15. Evidence-scoped sample-family classification

The machine-readable sample inventory now treats an FDA sample-test type as
evidence for the test category selected by the submitter, not as a substitute
for inspecting each message's lifecycle semantics.

Each family declares:
- the exact FDA sample-test-type label;
- the source-document ID and page locator supporting that label;
- the narrow scope of what the classification establishes;
- explicit statements of what it does not establish.

The forward-compatibility and new-application categories remain separate. The
new-application category is a comparison category only; it is not asserted to
be contained in the forward-compatibility archive. Neither test-type label
establishes a per-message lifecycle state or a Submission Unit Type mapping
for US-eCTD4-562.

When actual archive members are acquired, every assigned sample-family record
must carry its own classification evidence object, linking the artifact to
the exact archive path and the FDA source-document evidence. Message-level
lifecycle interpretation remains a separate evidence decision. The archive
is still unacquired and uninspected, so no sample rows or per-message
classifications are populated at this stage.

Source:
- FDA, *Submit an eCTD v4.0 or Standardized Data Sample to the FDA*, sample
  test-type choices: https://www.fda.gov/drugs/electronic-regulatory-submission-and-review/submit-ectd-v40-or-standardized-data-sample-fda

