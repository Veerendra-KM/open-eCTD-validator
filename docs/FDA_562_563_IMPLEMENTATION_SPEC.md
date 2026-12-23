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
6. Wire the scoped 563 declaration UUID check through the public FDA profile and verify effective-date behavior at 2027-01-15 / 2027-01-16; keep 562 unimplemented until the exact activity-start mapping is sourced.
7. Require full CI on the exact merged commit and independent review of every expected finding.

## 7. Current status

- The parser preserves ordered Submission elements and all identifier items.
- The activity projection connects explicit UUID/legacy aliases and fails closed on identifier reuse ambiguity within a grouped message.
- PR #120 merged per-declaration identifier and source-order retention after superseding PR #118.
- US-eCTD4-562 remains **not implemented** because the exact source-derived activity-start classification is not yet established.
- US-eCTD4-563 has a scoped declaration-level UUID consistency precheck merged in PR #123. Each retained declaration must carry exactly one UUID matching its normalized activity UUID. Missing UUIDs produce a High Error finding; multiple UUIDs or ambiguous activity identity remain not evaluable. The check is effective-date gated to 2027-01-16 and requires admitted application history.
- The scoped 563 implementation does not yet complete all legacy-alias state, grouped-submission, and application-history edge cases or establish the completeness of FDA-transmitted history.
- No FDA compliance, certification, or release-qualified claim is made.


## 8. Implemented supporting precheck (not criterion completion)

The internal rule `FDA-FC-ALIAS-001` is a scoped warning precheck based on FDA Regional IG v1.9 sections 8.2.8.2 and 8.2.8.6. It checks that a v3.2.2-forward-compatible activity carries exactly one UUID plus one FDA Center OID/sequence alias in its first v4.0 declaration, and warns if that legacy alias is repeated in a later v4.0 declaration. The rule is wired to the same admitted-history manifest gate as 560/561/563.

The numbered rule `US-eCTD4-563` additionally checks every retained Submission declaration for exactly one UUID matching its normalized activity UUID. Missing declaration UUIDs produce a High Error finding; multiple UUIDs in one declaration remain not evaluable. This closes a specific declaration-level gap, but does not claim complete criterion coverage across all FDA history and grouped-submission edge cases.

## 9. Criterion 562 source review and declaration ledger

FDA Regional IG v1.9 section 8.2.8.5.1 illustrates a new regulatory activity with a UUID-only Submission identifier and Submission Type code `us_submission_type_1`. Section 8.2.8.6 illustrates the first v4.0 message for an open v3.2.2 activity with a UUID plus FDA Center OID/sequence alias and Submission Type code `us_submission_type_3`; later messages reference the established UUID. These examples establish the illustrated identity patterns, but do not provide an exhaustive mapping from every Submission Unit Type to an activity-start or continuation classification. The criterion's problem description refers to a Submission Unit Type, so the Submission Type examples must not be substituted for that missing mapping.

FDA Validation Criteria v1.7 criterion 562 requires the identifier starting a new regulatory activity to be unique. TCG Table 3 describes Submission Unit Type usage, while criterion 560 identifies four one-time types. Neither source, as reviewed, explicitly establishes that the criterion 560 one-time-type set is identical to the complete 562 activity-start classification. Therefore, 562 must not infer activity-start status from that set.

The new `fda_activity_ledger.py` module builds a lossless, source-ordered ledger from the admitted normalized projection. It retains application, sequence, message, declaration index, Submission Type, Submission Unit Type, all identifier items, parsed UUIDs, and recognized FDA legacy aliases. Repeated UUID occurrences are exposed as diagnostic evidence only; they are not automatically treated as duplicate activity starts. `activity_start_classification` remains `not_determined` until an exhaustive source-derived mapping is established. This ledger is infrastructure, not an executable FDA criterion.

Repository state note: PR #120 merged per-declaration identifier retention; PR #123 merged the scoped 563 declaration UUID consistency precheck; PR #118 was closed as superseded.
