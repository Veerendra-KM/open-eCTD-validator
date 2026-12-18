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
  `relatedContextOfUse`, the bridge checks prior-active existence. An
  unresolved Leaf in a complete index produces an error; missing/incomplete
  history produces a warning. When the Leaf is prior-active, the historical-existence check under
  eCTD4-026 does not emit a finding. A separate eCTD4-025 warning is retained
  because this index does not contain the v3 context-group metadata needed to
  verify matching-equivalence.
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
regulatory coverage. It does not establish eCTD4-025 equivalence for legacy
related references, does not mutate either submission, and must not be used
to claim authority acceptance or complete regulatory validation.
