# ICH eCTD v4.0 Appendix 2 Evaluator Audit

- **Audit baseline:** PR branch `work/pmda-v4-package-foundation`
- **Audited source:** ICH eCTD v4.0 Implementation Guide v1.7 rule catalogue and `src/open_ectd_validator/v4/rule_engine.py`
- **Catalogue size:** 85 rule entries / 85 distinct evaluator identifiers
- **Purpose:** identify evaluator-to-execution gaps before changing coverage status. This is an engineering audit, not a regulatory compliance statement.

## Audit method

1. Enumerate evaluator identifiers from `src/open_ectd_validator/data/v4_ich_appendix2_rules.yaml`.
2. Inspect the message rule dispatcher in `v4/rule_engine.py`.
3. Trace package, schema, and controlled-vocabulary rules to their dedicated modules rather than assuming every evaluator must appear as a local `_rule_check` branch.
4. Compare the catalogue status with executable behavior and tests.
5. Do not promote a rule to `implemented` without criterion-specific positive and negative fixtures.

A text-only search found 53 evaluator identifiers represented as direct branches in `_rule_check`. This is **not** a count of all implemented evaluators: XML parsing, schema validation, package checks, and controlled-vocabulary checks are delegated to dedicated functions/modules. The remaining identifiers require a module-by-module trace before they can be labelled missing.

## Resolved finding: eCTD4-043 through eCTD4-046

The Document identifier checks have now been separated into four non-overlapping responsibilities:

| Rule | Criterion responsibility | Executable behavior | Regression evidence |
|---|---|---|---|
| eCTD4-043 | Document identifier container is present | Detects a missing `document/id` element | Missing-container fixture asserts only eCTD4-043 |
| eCTD4-044 | Document identifier root has a non-empty value | Detects `id` present without `@root`, or with an empty root | Missing-root fixture asserts only eCTD4-044 |
| eCTD4-045 | Document identifier root is a UUID | Checks UUID syntax only when a root value is present | Malformed-root fixture asserts only eCTD4-045 |
| eCTD4-046 | Document identifier is unique | Detects duplicate document root values | Existing duplicate-identifier regression coverage |

### Source reconciliation

ICH eCTD v4.0 Implementation Guide v1.7, section 9.2.15.2.1 (`document.id`), specifies an `id` element with cardinality [1..1] and a `root` attribute with cardinality [1..1], whose allowed value is a valid UUID. The root is described as the global unique identifier of the document. The source package inspected for this branch is recorded in `profiles/ectd_v4_0_package_manifest.yaml` with the archive and PDF fingerprints.

The FDA October 2026 validation criteria provide a useful independent distinction: eCTD4-044 describes a missing `document.id@root` value, while eCTD4-045 explicitly describes a root value that is not a UUID. FDA criteria are used here as corroborating implementation detail; the harmonized requirement remains grounded in the ICH guide.

### Implementation decision

- eCTD4-043 now checks the existence of the `id` element, not the root attribute.
- eCTD4-044 now checks that `id@root` exists and is non-empty.
- eCTD4-045 remains the UUID-format check.
- eCTD4-046 remains the uniqueness check.
- The three new/updated focused tests assert that the missing-container, missing-root and malformed-UUID cases produce distinct rule IDs.

eCTD4-044 is therefore promoted from `not_implemented` to `implemented` within this explicit scope. This does not imply complete message schema validation; the selected local ICH schema remains a separate validation step.

## Audit guardrails

- Keep rule statuses evidence-based. A direct function name or catalogue evaluator string is not proof of executable coverage.
- Keep conditional rules conditional when required history, regional vocabulary, schema package, or submission root is absent.
- For every promoted rule, add a valid fixture, one or more invalid fixtures, and assertions for the exact rule ID.
- Preserve source guide version, package fingerprint, and applicability in findings.
- Do not claim complete ICH or regional validation from a green unit-test run.

## Next implementation checkpoint

Continue the evaluator trace for delegated package, controlled-vocabulary, schema, and history checks. Build a criterion-to-function-to-fixture matrix and select the next partial rule only after confirming source semantics and adding positive/negative fixtures.
