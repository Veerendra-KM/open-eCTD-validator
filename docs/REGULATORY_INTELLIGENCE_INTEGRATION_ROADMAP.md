# Regulatory Intelligence Platform Integration Roadmap

## Purpose

This roadmap connects the existing validation, knowledge, change-control, lifecycle and portfolio modules into one evidence-led regulatory intelligence workflow. It is an implementation plan, not a claim that every listed workflow is complete or regulator-approved.

## Existing capability map

| User-facing capability | Current implementation areas | Integration priority |
|---|---|---|
| Validation intelligence dashboard | `dashboard.py`, `visual_analytics.py`, `analytics.py` | Connect rule semantics, execution coverage and portfolio evidence without conflating them |
| Visual analytics and management dashboard | `visual_analytics.py`, `management_export.py` | Add authority-aware hotspots, denominators and evidence-quality indicators |
| Multi-submission portfolio intelligence | `portfolio.py`, `portfolio_registry.py`, `lifecycle.py` | Stable project/application identity, authority-specific recurrence and comparable snapshot provenance |
| Regulatory vocabulary and finding semantics | `regulatory_vocabulary.py`, `diagnostic_enrichment.py`, `diagnostics.py` | Canonical taxonomy and explicit mapping confidence between raw diagnostics, rule IDs and remediation classes |
| Regulatory Rule Knowledge Base | `knowledge_base.py`, `data/regulatory_knowledge_base.yaml` | Stronger source/version/effective-date validation and executable-rule linkage |
| Regulatory Knowledge Explorer | `knowledge_explorer.py` | Search across criteria, source records, vocabulary, relationships and implementation evidence |
| Regulatory remediation intelligence | `remediation.py`, `portfolio.py` | Preserve separate reviewer decision, evidence and post-action observation records |
| Remediation effectiveness dashboard | `portfolio.py`, `visual_analytics.py` | Report baseline/post-action coverage, verification rates and recurrence with explicit denominators |
| Regulatory change impact intelligence | `change_impact.py`, `document_impact.py` | Connect specification deltas to candidate rule/document impacts and reviewer decisions |
| Regulatory specification version comparator | `spec_comparator.py` and comparator tests | Preserve source hashes, extracted change units and comparison reproducibility |
| Change-to-rule mapping and implementation planning | `change_impact.py`, `regulatory_traceability.py` | Reviewer-confirmed links from change events to rule versions, implementation tasks and submissions |
| Regulatory Rule Change Development Studio | `rule_studio.py`, `rule_studio_ui.py` | Draft, review, approve and version proposed rule changes with source and rationale |
| Automated Rule Regression Laboratory | `regression_lab.py`, `regression_lab_ui.py`, `v4/regression.py` | Run old/new rule versions against pinned fixtures and preserve reproducible result manifests |
| Advanced XML, PDF and eCTD lifecycle regression | XML/schema, PDF, lifecycle and regression modules | Maintain format-specific suites and lifecycle history fixtures, with no false equivalence between syntax and semantic checks |
| ICH sequence history intelligence | `sequence_history.py`, `sequence_history_analytics.py`, `v4/application_history.py`, `v4/history_admission.py` | Make history admission/completeness explicit before application-wide lifecycle conclusions |
| Document Content Intelligence Engine | `content_intelligence.py`, `content_intelligence_ui.py`, `content_analysis.py` | Link extracted document evidence to versioned content observations and reviewer-confirmed impact |
| Regulatory Impact Review Workspace | `impact_review.py`, `impact_review_ui.py` | Maintain auditable candidate impact decisions, owners, rationale and evidence |
| Impact Review Workspace and Portfolio Dashboard | `impact_portfolio.py`, `impact_portfolio_ui.py` | Consolidate workload, review states and overdue operational work without implying regulatory deadlines |
| Regulatory Change-to-Submission Traceability | `regulatory_traceability.py`, `regulatory_traceability_ui.py` | Require explicit change, rule, application, document/sequence and implementation evidence links |
| Validation error database | `data/validation_error_database.json`, `diagnostic_enrichment.py` | Improve source provenance, structured causes, applicability boundaries and version-aware remediation guidance |

## Integration sequence

### Phase 1: Portfolio evidence and remediation denominators

- Group repeated findings by authority and rule while retaining distinct project counts.
- Compare remediation plans only where a baseline finding and later snapshot both exist.
- Keep verification-step outcomes separate from observed recurrence.
- Show denominator-aware metrics in the portfolio and management dashboards.
- Preserve the limitation that absence from a later snapshot is not proof of causation or acceptance.

### Phase 2: Canonical regulatory semantics

- Define stable identifiers for authority, specification, version, criterion, rule, diagnostic, failure mode and remediation class.
- Require source identifiers and source-version metadata for authority-specific facts.
- Validate all references across the knowledge base and error database.
- Preserve raw validator messages alongside normalized semantics; never discard original diagnostic evidence.
- Represent uncertain or ambiguous mappings explicitly instead of silently selecting a match.

### Phase 3: Controlled rule change lifecycle

- Compare pinned specification versions and preserve hashes and extracted change units.
- Register candidate changes with publication and effective-date evidence.
- Map changes to candidate rules and affected profiles.
- Require human applicability decisions and rationale before implementation.
- Develop rule changes in the Rule Studio, then execute the Regression Laboratory against pinned fixtures.
- Promote only approved, reproducible rule packages into the active registry.
- Trace each implementation to affected submissions and validation runs.

### Phase 4: Application history and content intelligence

- Admit sequence history using an explicit inventory and provenance record.
- Retain imported-baseline start sequence and evidence reference on the resulting history object so downstream reports cannot lose the declared scope.
- Detect missing, duplicated, mismatched or out-of-scope sequence inputs.
- Return `not_evaluable` when application history is not proven complete for the requested evaluation.
- Reconstruct eCTD v3.2.2 lifecycle and ICH eCTD v4.0 Context of Use history using their distinct models.
- Compare document content only when supported by the relevant extraction and comparison evidence.
- Link content changes to candidate impact reviews, not automatic regulatory conclusions.

### Phase 5: Impact review and portfolio traceability

- Link a regulatory change to candidate rules, documents, applications and sequences.
- Preserve reviewer decisions, ownership, rationale, evidence and implementation status.
- Track overdue work as an operational threshold, not as an authority deadline.
- Produce change-to-rule-to-submission traceability reports with unresolved links clearly visible.

## Cross-platform acceptance criteria

A feature is considered integrated only when the evidence demonstrates:

1. **Identity:** stable IDs connect the same regulatory change, rule, finding, application, document and sequence across modules.
2. **Provenance:** every authority-specific conclusion points to a versioned source record or is explicitly marked as an unverified candidate.
3. **Scope:** authority, region, eCTD version, application type and effective-date boundaries are explicit.
4. **State:** draft, reviewed, approved, implemented and verified states are distinct and auditable.
5. **Reproducibility:** rule and regression results identify the rule version, fixture corpus, profile and execution environment.
6. **Completeness:** incomplete sequence or evidence inventories produce a bounded or `not_evaluable` result, not a confident pass.
7. **Explainability:** findings retain the raw diagnostic, normalized meaning, source criterion, impact, evidence and actionable remediation.
8. **Portfolio integrity:** aggregation identifies its source snapshots and does not imply that imported records represent every submission.
9. **Security:** local evidence stores remain outside submission packages; exports escape untrusted content and do not expose credentials or sponsor-sensitive content.
10. **No overclaim:** quality indicators, remediation observations and reviewer decisions are never presented as compliance or authority acceptance predictions.

## Evidence and release policy

- A passing unit test demonstrates only the tested behavior.
- Official schema validation demonstrates structural conformance to the pinned schema, not complete regulatory validation.
- Synthetic fixtures demonstrate controlled scenarios, not sponsor-submission acceptance.
- A rule is not promoted to verified solely because its implementation exists; source traceability, scope tests, negative tests and regression evidence are required.
- Authority-specific claims must be tied to the correct source version and effective date.
- Changes to the feature register must distinguish implemented, partially implemented, verified and not-evaluable states.

## Current tranche

- PR #212 extends portfolio and management analytics with authority-specific hotspots, evidence-denominator-aware remediation observations and a visual authority-hotspot workspace.
- PR #213 requires an explicit upstream history-completeness attestation before lifecycle projection.
- PR #214 adds an explicit imported-history baseline contract, preserving the default sequence-1 expectation and detecting gaps within the declared baseline range.
- The follow-up baseline provenance change retains the imported starting sequence and operator evidence reference on the returned history object. The reference remains a traceability pointer, not independent proof of source authenticity or exhaustive authority history.
- The source-verified history assembly API now requires a one-to-one match between each supplied snapshot and a successful source revalidation plus reviewer admission before it constructs an application history. It checks identity, fingerprints, duplicate messages/sequences and sequence gaps; its completeness result remains scoped to the admitted local inventory and does not assert authority-wide completeness.
- Lifecycle projection now has a dedicated admitted-history entry point. It rejects incomplete or non-admitted history bases and requires the parsed message set to reproduce the exact admitted snapshot inventory before resolving current Contexts of Use. This closes the handoff between source verification/reviewer admission and lifecycle analytics without promoting local completeness to authority-wide completeness.
- Each change requires its own final-head Python and container workflow evidence; none of these changes alone establishes regulatory acceptance or complete authority-transmitted history.
