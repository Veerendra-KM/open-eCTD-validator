# Engineering Blueprint Hub

This directory is the navigation and governance hub for the Open eCTD Validator engineering blueprint.

## Canonical documents

- [Blueprint Overlay](../BLUEPRINT_OVERLAY.md): layered architecture, rule lifecycle, profile strategy, status model, promotion gates and delivery sequence.
- [Workflow Flow Diagrams](FLOW_DIAGRAMS.md): visual workflows for package intake, profile dispatch, v3/v4 separation, FDA sample inspection, FDA 562/563 evidence gates, vocabulary loading, QMS triage and release promotion.
- [Regulatory Profile Registry](../REGULATORY_PROFILE_REGISTRY.md): authority/version profiles, source provenance and evidence boundaries.
- [Master Feature Register](../MASTER_FEATURE_REGISTER.md): capability inventory, status definitions and remaining work.
- [PMDA 151 lifecycle/source audit](../PMDA151_LIFECYCLE_SOURCE_AUDIT.md): current evidence, limitations and source-verification backlog.
- [ICH v1.7 source audit](../ICH_V4_IG_V17_SOURCE_AUDIT.md): current official package identity and remaining direct-inspection gates.

## Execution architecture

1. **Source intelligence:** pin the authority, artifact, version, effective date and digest. Keep draft, final and superseded material distinct.
2. **Rule governance:** preserve the original criterion, applicability, exceptions, dependencies and internal rule mapping.
3. **ICH core:** implement shared eCTD v4 message, schema, controlled-vocabulary and lifecycle behavior without importing v3.2.2 assumptions.
4. **Regional adapters:** execute only the exact selected authority/version profile and its verified scope.
5. **Orchestration and evidence:** record pass, fail, warning, not-evaluable, deferred and skipped states with reproducible provenance.
6. **QMS and analytics:** keep reviewer decisions and comments separate from validator findings; expose audit and trend information without presenting a quality score as compliance.
7. **Regression and release:** require source-backed positive, negative and boundary fixtures, application-level execution, full CI and post-merge main CI.

## Profile delivery roadmap

| Priority | Profile/workstream | Next evidence-led objective |
|---:|---|---|
| 1 | ICH eCTD v4.0 core | Verify current IG v1.7 message and lifecycle semantics, then map executable rules and regression fixtures. |
| 2 | PMDA Japan eCTD v4.0 | Complete criterion 151 source mapping, multi-file CSR semantics and application-history integration before widening claims. |
| 3 | FDA eCTD v4.0 | Map remaining criteria against the exact current FDA source package and add criterion-level pipeline fixtures. |
| 4 | EU eCTD v4.0 | Separate final requirements from draft/pilot material and pin each source release. |
| 5 | TGA eCTD v4.0 | Keep pilot preparation separate from final rules until authoritative regional sources are available. |
| 6 | Health Canada eCTD v3.2.2 | Continue regional M1, REP, controlled-value and criterion coverage against the applicable Canadian package. |
| 7 | Remaining v3.2.2 profiles | Expand FDA/EU/TGA structural and regional checks with exact DTD/XSD and criteria provenance. |

## Active execution queue

- [ ] Implement FDA US-eCTD4-560 through -564 with a 2027-01-16 effective-date gate, complete admitted-history requirements and grouped-application fixtures. Parser and identity-projection groundwork is in PR #109; criteria remain unimplemented.
- [x] PR #105 lifecycle projection merged as `a07d5bf7e42357c95fe1408a252f0491c44ba52d`; PR CI passed 972 tests, 1 skipped, 0 failed. Post-merge main CI is tracked separately.
- [ ] Complete the focused ICH v1.7 lifecycle clause-to-code review; the official package and Appendix 2 schema inventory are already held and fingerprinted.
- [ ] Verify the PMDA v1.6.0.5 document-type and multi-file CSR relationship mapping from official package artifacts.
- [ ] Add source-derived fixtures for lifecycle replacement, suspension, multi-file CSR and incomplete history.
- [ ] Wire lifecycle projection into a regional evaluator only after the source, parser representation and history completeness gates are verified.
- [ ] Reconcile each feature-register row with implementation, targeted tests, merged-main state and applicable CI evidence.

## Promotion gate

A rule is **Verified** only after its source and applicability are pinned, criterion semantics are documented, implementation is linked to the rule, positive/negative/boundary fixtures pass, official packages are checked where applicable, application-level evidence is tested, full CI passes, and post-merge main CI passes.

## Scope and safety

This hub does not assert regulator certification, authority acceptance, commercial-validator parity or complete profile coverage. Missing, ambiguous or unverified evidence must remain blocked or not-evaluable, never silently converted to pass. Documentation-only changes do not increase product capability counts.

## Wiki synchronization

The repository version is canonical. The GitHub Wiki page **Blueprint Overlay** should mirror [docs/BLUEPRINT_OVERLAY.md](../BLUEPRINT_OVERLAY.md) and link back to this hub. Update the wiki mirror whenever the canonical blueprint changes.
