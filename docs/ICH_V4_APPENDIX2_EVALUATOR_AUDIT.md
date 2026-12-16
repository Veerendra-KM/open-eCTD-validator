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

## Priority finding: eCTD4-044

| Field | Finding |
|---|---|
| Catalogue status | `not_implemented` |
| Evaluator identifier | `document_id_valid` |
| Direct evaluator branch | Not present in `_rule_check` |
| Adjacent checks | eCTD4-043 required identifier; eCTD4-045 UUID root; eCTD4-046 uniqueness |
| Existing test coverage | Tests cover required document identifier, UUID root, and duplicate identifier behavior; no dedicated eCTD4-044 test was identified in the audited test module |
| Decision | Keep `not_implemented` until the exact normative meaning is resolved and independently testable |

The FDA October 2026 validation-criteria document describes eCTD4-044 as “Document identifier must have a valid value” and distinguishes it from eCTD4-043 (identifier required), eCTD4-045 (root must be a UUID), and eCTD4-046 (uniqueness). Its problem/corrective-action text does not, by itself, define a separate lexical rule that can safely be implemented without duplicating the neighboring checks.

Source: [FDA Specifications for eCTD v4.0 Validation Criteria, October 2026](https://www.fda.gov/media/194434/download), section 4.2.13, pages 40–41 of the PDF.

The ICH v1.7 source package remains the normative baseline for the harmonized rule. Before implementation, inspect the complete Document identifier specification in section 9.2.15 and reconcile it with Appendix 2 and the relevant schema datatype. The implementation must then establish a non-overlapping decision table:

- identifier absent;
- identifier present but root absent/empty;
- root present but not a valid UUID;
- valid UUID;
- duplicate UUID (handled separately by eCTD4-046).

Do not infer that eCTD4-044 is simply another UUID check. If the normative guide/schema shows that its behavior is wholly enforced by schema or is indistinguishable from eCTD4-043/eCTD4-045, document that evidence and retain the catalogue status rationale rather than adding a duplicate runtime finding.

## Audit guardrails

- Keep rule statuses evidence-based. A direct function name or catalogue evaluator string is not proof of executable coverage.
- Keep conditional rules conditional when required history, regional vocabulary, schema package, or submission root is absent.
- For every promoted rule, add a valid fixture, one or more invalid fixtures, and assertions for the exact rule ID.
- Preserve source guide version, package fingerprint, and applicability in findings.
- Do not claim complete ICH or regional validation from a green unit-test run.

## Next implementation checkpoint

Resolve eCTD4-044 against the complete ICH v1.7 Document identifier specification and selected RPS schema. Then continue the evaluator trace for delegated package, CV, schema, and history checks, producing a criterion-to-function-to-fixture matrix before selecting further implementation work.
