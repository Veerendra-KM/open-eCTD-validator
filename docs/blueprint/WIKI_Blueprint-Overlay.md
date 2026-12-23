# Open eCTD Validator Blueprint Overlay

**Status:** Engineering blueprint and execution control document  
**Baseline:** `main`, 2026-12-23  
**Purpose:** Provide a governed architecture and ordered delivery plan for expanding the ICH core and authority-specific eCTD validation profiles.

> This blueprint is an engineering plan, not a regulatory specification, validation certificate, or claim of authority acceptance. A profile is only as complete as its verified sources, implemented rules, fixtures, and end-to-end evidence.

## 1. Architecture

```mermaid
flowchart TD
    A[Authoritative regulatory sources] --> B[Source and version registry]
    B --> C[Blueprint and rule governance]
    C --> D[Rule catalogue and applicability matrix]
    D --> E[ICH core validation engine]
    D --> F[Regional profile adapters]
    E --> G[Unified execution orchestrator]
    F --> G
    G --> H[Evidence and provenance ledger]
    H --> I[QMS reviewer workflow]
    H --> J[Reports and exports]
    H --> K[Analytics and regression intelligence]
    L[Official packages and controlled vocabularies] --> E
    L --> F
    M[Fixtures and regression suites] --> G
    N[Profile scope and history gates] --> G
```

### Architectural responsibilities

| Layer | Responsibility | Required safeguards |
|---|---|---|
| Source intelligence | Track regulator, document, version, publication/effective dates, status, artifact and digest | Draft/final/withdrawn distinctions; no inferred currency |
| Rule governance | Store criterion identity, text, scope, severity, dependencies and implementation mapping | Preserve source wording and exceptions; trace every executable rule |
| ICH core | Parse and validate shared eCTD v4 message structures, schemas, CVs, identifiers and common constraints | Keep v4 semantics separate from v3.2.2 assumptions |
| Regional adapters | Apply authority-specific M1, controlled values, criteria and exceptions | Exact profile ID/version; no cross-authority leakage |
| Execution orchestrator | Resolve prerequisites, execute selected rules and aggregate results | Distinguish pass, fail, warning, not-evaluable, deferred and skipped |
| Evidence ledger | Capture source fingerprint, profile, rule, input identity, execution result and diagnostics | Reproducible, attributable evidence; avoid unsupported pass |
| QMS and analytics | Reviewer decisions, comments, audit trail, trend and portfolio views | Reviewer actions remain distinct from validator findings |

## 2. Canonical rule lifecycle

```mermaid
flowchart TD
    A[Identify authoritative source] --> B[Pin release and applicability]
    B --> C[Extract criterion and dependencies]
    C --> D[Map to profile and rule ID]
    D --> E[Design positive, negative and boundary fixtures]
    E --> F[Implement isolated rule handler]
    F --> G[Unit and package-level tests]
    G --> H[Execute through application pipeline]
    H --> I[Review evidence and report output]
    I --> J{All promotion gates met?}
    J -->|No| K[Partial, blocked or not-evaluable]
    J -->|Yes| L[Merge and record verified status]
    L --> M[Monitor source changes and regression]
```

Each rule record should carry, where available:

- Stable internal rule ID and original authority criterion ID.
- Authority, region, eCTD version and exact profile ID.
- Source title, source version, release status, publication/effective date and artifact SHA-256.
- Original criterion text, applicability, severity, exceptions and dependencies.
- Handler/module reference and implementation status.
- Fixture IDs, expected outcomes, package fingerprints and test commands.
- Latest reviewed commit, CI run and evidence status.
- Explicit limitations and unresolved interpretation questions.

## 3. Profile execution strategy

Profiles are selected by exact registry identifier. The engine must not infer a version or silently fall back to another authority profile.

| Profile | Baseline in current registry | Execution strategy |
|---|---|---|
| ICH eCTD 4.0 core | IG 1.7, CV 1.0.3, Code List 7.0 | Continue package/schema/message checks and shared rule coverage |
| FDA eCTD 4.0 | Regional IG 1.9, CV 1.2, TCG 1.5, criteria 1.7 | Expand criterion-by-criterion from verified sources; keep existing pre-checks scoped |
| EU eCTD 4.0 | EU CV v4, IG 1.3 draft, criteria 1.1 final | Treat draft-derived requirements as provisional; seek final source confirmation |
| PMDA JP eCTD 4.0 | JP IG 1.6.0, domestic package 1.6.0.5, ICH IG 1.7 | Continue matrix checks and criterion 151; preserve explicit scope gates |
| TGA AU eCTD 4.0 | AU M1 v4 draft plus ICH IG 1.7 | Pilot only; do not promote draft warning metadata to final regional rules |
| FDA eCTD 3.2.2 | FDA criteria 4.7 and regional M1 3.3 | Continue source-backed legacy rule coverage |
| EU eCTD 3.2.2 | EU M1 3.1.1 and criteria 8.2 | Continue DTD/XML and regional rule coverage |
| TGA AU eCTD 3.2.2 | AU M1 3.2 and criteria 3.2 | Source verification and implementation required |
| Health Canada eCTD 3.2.2 | Validation rules 5.3 | M1, REP and criterion-level implementation required |

The registry's source baseline is not proof that the complete profile is implemented. No Health Canada eCTD v4.0 profile is implied.

## 4. Ordered execution backlog

### Workstream A: PMDA criterion 151 correctness

The initial lifecycle/source review is recorded in [PMDA 151 Lifecycle Source Audit](PMDA151_LIFECYCLE_SOURCE_AUDIT.md). It is a source-gated review: current ICH v1.7 and PMDA multi-file CSR mapping still require direct verification before changing population semantics.

1. Verify the current loaded ICH document vocabulary and relevant document-type mappings against the official package, not synthetic fixtures alone.
2. Establish the authoritative distinction between single-file CSR and multi-file CSR representations, including all relevant E3-reference document types and relationship semantics.
3. Extend the normalized model/parser only where the source structure requires it. Preserve source order and repeated coded values.
4. Implement multi-file CSR grouping only from authoritative coded relationships or verified document-reference semantics. Do not infer a group from filenames or directory names.
5. Implement lifecycle-aware selection of current Contexts of Use. Establish the meaning of status codes, replacement/supersession and related-context relationships from the ICH model before filtering.
6. Compare each applicable electronic study-data CoU against the appropriate CSR CoU population using the criterion's coded fields and presence/absence rules.
7. Add end-to-end fixtures for type a, type b deferral and type c; single-file and multi-file CSR; matching, mismatch, missing optional values, repeated keywords, OID-version suffixes, incomplete history and ambiguous relationships.
8. Run official-package integration tests and full CI. Keep unsupported cases not-evaluable.

**Acceptance:** Every implemented outcome is supported by source-derived fixtures and full pipeline evidence. Multi-file support is not marked complete until grouping and matching semantics are verified.

### Workstream B: ICH v4 core

- Audit schema and message parser coverage against the pinned ICH IG release.
- Validate CV and Code List loading, OID mappings, active/inactive values and provenance.
- Build reusable lifecycle/history services without importing v3.2.2 operation assumptions.
- Add parser round-trip and malformed/ambiguous message fixtures.
- Keep common ICH rules separate from regional rule handlers.

### Workstream C: Regional profile expansion

- FDA: map remaining criteria from the exact FDA criteria release, with separate applicability and evidence rows.
- EU: separate final-source rules from draft-derived pilot checks and record source lifecycle.
- PMDA: continue official package reconciliation, domestic checklist coverage and criterion-specific test matrices.
- TGA: obtain and pin final regional sources before promoting pilot rules.
- Health Canada: continue v3.2.2 M1/REP/criteria work; do not create a v4 profile without an authoritative baseline.
- For every profile, add positive, negative, exception and boundary fixtures and execute through the application pipeline.

### Workstream D: Evidence, QMS and reporting

- Make rule execution ledger rows consistent across desktop, JSON, CSV and HTML.
- Preserve source/profile fingerprints and exact rule execution states.
- Keep comments and reviewer decisions separate from findings.
- Verify audit trail, before/after comparisons, lifecycle timelines and reviewer metrics.
- Label quality indicators as engineering/quality metrics, never regulatory compliance scores.

### Workstream E: Regression and release governance

- Maintain a controlled fixture suite per authority/version.
- Run fast targeted tests for each change and full CI before merge.
- Run post-merge main CI and record its commit and result.
- Detect source-package changes and require impact analysis before updating a profile.
- Reconcile the master feature register only after implementation and evidence are mapped.

## 5. Status model and promotion gates

| State | Meaning |
|---|---|
| Planned | Blueprinted, no implementation claim |
| In progress | Code or tests under development |
| Implemented (code present) | Code exists, but full behavior may not be proven |
| Partial | Known subset works; scope is explicitly bounded |
| Blocked on source evidence | Authoritative input or interpretation is missing |
| Not evaluable | Runtime evidence is insufficient or ambiguous |
| Verified | Source-backed fixtures, pipeline execution, review and applicable CI evidence are recorded |
| Deferred | Rule is not applicable at this submission stage, where the source specifies deferral |

A rule can be promoted to **Verified** only when all applicable gates are met:

1. Source identity, release and applicability are pinned.
2. Criterion semantics and exceptions are documented.
3. Implementation is linked to the rule and profile.
4. Positive, negative and boundary fixtures pass.
5. Official package/schema/CV checks pass where applicable.
6. Application-level execution and report evidence are tested.
7. Full CI passes on the proposed commit.
8. Post-merge main CI passes and evidence is recorded.

## 6. Immediate delivery sequence

| Order | Deliverable | Completion condition |
|---:|---|---|
| 1 | Blueprint overlay and README navigation | Blueprint committed and linked |
| 2 | PMDA 151 source/mapping audit | Official document-type and multi-file relationship evidence recorded |
| 3 | Lifecycle semantics audit | Active/superseded context selection supported by source and parser fixtures |
| 4 | PMDA 151 multi-file implementation | Source-backed matching tests and full pipeline evidence |
| 5 | ICH core regression | Official package and message-model tests pass |
| 6 | Regional profile rule batches | Exact source, rule mapping and end-to-end fixtures per batch |
| 7 | Capability register reconciliation | Row-level implementation and CI evidence attached |

## 7. Non-goals and safety rails

- No claim of FDA, EMA, PMDA, TGA or Health Canada certification or acceptance.
- No inferred rule from a filename, code string, draft document or unverified CV mapping.
- No conversion of missing evidence into pass.
- No v3.2.2 lifecycle assumptions applied to eCTD v4.0.
- No capability percentage increase for documentation-only changes, refactors or test-count growth.
- No profile promoted from pilot/draft to established without an authoritative source review.

## 8. Project tracking

This document is the architecture and execution overlay. The [Master Feature Register](https://github.com/Veerendra-KM/open-eCTD-validator/blob/main/docs/MASTER_FEATURE_REGISTER.md) remains the capability inventory, and the [Regulatory Profile Registry](https://github.com/Veerendra-KM/open-eCTD-validator/blob/main/docs/REGULATORY_PROFILE_REGISTRY.md) remains the source/profile inventory. Keep these artifacts synchronized when a rule or profile crosses a promotion gate.
