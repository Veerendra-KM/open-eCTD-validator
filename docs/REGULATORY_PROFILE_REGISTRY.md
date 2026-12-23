# Regulatory Profile Registry and Support Matrix

**Registry code:** `src/open_ectd_validator/profile_registry.py`  
**Profile manifests:** `profiles/*_ectd_*.yaml`  
**Review date:** 2026-12-22

## Purpose and interpretation

The registry loads the repository's versioned authority manifests by exact
profile ID. It does not guess a profile from an authority name, silently select
a version, or treat the presence of a YAML manifest as proof that its criteria
are implemented.

Coverage summaries preserve the status declared by each profile. Generic
package checks are counted separately from regulatory criteria. In particular,
`implemented_independent_precheck` means a limited independent check exists;
it does not mean that the full criterion or the authority's complete validation
suite is reproduced.

The registry is a profile-selection and coverage-governance foundation. It is
not itself a regulatory validator.

## Profile inventory

| Exact profile ID | eCTD | Source baseline recorded in manifest | Current evidence boundary |
|---|---:|---|---|
| `FDA-ECTD-3.2.2` | 3.2.2 | FDA validation criteria 4.7; FDA regional M1 3.3 | Partial. Generic checks and selected independent pre-checks only; criterion-by-criterion coverage remains incomplete. |
| `EU-ECTD-3.2.2` | 3.2.2 | EU M1 3.1.1; EU validation criteria 8.2 | Partial. Regional DTD/XML pre-checks exist; complete criteria and accepted-format checks remain outstanding. |
| `AU-ECTD-3.2.2` | 3.2.2 | TGA AU M1 3.2; associated validation criteria 3.2 | Source baseline recorded; TGA-specific XSD, criteria and controlled-value execution remain unimplemented. |
| `HC-ECTD-3.2.2` | 3.2.2 | Health Canada validation rules 5.3 | Source baseline recorded; Canadian Module 1, REP and criterion-level execution remain unimplemented. |
| `FDA-ECTD-4.0` | 4.0 | FDA Regional IG 1.9; CV 1.2; Technical Conformance Guide 1.5; validation criteria 1.7; ICH IG 1.7 | Partial. US-eCTD4-501, -502, -503, -504, -505 and -558 have scoped independent pre-checks; most FDA-specific criteria remain unimplemented. |
| `EU-ECTD-4.0` | 4.0 | EU validation criteria 1.1 final; EU CV v4; EU IG v1.3 draft; Practical Guidance v1 | Provisional regional implementation baseline. Draft guide-derived requirements must not be treated as final. No complete EU v4 criterion set is implemented. |
| `AU-ECTD-4.0` | 4.0 | TGA AU Module 1 v4.0 draft (last updated 2025-07-28); ICH IG 1.7 | Provisional pilot baseline. Draft warnings.xml inventory metadata is not a final regional package rule set. |
| `JP-ECTD-4.0` | 4.0 | JP IG 1.6.0; domestic package 1.6.0.5; ICH IG 1.7 | Official ZIP inspected and fingerprinted. 14 CV/Genericode sets (193 values) and 13 OID registrations cross-checked. Nine PMDA CV code-value criteria have scoped independent pre-checks; two are partial. Row-specific JP Context of Use matrix checks cover JP-eCTD4-138 through -150 for the implemented entries -138/-139/-140/-141/-142/-143/-144/-145/-146/-147/-148/-149/-150, under documented prerequisites and scope gates. JP-eCTD4-151 has a partial application-history evaluator with single-file CSR matching; multi-file CSR classification and complete lifecycle-aware selection remain outstanding. The 362-entry domestic checklist and PMDA tool manual are not fully implemented. |

No Health Canada eCTD v4.0 profile is present. Do not infer one from the
Health Canada v3.2.2 profile. ICH eCTD v4.0 Appendix 2 is a separate
harmonized rule pack and must not be mistaken for a regional Module 1 profile.

## Registry API

```python
from pathlib import Path

from open_ectd_validator.profile_registry import ValidationProfileRegistry

registry = ValidationProfileRegistry.from_directory(Path("profiles"))

# Exact identifiers only; unknown IDs return None.
profile = registry.get("FDA-ECTD-4.0")

# A status inventory; generic checks are not counted as regulatory criteria.
summary = registry.coverage_summary("FDA-ECTD-4.0")
print(summary.regulatory_rule_status_counts)

# Execution uses the exact profile ID and preserves skipped rule states.
result = registry.execute("FDA-ECTD-4.0", "path/to/submission", handlers={})
```

The registry rejects duplicate profile IDs. `matching(authority, ectd_version)`
returns all exact authority/version matches rather than choosing a winner when
more than one profile matches. Package-manifest YAML files are excluded from
profile discovery by the filename contract.

## Promotion gates for established profiles

Before a profile or criterion is described as fully supported:

1. Pin the exact official source release, publication/effective date and
   applicability scope. Draft, pilot, final and withdrawn sources must remain
   distinguishable.
2. Preserve the original criterion identifier, text, severity, effective
   date, exceptions and dependencies.
3. Identify the exact executable handler and the profile/version that enables it.
4. Provide source-derived positive and negative fixtures, including boundary
   and exception cases.
5. Verify official package members, schema dependencies, controlled values,
   OIDs and checksums against the source package where applicable.
6. Demonstrate execution through the application pipeline and review report
   output, not only a unit-level helper.
7. Record the test command, fixture/package fingerprints, result and commit.
8. Keep unsupported and not-evaluable states distinct from pass.

The registry currently inventories manifest status, provides an exact-ID
entry point into the shared rule engine, and supplies the desktop profile
selector. Source records now support explicit `release_status` values
(`final`, `draft`, `pilot`, `withdrawn`, `unknown`), ISO publication,
effective and retrieval dates, plus an optional artifact filename and SHA-256
fingerprint. Missing lifecycle metadata defaults to `unknown`; the loader does
not infer finality from a version label or URL. A fingerprint is recorded only
when a source artifact has actually been inspected and hashed. These fields
improve provenance but do not independently verify remote URLs, refresh status,
criterion completeness or regulator acceptance.


## PMDA v1.6.0.5 evidence update (2026-12-22)

The Japanese PMDA package archive is now inspected and fingerprinted. Its CV
loader reconciles the 2026-12 workbook, all 14 Genericode sets and 13 current
OID-bearing vocabularies. The scoped field-level pre-check covers the PMDA
code-value branches of nine domestic checklist criteria, with JP-eCTD4-097
and JP-eCTD4-135 explicitly partial. The row-specific Context of Use matrix
pre-check executes JP-eCTD4-138/-139/-140/-141/-142/-143/-144/-145/-146/-147/-148
under explicit eCTD-type, ICH CV and document-reference prerequisites.
For type b, -145 requires JP Study Data Category on each Context of Use;
for type c, -146 prohibits it. For -147, unresolved or ambiguous Document
references are not_evaluable; directory-boundary fixtures guard the
study-data path scopes. These are
independent pre-checks, not full criterion coverage, a full PMDA
submission-system implementation, or an assertion of regulator acceptance.
See docs/PMDA_JP_ECTD4_PACKAGE_INVENTORY.md and
docs/PMDA_JP_ECTD4_V1605_CV_MANIFEST.json for exact evidence and limits.


## PMDA criterion 151 implementation boundary (2026-12-23)

The PMDA profile now includes a partial JP-eCTD4-151 application-history evaluator. PR #102 is merged as `b0540840e4d53038a1ae71301937c5f5ca3d03e8`; its CI passed 962 tests and skipped one. The implemented scope covers single-file CSR identification using the loaded ICH document vocabulary and comparison of the criterion's coded evidence. Type b is deferred and ambiguous/incomplete evidence is not_evaluable. Multi-file CSR grouping, source-verified lifecycle selection and comprehensive official-package end-to-end fixtures remain outstanding. The profile therefore remains Partial and no full criterion 151 or PMDA profile completion claim is made.

## FDA eCTD v4.0 future-effective submission-history rules (2026-12-23)

The FDA October 2026 Validation Criteria v1.7 list US-eCTD4-560 through
US-eCTD4-564 with an effective date of **2027-01-16**. They cover submission
unit type uniqueness within a regulatory activity, consistent submission
types across sequences, unique identifiers for new regulatory activities,
stable identifiers for continuing activities, and sender-defined keyword
display-name consistency across grouped applications.

These rules are **scheduled, not currently active** as of 2026-12-23. The
message model/parser groundwork in PR #108 preserves Submission identifiers,
their optional extensions, submission type code/codeSystem, and multiple
Submission elements. It does not implement or execute criteria 560-564.
Activation requires complete admitted application history, exact FDA
submission-unit-type classification, grouped-application context and
source-derived fixtures. See
[ FDA 2027-effective rules audit](FDA_V4_2027_EFFECTIVE_RULES_AUDIT.md).

