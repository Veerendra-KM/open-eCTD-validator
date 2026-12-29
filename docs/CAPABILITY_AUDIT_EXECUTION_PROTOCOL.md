# Capability Audit Execution Protocol

**Audit objective:** establish a reproducible, row-by-row account of what the product can do today, what is only a foundation, and what evidence is still required before the next implementation tranche is selected.

**Baseline:** master feature register reviewed 2026-12-29; 76 tracked product capabilities after excluding one authority-level FDA roll-up row from the count. A direct recount finds 77 rows across the 10 primary tables: the standalone `FDA` row in the regional profile table is a summary of FDA coverage, not an additional independently usable capability. The current register labels 44 code-present, 28 partial/partial-foundation, 2 pending, 1 verified baseline and 1 verification-required. These are inventory labels, not an independently verified completion score.

## 1. Freeze the audit baseline

Record the exact main-branch commit SHA, date, Python version, dependency lock state and CI run URLs. Do not mix evidence from different commits. For every PR used as evidence, record its merged commit and verify that the relevant code is present on the frozen main commit.

The current profile evidence CLI is useful but narrower than this audit: it inventories source-to-rule links in profile manifests. It does not inspect Python semantics, prove test adequacy, or audit all 76 product capabilities. Run it as one evidence input:

```bash
open-ectd-profile-audit --output artifacts/profile-evidence-audit.json
```

For one profile:

```bash
open-ectd-profile-audit --profile FDA-ECTD-4.0 --output artifacts/fda-profile-evidence-audit.json
```

## 2. Build one canonical row per tracked capability

Use the 10 primary capability tables in `MASTER_FEATURE_REGISTER.md` as the denominator source. The tables contain 77 visible data rows; exclude the single `FDA` authority roll-up row in section 4 because it summarizes the FDA-specific rows rather than representing a separate independently usable capability. This yields 76 capability rows. Record this exclusion explicitly in the matrix so future recounts are reproducible. Do not add supporting workstream notes or individual regulatory criteria as extra product capabilities. Preserve the 76 row identities unless a documented scope change is approved.

For each row, capture these fields:

| Field | Required content |
|---|---|
| Capability ID | Stable identifier, for example CAP-001 |
| Capability name | Exact name from the master register |
| User outcome | Observable task an operator can complete |
| Authority/version/scope | eCTD version, authority, module, application type and effective-date boundary, or N/A |
| Implementation entry points | Exact modules, public functions, UI screens and CLI commands |
| Source evidence | Official source title, version, section/page, URL, retrieval date and local SHA-256 where available |
| Rule mapping | Criterion/rule IDs and exact runtime dispatch path; mark generic checks separately |
| Positive evidence | Valid input and expected result |
| Negative evidence | Invalid input and exact finding/decision expected |
| Boundary evidence | Missing, ambiguous, unsupported or incomplete inputs that must fail closed or return not-evaluable |
| End-to-end evidence | User workflow from input through evaluation, review and export/report where applicable |
| CI evidence | Main-branch commit, workflow run, job and relevant test names |
| Known limitations | Explicit exclusions, heuristics, unsupported formats and assumptions |
| Audit decision | Verified, Implemented-unverified, Partial, Pending, Blocked on source, or Not applicable |
| Next action | Smallest concrete change that closes the evidence or implementation gap |

A module path alone is not enough. Link the actual function or dispatch path and the test that exercises it.

## 3. Apply the same evidence gates to every row

A capability can be marked **Verified** only when all applicable gates pass:

1. **Scope is explicit:** supported authority/version, inputs, exclusions and effective dates are recorded.
2. **Source is authoritative and pinned:** the correct final source version is identified; artifact fingerprint is recorded when a local artifact exists. Draft or unknown sources cannot support a verified authority claim.
3. **Execution is real:** the production entry point is reachable through the intended user workflow. Dead code, dormant branches and catalogue labels do not count.
4. **Positive and negative behavior is tested:** valid cases pass; invalid cases produce the expected specific result, not merely any error.
5. **Boundary behavior is safe:** incomplete history, missing source data, ambiguous identity and unsupported cases do not silently pass.
6. **Integration is demonstrated:** the result reaches the relevant UI, report, export or downstream intelligence workflow.
7. **Reproducibility is demonstrated:** tests run on the frozen main commit and the evidence identifies the environment and fixture provenance.
8. **Limitations are visible:** no unsupported claim of complete authority validation, acceptance or equivalence is made.

If a gate is not applicable, record why. Do not silently mark it passed.

## 4. Use conservative status definitions

| Audit status | Decision rule |
|---|---|
| Verified | All applicable gates above have direct, reproducible evidence on the frozen main commit. |
| Implemented-unverified | Production code and a usable entry point exist, but one or more evidence gates are missing. |
| Partial | Only a subset of the stated workflow, criteria, authority scope or lifecycle is implemented. |
| Pending | No usable implementation exists for the stated capability. |
| Blocked on source | Required authoritative source/package is unavailable or not yet inspected. |
| Not applicable | The capability is outside the product's declared scope, with rationale approved and recorded. |

Do not use “Implemented (code present)” as a synonym for Verified. Keep the legacy register status for historical continuity, but add the audit decision as a separate field until the register can be reconciled.

## 5. Calculate two different percentages

**Code-present inventory share** remains the existing register measure:

[
\text{Code-present share} = \frac{\text{rows labelled Implemented (code present)}}{76}\times100
]

The current reported value is 44/76 = 57.9%. It is not verified completion.

**Strict verified capability completion** is:

[
\text{Verified completion} = \frac{\text{rows passing every applicable evidence gate}}{\text{in-scope capability rows}}\times100
]

Publish the numerator, denominator, excluded/not-applicable rows and evidence snapshot together. Until the row-by-row audit is complete, report this percentage as **not yet established**, not as 57.9%.

Keep criterion-level denominators separate from the 76 product-capability denominator. For example, the ICH Appendix 2 catalogue (85 rules) and FDA criterion ledger must not be added to the product capability count.

## 6. Audit order and release gates

Audit in this order so the next engineering step is selected from verified blockers rather than the most visible UI:

1. **Core validation pipeline:** profile selection, package discovery, XML parsing, schema selection, rule dispatch, findings and exports.
2. **ICH eCTD v4.0:** source-pinned v1.7 catalogue, message/schema/CV/package paths, Appendix 2 rule-by-rule execution, and history-dependent rules.
3. **FDA eCTD v4.0:** criterion-to-source-to-handler-to-fixture mapping, including effective dates and explicit separation of active versus future-effective rules.
4. **Application history and PMDA:** source verification, reviewer admission, imported baseline scope, exact snapshot matching, lifecycle projection and activity timeline.
5. **Other regional profiles:** FDA v3.2.2, EU, TGA, Health Canada and PMDA package-specific evidence. Draft sources remain clearly draft.
6. **Regulatory intelligence workspaces:** vocabulary, rule knowledge base, change comparator, rule studio, regression laboratory, remediation, impact review and portfolio traceability.
7. **Operational readiness:** offline operation, clean-machine installation, security, audit trail, performance, backup/recovery and export integrity.

A capability area is ready for the next implementation tranche when its rows have been classified, the top blockers have an evidence-backed priority, and the next task has a defined acceptance test. Do not wait for every unrelated UI or regional profile to be perfect before progressing a bounded, high-value area.

## 7. Immediate audit worklist

- [ ] Freeze and record the main commit SHA and main-branch CI runs.
- [ ] Extract all 76 capability rows from the 10 primary tables in the master register.
- [ ] Assign stable IDs and preserve the current legacy status.
- [ ] Map every row to production entry points and user-visible workflow.
- [ ] Attach source/version/effective-date evidence for authority-specific rows.
- [ ] Map each regulatory criterion to the runtime handler, not only the YAML catalogue.
- [ ] Attach positive, negative and boundary test evidence.
- [ ] Verify downstream UI/report/export integration for each user-facing capability.
- [ ] Re-run required CI on the frozen main commit and record skipped tests separately.
- [ ] Calculate strict verified completion only after all rows have a decision.
- [ ] Publish the top 10 blockers with impact, dependency, evidence gap and next action.

## 8. Current history-integration evidence update

PR #220, **Connect FDA activity projection to source-verified admitted history**, was merged to main as `69aaec00071b2fbf3f06f23f9d451129cd8b1988`. Its Python workflow and container build both passed on the PR head. The integration requires the parsed message set to exactly match the source-verified, reviewer-admitted application history before FDA activity projection proceeds.

This strengthens the application-history and activity-projection handoff. It does not establish authority-wide history completeness and does not implement FDA US-eCTD4-560 through -564. Count it as stronger evidence for the relevant existing capability rows unless the canonical 76-row audit identifies a genuinely new, independently usable product capability.

## 9. Audit output and decision record

The completed audit should produce:

- A canonical 76-row capability matrix (CSV or JSON) with stable IDs and evidence links.
- A summary by audit status, authority/version and capability domain.
- A separate criterion-level matrix for ICH Appendix 2 and FDA criteria.
- A list of source/effective-date gaps and unverified source artifacts.
- A list of untested or weakly tested handlers and end-to-end workflows.
- A prioritized blocker register with owner, dependency and acceptance criteria.
- A signed-off audit snapshot identifying the exact main commit and CI evidence.

The audit is complete when every in-scope row has a status, evidence references, known limitations and next action. It is not complete merely because the totals add to 76 or the test suite is green.
