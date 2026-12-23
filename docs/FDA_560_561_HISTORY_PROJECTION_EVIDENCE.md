# FDA US-eCTD4-560 / 561: history-projection implementation evidence

**Repository baseline:** `main` at merge commit `9addef3c2d4a542423258954420d02ee6269fced`  
**FDA source baseline:** Validation Criteria v1.7; Regional Module 1 IG v1.9; Regional CV package v1.2  
**Rule effective date:** 2027-01-16

## Implementation state

The public FDA eCTD v4.0 profile now routes US-eCTD4-560 and US-eCTD4-561 through the admitted application-history adapter and normalized activity projection. The evaluators consume per-Submission declarations retained in the projection. They do not independently rescan XML files to reconstruct activity membership.

- **US-eCTD4-560:** warning when a one-time FDA Submission Unit Type (Application, Original, Report or Correspondence) recurs within the same projected regulatory activity.
- **US-eCTD4-561:** high-error finding when the FDA Submission Type code/codeSystem changes across sequences in the same projected regulatory activity.
- Missing, invalid, incomplete or ambiguous history is fail-closed as `not_evaluable`.
- Rules remain subject to the shared effective-date gate. As of 2026-12-23, they are future-effective and must not execute as active checks before 2027-01-16.

## Data and admission chain

1. The operator supplies an FDA history manifest describing the local message inventory and asserting history completeness.
2. Admission validates the manifest structure, local message inventory and SHA-256 integrity.
3. Admitted messages are parsed with the v4.0 parser and reconciled against the manifest application identity and sequence inventory.
4. The application activity projection groups declarations only by explicitly supplied Submission identifiers and requires contiguous admitted history.
5. The public FDA profile dispatch invokes the 560/561 projection evaluators.

The manifest's completeness assertion is operator-provided. It is not authenticated and does not independently prove that every sequence transmitted to FDA is present. A trusted, auditable transmission-history source or controlled evidence process is still required before stronger reliance claims.

## Regression and CI evidence

The implementation adds focused tests for:
- repeated one-time Submission Unit Types;
- independent tracking of each one-time type;
- grouped-message ambiguity and fail-closed behavior;
- Submission Type changes across activity sequences;
- incomplete history;
- public FDA profile execution for both criteria.

The full unit and official FDA/ICH controlled-vocabulary integration workflow passed on commit `8c0d342477e19fa0b8590af1d825cddb200fec01` in [workflow run 51311470286](https://github.com/Veerendra-KM/open-ectd-validator/actions/runs/51311470286). PR [#116](https://github.com/Veerendra-KM/open-ectd-validator/pull/116) was merged as `9addef3c2d4a542423258954420d02ee6269fced`.

## Explicit limitations

- Grouped Submission declarations that cannot be unambiguously assigned to one activity remain not-evaluable for criterion 560. The projection must preserve enough enclosing declaration context to resolve this safely.
- The current history manifest does not authenticate the attester or independently reconcile the inventory against FDA gateway/transmission records.
- US-eCTD4-562 and US-eCTD4-563 are not implemented by this work. Legacy v3.2.2 continuation reconciliation remains a separate requirement.
- US-eCTD4-564 is not implemented.
- Passing the repository test suite is implementation evidence, not FDA certification or a claim of complete FDA validation.

## Next engineering gates

1. Extend normalized message/declaration context so grouped Submission declarations can be distinguished without inferring identity from filenames or folder names.
2. Add source-derived end-to-end grouped-submission fixtures and verify criterion 560 against the official FDA semantics.
3. Implement 562/563 using admitted activity identity, including new-activity uniqueness and v3.2.2-to-v4.0 continuation semantics.
4. Improve history provenance and completeness evidence.
5. Update the master feature register and FDA criterion coverage only after each behavior has source-derived tests and public-profile integration evidence.
