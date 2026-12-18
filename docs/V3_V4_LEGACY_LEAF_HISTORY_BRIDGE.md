# v3.2.2 to v4.0 legacy Leaf Reference bridge

## Scope

The `v3_legacy_history_bridge` module is an evidence-gated adapter for resolving
v4 forward-compatibility Leaf Reference identifiers against reconstructed
v3.2.2 document history. It is intentionally separate from the v4 message
parser and does not translate v3 lifecycle operations into v4 Context of Use
operations.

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

## Resolution semantics

A v4 identifier must use the recognized legacy Leaf Reference namespace and
contain a fragment. Resolution is permitted only when:

1. the supplied application ID exactly matches the indexed application;
2. the entire v3.2.2 history index is complete under the evidence gate; and
3. the Leaf ID resolves exactly once to a document still active at the end of
   the reconstructed v3.2.2 history.

Replaced or deleted Leaf IDs are not considered prior-active references.
Unknown, ambiguous, incomplete, and cross-application references fail closed.

## Important limitation

This adapter verifies evidence fields and source hashes; it does not execute
an official v3.2.2 DTD validator or independently authenticate the external
validation report, application mapping, reviewer, or validator identity.
Those remain provenance inputs that require controlled workflow and review.
Do not use this module alone to claim regulatory compliance or promote
eCTD4-080 to fully implemented. Integration into the admitted v4 history
context and end-to-end fixtures are still required.
