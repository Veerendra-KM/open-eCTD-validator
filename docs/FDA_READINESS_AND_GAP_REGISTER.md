# FDA eCTD Validator: Production Readiness and Gap Register

**Assessment baseline:** 2026-12-23  
**FDA source baseline recorded in the repository:** Regional Module 1 IG 1.9, Regional CV package 1.2, Validation Criteria 1.7, Technical Conformance Guide 1.5, and the applicable FDA file-format/PDF specifications.

## Purpose and reliance statement

This register distinguishes an implemented check from a dependable FDA submission validation capability. A criterion is not production-ready merely because a Python handler exists or a profile reports it as executable.

**Current conclusion: the FDA profile is not yet suitable as the sole validator or as the basis for an unreviewed regulatory submission decision.** It is useful as an offline, evidence-producing pre-validation aid for the explicitly scoped checks below. It must be paired with current FDA source review, the sponsor's submission procedures, human review, and the FDA's own submission gateway/validation feedback.

No software can guarantee FDA acceptance. The project may claim only the exact checks, versions, fixtures, and runtime paths that have been verified.

## Readiness gates

A rule may be promoted to *verified for scoped use* only when all applicable gates pass:

1. **Source control:** exact FDA source document, version, effective date, section/page, source hash, and applicable controlled-vocabulary package are recorded.
2. **Semantics:** the implementation follows the FDA requirement, including scope, cardinality, grouped submissions, lifecycle, severity, and exceptions.
3. **Data completeness:** every required message and prior activity is admitted; incomplete, ambiguous, inaccessible, or untrusted history returns `not_evaluable`, never a pass.
4. **Execution integration:** the rule is invoked through the selected FDA profile and the production validation entry point, not only by a unit test calling a helper.
5. **Evidence:** positive, negative, boundary, malformed, grouped, and adversarial fixtures are present. Expected results are independently reviewed against the source.
6. **Regression:** full CI passes on the exact commit; official packages are tested from pinned local artifacts.
7. **Operational controls:** reports expose rule ID, severity, source version, execution status, evidence, limitations, and skipped/not-evaluable reasons. Logs and results are reproducible.
8. **Release governance:** changes to FDA sources, controlled vocabularies, rule code, and fixtures are versioned and impact-assessed.

## FDA-specific criteria status

The detailed criterion-by-criterion source inventory remains in [FDA eCTD v4.0 Validation Coverage](FDA_ECTD_V4_0_VALIDATION_COVERAGE.md). The following are the critical readiness boundaries:

| Area | Current repository position | Remaining work before reliance |
|---|---|---|
| Message/schema | ICH v1.7 schema-package validation foundation exists and is wired into v4 profile paths | Prove FDA regional constraints separately; validate the exact supported schema package and every message in representative applications |
| FDA Regional Module 1 | Partial individual pre-checks exist | Translate and implement remaining FDA IG 1.9 requirements and prove package-level behavior |
| FDA controlled vocabularies | FDA CV v1.2 package-level integration tests exist; selected mappings are implemented | Complete field-to-code-list mapping and exact-version semantic checks for every applicable field; reject stale/ambiguous package inputs |
| FDA Technical Conformance Guide | Selected criteria are implemented | Complete criterion-to-source traceability and implement remaining applicable TCG checks |
| FDA submission/activity history | Parser preserves ordered Submission elements and all identifier items; a fail-closed operator-attested manifest admission foundation checks exact local message inventory and SHA-256 integrity (see [FDA History Admission Manifest](FDA_HISTORY_ADMISSION_MANIFEST.md)) | Bind admission to the 560/561 public validation path; authenticate/reconcile provenance and completeness against controlled transmission evidence; add grouped and legacy-open activity end-to-end tests |
| US-eCTD4-560 / 561 | Handlers and profile dispatch exist; effective-date gate is merged; both rules become eligible on 2027-01-16 | Integrate fail-closed complete-history admission into the actual handler pipeline, including grouped and legacy-open activity cases; test through the public validation entry point |
| US-eCTD4-562 / 563 | Not implemented | Implement activity-start uniqueness, consistent identifiers across activity sequences, and v3.2.2-to-v4 continuation semantics using complete admitted history |
| US-eCTD4-564 | Not implemented as an FDA criterion | Implement grouped-application sender-defined keyword display-name history with exact code/codeSystem identity and complete lifecycle scope |
| FDA application forms | Several form-related criteria remain unimplemented | Build a maintained, versioned form catalogue and reliable form-content/identity checks; do not infer form identity from filenames alone |
| Study data and datasets | Criteria 516-519 and 554-555 remain unimplemented | Add robust XPT parsing, study-to-TS/ADSL/DM/define.xml association, active lifecycle resolution, and source-derived fixtures |
| Promotional submissions | Criteria 520-523 remain unimplemented | Implement 2253, labeling, issue-date and format checks with the correct Module 1 and lifecycle context |
| Package structure and file types | Selected checks 527/528 exist | Complete path, placement, file association, package completeness, and content-signature validation where required |
| PDF quality | 529/530/531 exist as scoped pre-checks | Implement and verify 532-553: version, Fast Web View, opening settings, encryption/password, annotations, text/image-only, bookmarks, hyperlinks, actions, destinations and relative-link behavior |
| Reporting and QMS | General findings and history/reporting foundations exist | Provide auditable FDA-specific reports, traceability, reviewer disposition, before/after comparison, export, and reproducible run manifests |

## 2027-effective activity criteria

FDA Validation Criteria v1.7 sets 2027-01-16 for US-eCTD4-560 through -564. The effective-date gate is now in the shared profile engine and is tested for the 560/561 rules. Eligibility does not establish complete implementation.

The parser and activity projection are useful foundations, but local discovery can establish only that a selected local dossier is internally contiguous. It cannot independently prove that the folder contains every sequence transmitted to FDA. The validator must require a separately recorded completeness attestation or a trusted, auditable admission source before making history-wide claims. Missing or ambiguous history must produce `not_evaluable`.

## Minimum FDA release acceptance suite

A release candidate should not be called FDA-ready until CI includes, at minimum:

- Official FDA Regional CV v1.2 package integration, with package hashes and all supported code-list mappings.
- FDA Regional IG 1.9 and ICH IG 1.7 schema/message fixtures, including malformed and namespace/identifier edge cases.
- Every implemented FDA criterion exercised through the selected FDA profile and the public validation entry point.
- Full application histories with sequence gaps, duplicate sequences, missing prior messages, duplicate message IDs, conflicting application identities, grouped submissions, and unreadable/changed source XML.
- New regulatory activities, continuing activities, and activities opened under v3.2.2 then continued under v4.0.
- Criteria 560-564 boundary fixtures, including the 2027-01-15 / 2027-01-16 effective-date boundary.
- PDF fixtures for corrupt, encrypted, image-only, embedded/unembedded fonts, broken and external links, malformed bookmarks, annotations, and unsupported actions.
- Dataset fixtures for XPT validity, study identifiers, define.xml relationships, and active/inactive lifecycle states.
- Deterministic reports containing source/version manifest, rule execution ledger, input inventory, file hashes, findings, not-evaluable reasons, and tool build identifier.
- A clean offline installation test on supported Windows environments with no network dependency.

## Reliance tiers

| Tier | Meaning | Allowed claim |
|---|---|---|
| Research / development | Rule or feature is being built or source-reconciled | Do not rely on output for submission readiness |
| Scoped pre-check | Exact behavior has tests and is wired through the profile, but coverage or history assurance is limited | Use as an additional quality-control signal; reviewer must inspect limitations |
| Verified scoped capability | All relevant readiness gates pass for a precisely defined criterion, source version, package type, and input assumptions | May rely on that named check within its documented scope, not on overall FDA compliance |
| Release-qualified FDA support | Full required FDA criteria and technical/regional requirements have evidence, regression, operational controls, and independent review | May be used as a controlled validation component under the sponsor's quality system; FDA acceptance is still not guaranteed |

## Immediate implementation order

1. History admission now gates 560/561/563 in the FDA profile path and can be supplied from the desktop app or CLI; grouped and legacy-open activity end-to-end tests remain.
2. Implement 562/563 on the admitted activity model, including legacy v3.2.2 continuation.
3. Implement 564 over grouped-application history.
4. Close high-impact FDA regional, application-form, study-data, and promotional-submission criteria.
5. Complete PDF criteria 532-553 with purpose-built fixtures.
6. Finish the FDA CV field map and TCG/Regional IG traceability audit.
7. Add the release manifest, signed-off source baseline, deterministic run report, offline Windows qualification, and independent reviewer checklist.

This is a staged engineering programme. It is not a declaration that the repository currently meets the release-qualified tier.
