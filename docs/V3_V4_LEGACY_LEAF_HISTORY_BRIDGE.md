# v3.2.2 to v4.0 legacy Leaf Reference bridge

## Scope

The bridge combines an evidence-gated, read-only v3.2.2 sequence-history index
with the existing v4.0 admitted-history context. It supports the historical
existence checks for legacy Leaf References used as suspended Context of Use
identifiers (eCTD4-080) and Related Context of Use identifiers (eCTD4-026).
It does not treat a legacy Leaf in `documentReference` as an eCTD4-080
subject.

## Admission requirements

The caller must provide:

- an explicit application ID;
- a non-empty record explaining how the v3.2.2 dossier was associated with
  that application;
- one validation-evidence record for every discovered four-digit sequence;
- the exact SHA-256 of each sequence's `index.xml` bytes;
- the schema/DTD identifier and digest, validator identifier, and a reference
  to the external validation report.

The adapter checks current index bytes against the supplied digest and uses
the existing read-only v3.2.2 lifecycle reconstruction. Any reconstruction
issue, missing sequence evidence, duplicate Leaf ID, or hash mismatch blocks
the index from being marked complete.

## Rule mapping

- **eCTD4-080:** When a Context of Use is suspended and its identifier is a
  legacy Leaf Reference, the bridge checks whether that Leaf resolves
  uniquely to a prior-active document in the complete, application-matched
  v3.2.2 history. Missing/incomplete history produces a warning; a complete
  index that cannot resolve the Leaf produces an error.
- **eCTD4-026:** For each legacy Leaf Reference in
  `relatedContextOfUse`, the bridge checks whether the Leaf is uniquely
  prior-active. An unresolved Leaf in a complete index produces an error;
  missing/incomplete history produces a warning. A prior-active Leaf satisfies
  only the historical-existence component. Where the related reference is a
  legacy Leaf, the associated eCTD4-025 context-equivalence comparison must
  also be resolved through the accepted reviewer crosswalk; a prior-active
  result alone must not be reported as a complete replacement-group pass.
- **eCTD4-025:** This is not simply a context-group-ID comparison. The FDA
  criteria require the current Context of Use and the referenced Context of Use
  to have the same Context of Use code and Keyword code combination, or
  matching v3.2.2 equivalents. The current v3 history index reconstructs Leaf
  lifecycle state only; it does not currently capture that equivalent
  classification. Therefore, when a legacy related Leaf is prior-active, the
  bridge records an explicit *unverified* warning rather than claiming a pass.
  The bridge now accepts a separate reviewer-approved crosswalk record
  containing the legacy-equivalent Context of Use code, code system, complete
  keyword-code combination, stable source-evidence reference and SHA-256,
  application ID, reviewer ID, and review-decision ID. A unique accepted
  record with exact code/system/keyword equality resolves this comparison;
  a verified value mismatch is an eCTD4-025 error. Missing, duplicate,
  conflicting, rejected, malformed, or wrong-application records remain
  warnings and fail closed. The supplied source bytes must match the declared
  SHA-256 before a mismatch can be classified as an eCTD4-025 error. This
  verifies byte integrity, not the authenticity of the reviewer or the
  correctness of the crosswalk's interpretation. These values must never be
  inferred from a Leaf ID, filename, or folder path.
- **documentReference:** Deliberately not classified as eCTD4-080. The
  suspended-Context-of-Use rule applies to the Context of Use identifier,
  while the Related Context of Use rule applies to its related identifiers.

The v4 admission and completeness gates execute before the bridge. A failed
gate prevents legacy-reference evaluation. The adapter retains application
association evidence, validation report references, source index hashes,
schema/DTD identifiers and hashes, and validator identifiers with findings.

## Important limitations

This bridge verifies supplied evidence fields and source hashes; it does not
execute an official v3.2.2 DTD validator or independently authenticate the
external validation report, application mapping, reviewer, or validator
identity. The completeness attestation for v4 history remains an operator
assertion, not independent proof of a complete dossier.

The bridge is an integration foundation, not full eCTD4-080 or eCTD4-026
regulatory coverage. It does not independently establish the semantic correctness of eCTD4-025
crosswalk classifications for legacy related references, does not mutate either submission, and must not be used
to claim authority acceptance or complete regulatory validation.
