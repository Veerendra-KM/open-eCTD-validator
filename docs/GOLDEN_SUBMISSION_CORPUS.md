# Golden Submission and Fixture Corpus

## Current inventory

The machine-readable inventory is `tests/fixtures/golden_corpus_manifest.yaml`. It currently indexes two committed eCTD v4.0 XML fixtures:

- A synthetic positive message.
- A synthetic negative message.

**Neither is a regulator-reviewed or sponsor-derived golden submission.** They are synthetic regression fixtures. The manifest deliberately records missing SHA-256 fingerprints as `null` and labels their evidence status as `synthetic_regression_only`. They must not be counted as real submission coverage.

## What qualifies as a golden fixture

A fixture can be promoted only when the project records:

1. Public-source provenance or documented permission to use the material.
2. A reviewer-approved expected outcome and criterion-level finding mapping.
3. A SHA-256 fingerprint of the exact fixture bytes.
4. The exact authority schema, implementation guide and vocabulary versions used.
5. Positive, negative and boundary-case expectations where relevant.
6. A reproducible execution record tied to a repository commit and package fingerprint.

A synthetic fixture can remain useful indefinitely, but it must retain its synthetic classification. Never relabel a synthetic example as a real submission simply to improve coverage metrics.

## Execution

The existing v4.0 regression runner in `open_ectd_validator.v4.regression` runs the inventory's XML fixtures against an explicitly selected local ICH schema package. The schema package is operator-supplied and its fingerprint is recorded by the runner; a fingerprint alone does not authenticate the package origin.

The manifest is currently an inventory and acceptance contract, not an assertion that the two examples have passed the official schema regression runner. The automated inventory test checks safe paths, XML well-formedness, evidence labels and the promotion policy. It does not claim schema validity or regulator acceptance.

## Acquisition strategy

Prioritize public, officially supplied sample submissions and regulator feedback that can lawfully be redistributed. FDA's optional eCTD v4.0 sample submission process is one possible source of real processing feedback, but any sample's eligibility, permission, availability and feedback scope must be confirmed before adding it. Keep confidential sponsor dossiers out of the public repository unless explicit authorization and de-identification review are documented.
