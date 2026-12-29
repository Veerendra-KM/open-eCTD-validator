# Master Feature Register

**Repository:** [open-ectd-validator](https://github.com/Veerendra-KM/open-ectd-validator)  
**Branch reviewed:** `main`  
**Review snapshot:** 2026-12-29  
**Implementation base:** main including PR #94 merge (`9854292f180e6b7fd92e87848eecf9026006c82b`)

This register is the project-level index of capabilities, implementation boundaries and remaining work. It is an engineering inventory, not a regulatory compliance declaration. A module or UI screen existing in the repository does not by itself prove that its workflow is complete, that every rule is implemented, or that an authority would accept the result.


- **ICH Appendix 2 evaluator audit:** [docs/ICH_V4_APPENDIX2_EVALUATOR_AUDIT.md](ICH_V4_APPENDIX2_EVALUATOR_AUDIT.md) records the evaluator audit and the implemented separation of eCTD4-043 through eCTD4-046. eCTD4-044 now checks the non-empty `document.id@root` value with dedicated regression coverage.

## Latest checksum regression evidence (2026-12-18)

PR #18, [strengthen eCTD v4 document checksum verification](https://github.com/Veerendra-KM/open-eCTD-validator/pull/18), was squash-merged to main as `a28233ab3dc6b54433864c5db99efc13a4e0bbd1`. Its pre-merge CI run [#50294264237](https://github.com/Veerendra-KM/open-eCTD-validator/actions/runs/50294264237) completed successfully: **639 passed, 1 skipped, 0 failed**. The run executed a positive byte-level document SHA-256 match test and a negative non-SHA256 algorithm test; both passed. Existing package checksum fixtures were corrected to use actual newline delimiters.

A separate post-merge main-branch run [#50294706222](https://github.com/Veerendra-KM/open-eCTD-validator/actions/runs/50294706222) was triggered for the merge commit and was still running at this documentation snapshot. The post-merge main-branch run also completed successfully: **639 passed, 1 skipped, 0 failed**. The run confirms the merged revision passed the same full CI suite. This is regression-test strengthening, not a new product capability and not proof of full eCTD v4.0 conformance.


## Latest merged implementation and CI evidence (2026-12-18)

- **PR #21, structured PDF table comparison:** squash-merged as `3ddd81b6bf3b63f12fd10de96f5fe419d06249ea`. The implementation matches extracted tables across page insertions/reflow by normalized header and document-order occurrence, with a page/index fallback for headerless tables. Results include original/replacement page, `page_shifted` and `match_basis`; `tables_page_shifted` is summarized. Header identity remains heuristic and is not semantic/regulatory table identity. Pre-merge CI [#50296679931](https://github.com/Veerendra-KM/open-eCTD-validator/actions/runs/50296679931) and post-merge main CI [#50297411841](https://github.com/Veerendra-KM/open-eCTD-validator/actions/runs/50297411841) completed with **645 passed, 1 skipped, 0 failed**.
- **PR #22, ICH keyword-definition conflict handling:** squash-merged as `96561637e4c9ce0712e46a8fe590bdaadfc61ab6`. Sender-defined code/code-system pairs resolve to a Keyword Type only when all definitions agree on exactly one type; conflicting pairs remain unresolved rather than being overwritten by XML order. Regression tests cover required-type and uniqueness false-classification risks. This does not automatically adjudicate a conflict as an ICH violation or expand regional vocabulary coverage. Pre-merge CI [#50296766672](https://github.com/Veerendra-KM/open-eCTD-validator/actions/runs/50296766672) and post-merge main CI [#50297347941](https://github.com/Veerendra-KM/open-eCTD-validator/actions/runs/50297347941) each completed with **643 passed, 1 skipped, 0 failed**.
- Both post-merge runs executed the official FDA CV v1.2 and ICH CV v1.0.3 package integration tests successfully. The single skipped test is not counted as a pass. These merges strengthen document intelligence and conservative ICH ambiguity handling; neither changes the strict fully implemented capability count of **23/67 (34.3%)**.

## Latest product-capability completion evidence (PR #26)

PR #26 adds a visible per-rule execution ledger to desktop results and exports profile execution rows to CSV, including zero-finding, skipped and not-evaluable rules. Its end-to-end test selects the exact FDA eCTD 4.0 profile, loads the checked-in official FDA CV v1.2 ZIP, evaluates an intentionally disallowed compatibility pair, and verifies the finding plus execution evidence in desktop output and JSON/HTML/CSV exports.

CI [#50300965522](https://github.com/Veerendra-KM/open-eCTD-validator/actions/runs/50300965522) passed: **650 passed, 1 skipped, 0 failed**. The PR-branch strict capability count is **24/67 (35.8%)**, up from 23/67. PR #26 is now merged to main as `58ebb7f1543bd9d93dbeda20e68871b61740d2c1`; post-merge main CI [#50301665539](https://github.com/Veerendra-KM/open-eCTD-validator/actions/runs/50301665539) passed with **660 passed, 1 skipped, 0 failed**. The capability is limited to US-eCTD4-502; no broader FDA regional validation claim is made.

## Latest FDA criterion implementation (PR #27)

PR #27 is merged to main as `e73327d6a1e853b7feb434bec45dfcd7d222c699`. It implements US-eCTD4-510 as an independent FDA eCTD v4.0 pre-check, validating every direct Submission application's `application.id.item@extension` against exactly six ASCII digits. The first PR CI run exposed a whitespace edge case; post-merge main workflow [#50303263292](https://github.com/Veerendra-KM/open-eCTD-validator/actions/runs/50303263292) passed with **672 passed, 1 skipped, 0 failed**, including the whitespace rejection test. The wider FDA regional profile remains Partial.

## Latest FDA criterion implementation (PR #28)

PR #28 is merged to main as `ebf2148183545e41a6379e58ea040fdf615c3b0c`. It implements US-eCTD4-513 as an independent Warning-level pre-check for a missing or blank applicant sponsoring-organization company name. The post-merge main workflow [#50304104039](https://github.com/Veerendra-KM/open-eCTD-validator/actions/runs/50304104039) passed with **680 passed, 1 skipped, 0 failed**. Strict capability count at the PR #28 snapshot was **26/69 (37.7%)**. The wider FDA regional profile remains Partial.


## Latest PMDA study-data implementation (2026-12-22)

PR #90, **Implement PMDA electronic study-data checklist checks 143 144 147 and 148**, was squash-merged to main as
`f8d3e8febc2ba566679e2678978f330403e2ed29`. Its pre-merge GitHub Actions
run [#51016997029](https://github.com/Veerendra-KM/open-eCTD-validator/actions/runs/51016997029)
passed **936 tests, 1 skipped, 0 failed**. A separate post-merge main-branch
run was not present at the time of this review.

The merged scope adds independent pre-checks for:
- JP-eCTD4-143: required JP Study Data Category and JP Analysis Type keyword
  types on electronic-study-data Contexts of Use for declared eCTD types a/b.
- JP-eCTD4-144: prohibits the specified study-data keyword types on
  non-electronic-study-data Contexts of Use for declared types a/c.
- JP-eCTD4-147: requires Document/text/description@value for non-jp_non_cp
  JP Analysis Type values for declared types a/b. Unresolved and duplicate
  Document references are reported as not_evaluable.
- JP-eCTD4-148: requires JP Terminology(Tabulation) for the specified SDTM
  directory scopes for declared types a/b.

Regression fixtures cover type-c exclusion for -143/-147/-148, unresolved
and duplicate Document identifiers, and near-miss directory names. This is
scoped pre-check coverage, not full PMDA checklist implementation, PMDA
tool/server parity or authority qualification. The master strict capability
percentage has not been incremented by counting individual criterion checks
as separate project capabilities; the capability register requires a fresh
row-by-row audit before a new percentage can be stated.


## Status vocabulary

| Status | Meaning |
|---|---|
| Implemented (code present) | A corresponding module, UI or profile exists. This does not imply exhaustive coverage. |
| Partial | Some workflow or rule families are implemented, with documented limitations. |
| Pending | The capability is not yet implemented to the required scope. |
| Blocked on source evidence | Work depends on inspecting an authoritative package or source artifact not yet verified. |
| Verification required | Code and/or tests exist, but the relevant end-to-end or official-source verification has not been demonstrated. |

## Executive status

### Current feature-inventory audit (2026-12-29)

A direct recount of the **10 primary capability tables** in this register finds **76 tracked product capabilities**. The newest separately tracked capability is FDA US-eCTD4-525 package-format recognition, merged in PR #201 as `57e448e22e78721774bf7d41d00269056d850f0b`. PR-head Python CI and container build passed; post-merge main workflows were still running at this review snapshot. Historical diagnostic recurrence intelligence was delivered earlier by PR #156 and its post-merge CI passed **1,093 tests, 1 skipped, 0 failed**.

| Status group | Capabilities | Share |
|---|---:|---:|
| Implemented (code present) | 44 | 57.9% |
| Partial or partial-foundation labels | 28 | 36.8% |
| Pending labels | 2 | 2.6% |
| Verified (CI baseline) | 1 | 1.3% |
| Verification required | 1 | 1.3% |
| **Total** | **76** | **100%** |

**Current code-present share: 44/76 (57.9%).** This is a register-label measure, not a strict verified-completion percentage. The label "Implemented (code present)" means that a corresponding independently usable module, UI or profile exists; it does not prove every workflow, criterion, authority package or end-to-end path is complete. The separate historical evidence sections later in this document are supporting workstream records and are not added again to the 76-capability denominator.

**Strict verified completion: not yet assigned.** A green PR-head CI establishes regression status for that pull request, but does not independently verify each of the 76 capability rows. PR #201's pre-merge Python and container checks passed; post-merge main workflows were still in progress at the time of this review. A defensible strict percentage requires a row-by-row evidence mapping to implementation, targeted tests, merged main commit and applicable main-branch CI. A defensible strict percentage requires a row-by-row evidence mapping to implementation, targeted tests, merged main commit and applicable main-branch CI. Until that audit is complete, do not present 57.9% as verified completion.

The ICH eCTD v4.0 Appendix 2 catalogue has a separate 85-rule measure: **58/85 implemented (68.2%)**, **10/85 partial (11.8%)**, and **17/85 conditional on history, regional data, schema package or submission root (20.0%)**, counted from `v4_ich_appendix2_rules.yaml` on 2026-12-24. Conditional rules are not counted as fully implemented. Regional validation remains separately incomplete.

The latest PR #7 merge added a scoped FDA US-eCTD4-505 suspension correction. Its associated run #1034 had not completed the unit-test step at the latest recorded check; do not treat merge state as CI verification.


- The repository contains a working desktop application, a profile-driven validation path, eCTD v3.2.2 structural/lifecycle checks, selected eCTD v4.0 checks, reporting, review workflows, analytics and regulatory change-management workspaces.
- The v4.0 engine is an incremental framework. It is **not** complete ICH or regional validation.
- FDA-specific v4.0 coverage is narrow and explicitly tracked criterion by criterion. The coverage document is the authoritative status ledger for that scope.
- EU v4.0 controlled-vocabulary workbook work is documented, but the supplied EU Implementation Guide v1.3 is explicitly draft. Do not treat draft-derived checks as final authority requirements.
- PMDA package metadata is inventoried. The actual package binaries, workbook layouts, OID mappings and domestic checklist rules still require package-level inspection. No PMDA criterion should be represented as implemented based only on the public index.
- Health Canada currently has a v3.2.2 profile, not a verified v4.0 regional package implementation.
- Latest verified main-branch baseline: [run #50290643718](https://github.com/Veerendra-KM/open-ectd-validator/actions/runs/50290643718), main commit `9932482f4cc00beea2ed06b5582d0041979f090c`: **636 passed, 2 skipped, 0 failed** (Python 3.11). This includes PR #12's bounded legacy Leaf Reference bridge and the PR #14 CI integration of the checked-in official FDA CV v1.2 package. The official FDA application integration test passed in [run #50290270021](https://github.com/Veerendra-KM/open-ectd-validator/actions/runs/50290270021); the two remaining skips are optional official ICH package tests whose external packages were not configured. Skipped tests are not passes. This evidence does not establish complete regulatory validation.

## Feature inventory

### Profile registry foundation

The exact-ID registry in `src/open_ectd_validator/profile_registry.py` discovers versioned authority manifests, rejects duplicate profile IDs, resolves profiles without fuzzy authority/version guessing, reports declared rule-status counts while separating generic checks from regulatory criteria, and dispatches the selected profile through the shared rule engine. Source records now support explicit release lifecycle state, publication/effective/retrieval dates, and optional artifact filename/SHA-256 provenance. Missing lifecycle status remains `unknown`; draft EU and TGA sources are explicitly marked `draft`. These controls do not prove source freshness, criterion completeness or regulatory acceptance. The [Regulatory Profile Registry and Support Matrix](REGULATORY_PROFILE_REGISTRY.md) records the eight current manifests and their evidence boundaries.


### 1. Desktop application and package inspection

| Capability | Status | Scope / remaining work |
|---|---|---|
| Exact-ID authority/version profile registry | Implemented (code present) | Discovers eight versioned manifests, rejects duplicate IDs, resolves exact IDs, exposes exact authority/version matching, reports generic versus regulatory rule status counts, dispatches an exact profile into the shared rule engine, and supplies the desktop profile selector. Source-package verification and criterion completeness remain separate gates. |
| PySide6 desktop application and workspaces | Implemented (code present) | Continue usability, packaging and end-to-end workflow verification. |
| Select and inventory submission folders/files | Implemented (code present) | Preserve read-only handling of source submission packages. |
| XML discovery and malformed/unreadable XML diagnostics | Implemented (code present) | Broaden parser edge-case and large-package tests. |
| Optional local XSD validation | Implemented (code present) | Correctness depends on operator selecting the authoritative, version-matched schema and companions. |
| Self-contained offline operating model | Partial | Verify all workflows, exports and dependencies remain offline; add clean-machine tests. |

### 2. eCTD v3.2.2

| Capability | Status | Scope / remaining work |
|---|---|---|
| Generic structural checks for index.xml, leaves, xlink references and titles | Partial | Independent pre-checks only; not full ICH v3.2.2 technical validation. |
| Lifecycle operation checks (New, Replace, Append, Delete) | Partial | Selected operation and modified-file checks are implemented; broaden against authoritative lifecycle cases. |
| Cross-sequence history and modified-file resolution | Partial | Improve complex lineage, ambiguous references and multi-sequence regression evidence. |
| Local ICH DTD validation | Implemented (code present) | Opt-in and operator-supplied. Verify DTD plus companion modules and provenance. |
| FDA v3.2.2 regional profile / package manifest | Partial | Expand criterion-specific rules and actual-package fixtures. |
| EU v3.2.2 regional profile / local DTD pre-check | Partial | Verify complete regional DTD package behavior and broaden Module 1 criteria. |
| Australia/TGA v3.2.2 profile | Partial | Expand official rule coverage and source-backed regression fixtures. |
| Health Canada v3.2.2 profile | Partial | Profile exists; implement and verify complete applicable regional rule set. |

### 3. eCTD v4.0 harmonized engine

| Capability | Status | Scope / remaining work |
|---|---|---|
| v4 message parsing and model | Implemented (code present) | Expand edge cases and full official message-schema validation. |
| v4 package and path checks | Partial | Selected checks exist; complete criteria only with exact rule handlers and fixtures. |
| ICH v1.7 Appendix 2 catalogue | Partial | See the detailed [Appendix 2 coverage ledger](ICH_V4_0_V1_7_APPENDIX_2_COVERAGE.md). Catalogue status is not proof of execution against real submissions. |
| ICH v4 controlled-vocabulary package ingestion | Partial | Continue source-version, package-integrity, vocabulary completeness and runtime enforcement verification. |
| ICH v4 OID registry | Partial | Registry loader and conflict checks exist; checked-in entries are a small provenance-backed subset, not a complete OID catalogue. |
| ICH v4 sequence/lifecycle semantics | Partial | Expand history-aware checks, cross-sequence fixtures and rule-by-rule evidence. |
| v4 workbench / message UI | Implemented (code present) | Schema-gated message analysis, application-history review, explicit JSONL export, bounded dossier discovery and saved-store comparison are present; verify full operator workflows and real dossier layouts. |
| v4 application-history snapshot contract and local JSONL store | Implemented (code present) | Provides versioned application-scoped snapshots, source/normalized SHA-256 fingerprints, append-only JSONL persistence, integrity checks, duplicate/conflict detection and batch append. It is a local store, not a multi-process transaction service; stored records do not enter evaluator input without the separate admission workflow. |
| Bounded v4 dossier discovery and snapshot reconciliation | Implemented (code present) | Securely discovers candidate XML files containing exactly one Submission Unit, excludes symlinks, enforces a scan limit, and compares discovered and stored snapshots with explicit match/discovered-only/stored-only/conflict outcomes. Candidates still require selected-schema validation; bounded discovery cannot prove complete dossier history, and conflicts require separate reviewer decisions. |
| v4 reviewer-controlled history conflict decision records | Implemented (code present) | Supports identity-bound reviewer decisions with mandatory rationale, source/normalized fingerprints, append-only hash-chained JSONL records, stale-head checks and tamper detection. Decisions do not mutate snapshots or independently authorize evaluator input; the log is not a digital signature, trusted timestamp or multi-process transaction system. |

**FDA PDF coverage update (2026-12-24):** PR #159 adds a partial US-eCTD4-536 annotation detector. FDA permits annotations in Module 1 sections 1.14/1.15 and Annotated Case Report Forms, so annotated PDFs remain not_evaluable until package placement can be resolved. Post-merge main CI [#51592479558](https://github.com/Veerendra-KM/open-eCTD-validator/actions/runs/51592479558) passed 1,096 tests with 1 skipped. The check detects PDF page annotation entries only; it does not classify annotation subtypes or exceptions. The product-level register remains 75 tracked capabilities; this extends the existing FDA profile capability rather than adding a new top-level capability.

### 4. Regional eCTD v4.0 profiles

| Authority / region | Status | Scope / remaining work |
|---|---|---|
| FDA | Partial | See [FDA v4.0 coverage](FDA_ECTD_V4_0_VALIDATION_COVERAGE.md). Scoped independent pre-checks include US-eCTD4-501, -502, -503, -504, -505, -510, -513, -514, -515, -524, -525, -527 through -553 where listed, -554, -555, -558, -559, -560, -561 and -563; each has criterion-specific boundaries and does not establish complete FDA regional validation. Most FDA-specific criteria remain pending or partial. |
| FDA US-eCTD4-525 package-format recognition | Implemented (code present) | Recognizes sequence-local eCTD v3.2.2 `index.xml` and v4.0 `submissionunit.xml` backbone shapes; emits the High Error only when no candidate backbone exists and returns not-evaluable for malformed, symlinked or ambiguous candidates. Format recognition only, not DTD/XSD, regional or package-completeness validation. PR #201 merged as `57e448e22e78721774bf7d41d00269056d850f0b`; PR-head Python and container CI passed; post-merge main verification was running at the 2026-12-29 snapshot. |
| FDA US-eCTD4-510 application number format pre-check | Implemented (code present) | Checks every Submission application's `application.id.item@extension` for exactly six ASCII digits; invalid values produce High Error findings, and missing/ambiguous identifiers remain not evaluable. This is criterion-specific only, not complete FDA regional validation. |
| FDA US-eCTD4-513 applicant company-name pre-check | Implemented (code present) | Checks each Submission application's `applicant.sponsoringOrganization.name.part@value`; missing or blank values produce FDA Warning findings. Ambiguous structures remain not evaluable. Does not verify legal-entity identity or form consistency. |
| FDA US-eCTD4-514 application-reference prefix pre-check | Implemented (code present) | Checks each `applicationReference.id@extension` against the finite FDA IG v1.9 prefix list (NDA, ANDA, BLA, IND, MF, EUA, IDE, PMA, 510K), case-sensitively, followed by exactly six ASCII digits. Zero references are allowed; malformed values produce Warning findings. Does not validate existence of the referenced application or Center OID/prefix compatibility. |
| FDA US-eCTD4-515 Contact Party email length pre-check | Implemented (code present) | Checks each `mailto:` telecom item under Submission Contact Party contactPerson; email address text after the URI scheme is limited to 64 characters. Longer values produce FDA Warning findings. Phone/fax items are excluded; syntax, deliverability and contact-role completeness are not validated. |
| FDA US-eCTD4-536 PDF annotation detector | Partial | Detects annotation entries, but returns `not_evaluable` because the evaluator cannot yet resolve FDA's permitted placements in Module 1 sections 1.14/1.15 and Annotated Case Report Forms. No false-positive Warning is emitted until placement context is available. Source: FDA Validation Criteria v1.7, page 63. |
| FDA US-eCTD4-524 initial regulatory activity Contact Party pre-check | Implemented (code present) | Checks initial sequence 1 Submissions whose FDA Submission Type is `us_submission_type_1`; warns when no `callBackContact/contactParty` is present. Any Contact Party type satisfies this presence check, matching the criterion corrective action. Does not validate contact vocabulary, details or role suitability. |
| FDA US-eCTD4-559 Contact Party type immutability pre-check | Implemented (code present) | Compares each Contact Party `code/codeSystem` across supplied sequence history by FDA application identity and stable `contactParty.id@root`. A changed type with the same identifier produces a Warning; new IDs for new roles are allowed. Local history completeness remains an operator responsibility. |
| EU | Partial / verification required | Workbook mapping work is documented in [EU CV workbook implementation](EU_CV_V4_WORKBOOK_IMPLEMENTATION.md). Regional IG v1.3 is a draft baseline; final requirements and complete M1 checks remain outstanding. |
| Japan PMDA | Partial | Official v1.6.0.5 package archive, hashes, workbook/Genericode/OID mappings and checklist evidence are inventoried. Scoped independent pre-checks JP-eCTD4-143/-144/-145/-146/-147/-148/-149/-150 are merged and run through the PMDA CV pipeline. Criterion 151 and the remaining checklist/manual rules, complete history semantics and authority parity remain outstanding. |
| Australia/TGA | Partial | Profile exists. Complete M1 rule coverage and validation against current authoritative package evidence remain outstanding. |
| Health Canada | Pending for v4.0 | Repository currently contains a Health Canada v3.2.2 profile; do not infer a v4.0 profile or allow-list. |

### 5. Vocabulary, code lists and OID intelligence

| Capability | Status | Scope / remaining work |
|---|---|---|
| Genericode import foundation | Implemented (code present) | Extend with real authority package fixtures and complete code-set mapping. |
| ICH CV package manifest and field mappings | Partial | Verify all package members, versions, OIDs and active/inactive semantics. |
| EU controlled-vocabulary workbook mapping | Partial | Validate every relevant worksheet, row, field mapping and runtime enforcement against the source workbook. |
| FDA regional CV v1.2 loader / US-eCTD4-502 pre-check | Implemented (code present) | Loads the checked-in official FDA CV v1.2 package, applies the seven CL13 unit types and eleven Submission Type compatibility mappings, executes US-eCTD4-502 for FDA CL13 messages, and preserves executed/skipped/not-evaluable outcomes in desktop results plus HTML, JSON and CSV exports. End-to-end desktop and export evidence uses the official ZIP. Scope is US-eCTD4-502 only, not complete FDA regional validation. PR #26 CI [#50300965522](https://github.com/Veerendra-KM/open-eCTD-validator/actions/runs/50300965522): 650 passed, 1 skipped. |
| OID registry loading and conflict detection | Implemented (code present) | Populate complete source-backed authority registries and validate them against official packages. |
| Vocabulary release comparison and reviewer decisions | Implemented (code present) | Added/removed/label/status changes, OID changes, JSON/CSV export and rationale-backed review decisions are present. Integrate with package ingestion and downstream impact workflows. |
| Vocabulary impact analysis across rules, submissions and portfolios | Pending / partial foundation | Build dependency graph and impact propagation only after authoritative vocabulary inventories and mappings are complete. |

### 6. Document Content Intelligence

| Capability | Status | Scope / remaining work |
|---|---|---|
| Text-layer PDF extraction and metadata analysis | Implemented (code present) | Extracts embedded text page by page, records extraction/no-text/error states, captures PDF metadata and source SHA-256, and distinguishes encrypted or textless files from unchanged content. OCR/scanned-PDF extraction and broad office-format support are not included. |
| Text-layer PDF comparison and change-evidence extraction | Implemented (code present) | Compares local PDF text/line changes, page-level changes, headings and metadata; supports optional structured table extraction/cell comparison and links comparisons to lifecycle/audit evidence. Page alignment is ordinal, table extraction is heuristic/optional, and OCR, visual pixel diff and regulatory interpretation are not provided. |
| Table extraction and structured comparison | Partial | Optional extracted-table comparison now matches normalized headers across page shifts using document-order occurrence, preserves page/index fallback for headerless tables, and reports original/replacement pages, page-shift status and matching basis. PDF table boundaries and header identity remain heuristic; repeated headers are paired by order. OCR, visual comparison, semantic table identity and complete reconstruction remain pending. Regression tests passed in PR #21 and main CI run #50297411841. |
| Page-by-page visual change review | Pending / partial | Provide reliable page alignment and reviewer-facing before/after evidence. |
| Candidate document-change to regulatory-impact review linkage | Implemented (code present) | Maps comparison evidence to candidate CTD modules/sections, correlates findings by exact path or shared module and knowledge-base relationships, and routes candidate assessments into the reviewer impact workspace. Mapping is lexical/path-based and does not establish causality, legal applicability or regulatory impact. |

### 7. Regulatory knowledge and rule engineering

| Capability | Status | Scope / remaining work |
|---|---|---|
| Regulatory knowledge-base data and query layer | Implemented (code present) | Expand source citations, effective dates, versioning and provenance for each entry. |
| Knowledge explorer UI | Implemented (code present) | Improve source navigation and change history. |
| Rule engine and rule studio | Implemented (code present) | Complete executable rule lifecycle, authority-specific applicability and evidence traceability. |
| Implementation planning workspace | Implemented (code present) | Validate planning outputs against real rule dependencies and project status. |
| Manual source-linked regulatory change intake and effective-date assessment | Implemented (code present) | Provides a local-first change register with authority/source identity, versions, publication/effective-date fields, source-linked rule/profile impact candidates, reviewer status changes and rationale history. It is a manual watchlist, not an automatic regulator-site monitor; effective dates and applicability require human confirmation. |
| Automated rule regression lab | Partial | Expand authority-derived positive/negative fixtures and reproducible baselines. |

### 8. Change management, impact review and traceability

| Capability | Status | Scope / remaining work |
|---|---|---|
| Evidence-backed specification comparison and candidate semantic classification | Implemented (code present) | Compares local specification versions with file fingerprints, deterministic evidence excerpts, candidate rule IDs and heuristic categories for dates, controlled vocabulary, lifecycle, validation criteria and normative text changes. Classification remains a human-review candidate and does not determine legal meaning or regulatory impact. |
| Reviewer impact decisions and rationale | Implemented (code present) | Complete assignment, evidence attachment, audit history and lifecycle integration. |
| Candidate regulatory-change portfolio impact analysis | Implemented (code present) | Aggregates candidate rule impacts across registered projects, products, applications and authorities, and can compare candidate rules with imported historical validation snapshots. Results depend on user-maintained metadata and known rule relationships; they are shortlists, not proof of applicability or impact. |
| Regulatory traceability | Partial | Link source requirement → rule → finding → document/sequence → review decision → release evidence. |
| Reviewer-managed change-to-submission traceability | Implemented (code present) | Records explicit source-change links to project/product/application, document/version, sequence/lifecycle operation, impact-review IDs, reviewer applicability decisions, implementation status and supporting evidence fingerprints, with audit events and HTML export. Links are user-entered records in a local registry, not proof of legal applicability, deployment or regulator acceptance. |

### 9. Sequence history, reporting and quality management

| Capability | Status | Scope / remaining work |
|---|---|---|
| Sequence history reconstruction | Partial | Expand lineage and lifecycle edge cases using realistic multi-sequence packages. |
| Finding reports (HTML, CSV, JSON) | Implemented (code present) | Verify consistency, large exports and stable schemas. |
| Diagnostic coverage analytics and deterministic JSON export | Implemented (code present) | Separates diagnostic catalogue coverage, regulatory-rule implementation states and observed issue-record enrichment; aggregates authority, eCTD version, severity, category, status and unmapped codes. Metrics are not compliance or criterion pass rates. PR #148 CI #51422590953 and post-merge main CI #51423848246 passed. HTML/CSV report integration is being verified separately in PR #150. |
| Diagnostic fingerprints and duplicate summaries | Implemented (code present) | Fingerprints are grouping aids, not root-cause determinations. |
| Reviewer statuses, comments and resolution sidecar | Implemented (code present) | Add robust migration, concurrency, audit and recovery tests. |
| Before/after report comparison | Implemented (code present) | “Not reproduced” must not be treated as proof of correction or regulatory acceptance. |
| Historical diagnostic recurrence intelligence | Implemented (code present) | Aggregates exact matched diagnostic codes and exact unmapped requested codes across saved reports; reports occurrence/run counts and first/last observed timestamps in the desktop Run history insights workspace. Unmapped codes are coverage gaps, not diagnostic definitions; recurrence does not prove common root cause or persistence. PR #156 merged as `a1b157c9c6072eb51f138a3a3dc311f5edd823ed`; PR-head CI #51589098369 and post-merge main CI #51589661430 passed (1,093 passed, 1 skipped, 0 failed). |
| Module/sequence analytics and heatmaps | Implemented (code present) | Diagnostic workload metrics only, not compliance or quality certification. |
| Reviewer workload/performance analytics | Implemented (code present) | Descriptive metrics only; improve governance and interpretation. |
| Management HTML/CSV exports | Implemented (code present) | Expand export regression and large-data tests. |
| Transparent submission quality score | Implemented (code present) | The dashboard calculates a configurable, clamped operational indicator from finding severity and reviewer status, exposes editable weights in the Visual Analytics workspace, and displays the formula and explicit non-compliance disclaimer. It is not a regulatory compliance score, validation pass/fail, or authority acceptance prediction. Unit coverage exists in `tests/test_dashboard.py`; retain this strict interpretation. |

### 10. Release, deployment and operational readiness

| Capability | Status | Scope / remaining work |
|---|---|---|
| Automated test suite / GitHub Actions | Verified (CI baseline) | PR-head run 49745571861 on `520047b9f2e8e86df74d029cc28bef8af2186cec`: 443 passed, 3 skipped, 0 failed. Re-run after subsequent code changes. |
| Official-package integration testing | Verification required | Ensure real official packages are executed, not only synthetic fixtures. |
| Windows installer and clean-machine installation | Pending | Build, sign if applicable, test upgrades and offline installation. |
| Offline dependency and update strategy | Pending / partial | Verify no hidden network dependency and document controlled updates. |
| Security and robustness review | Pending / partial | Review XML parser hardening, archive path traversal, untrusted files, resource limits and report export safety. |
| Release documentation and support matrix | Partial | Maintain versioned supported authority/package matrix with explicit exclusions. |

## Priority backlog

The following order minimizes building downstream intelligence on incomplete source data:

1. **Restore and maintain a green CI baseline.** Recent post-history-inclusion workflows remain stuck in `pytest -q`; diagnose the runner/test hang before claiming verification. Re-run the full suite after each material code change and keep this register and README synchronized with the exact run and commit.
2. **Connect the exact-ID profile registry to runtime selection.** Add source-release lifecycle metadata, effective dates, package fingerprints and profile-specific execution dispatch. Keep provisional/draft profiles visibly distinct from established profiles.
2. **Establish evidence-backed coverage governance.** Keep this register and each authority-specific ledger aligned. Every implemented rule should have source/version/effective date, applicability, severity, handler, positive and negative fixtures, and execution evidence.
4. **Complete ICH v1.7 Appendix 2.** Resolve partial, history-dependent, regional-data-dependent and schema-dependent rules with criterion-level fixtures.
5. **Complete FDA v4.0 M1 coverage.** Prioritize message, application/submission relationships, package/file checks, study-data checks and PDF checks; keep each criterion independently tracked.
5. **Finish EU v4.0 source verification and M1.** Treat the draft IG as provisional until an authoritative final source is available.
6. **Inspect the PMDA v1.6.0.4 archive.** Hash the archive and extracted components; map all Genericode, workbook and OID data; transcribe domestic checklist requirements separately from PMDA system validation rules.
7. **Complete TGA and Health Canada regional coverage.** Use current official packages and avoid inferring v4.0 rules from v3.2.2 profiles.
8. **Integrate vocabulary change intelligence.** Build the vocabulary → field mapping → rule → message/document → submission/portfolio dependency graph, then generate explainable impact candidates with reviewer approval.
9. **Complete document intelligence and end-to-end regulatory traceability.**
10. **Release hardening.** Windows packaging, offline verification, security review, migration, recovery and clean-machine acceptance tests.

## Evidence and source ledgers

- [ICH eCTD v4.0 Appendix 2 coverage](ICH_V4_0_V1_7_APPENDIX_2_COVERAGE.md)
- [ICH eCTD v4.0 CV package implementation](ICH_V4_CV_V1_0_3_IMPLEMENTATION.md)
- [FDA eCTD v4.0 validation coverage](FDA_ECTD_V4_0_VALIDATION_COVERAGE.md)
- [EU eCTD v4.0 CV workbook implementation](EU_CV_V4_WORKBOOK_IMPLEMENTATION.md)
- [PMDA Japan eCTD v4.0 package inventory](PMDA_JP_ECTD4_PACKAGE_INVENTORY.md)

## Maintenance rules

1. Update this register in the same pull request that materially changes a feature's status.
2. Never change a feature to **Implemented** solely because a profile, parser, UI control or placeholder exists.
3. Use **Verified** only when the exact test command, source package/version, fixture or package hash, result and commit are recorded.
4. Record unsupported criteria explicitly. Do not infer coverage from adjacent generic checks.
5. Distinguish authority validation criteria from implementation-guide recommendations, local operational checklists and application-specific pre-checks.
6. Keep official source versions and effective dates attached to each rule.
7. Reconcile this document with README and CI status before every release.


### v4.0 historical evidence admission

| Capability | Status | Scope / remaining work |
|---|---|---|
| Reviewer-controlled snapshot conflict decisions | Implemented (code + workbench UI) | Audit annotations only; do not alter snapshots or evaluator input. |
| Source-backed historical snapshot revalidation | Verified (CI run #916) | Requires unique source resolution within selected dossier root, source and normalized fingerprints, selected ICH schema and identity checks. |
| Explicit reviewer-linked snapshot admission | Verified (CI run #916) | Exact snapshot selection plus successful verification required; workbench action and durable admission ledger remain pending. |
| Full historical dossier completeness | Not established | Discovery remains bounded and cannot prove all prior sequences are present. |


| Capability | Status | Scope / remaining work |
|---|---|---|
| Historical snapshot revalidation and admission workbench | Verified (CI run #916) | Requires operator-selected dossier root, selected official schema, matching reviewer decision and separate evidence ledger. Admission does not yet feed evaluator input. |
| Admission evidence JSONL ledger | Verified (CI run #916) | Hash-chained and tamper-evident; not signed, trusted-time or multi-process transaction safe. |

CI evidence: run [#916](https://github.com/Veerendra-KM/open-ectd-validator/actions/runs/50014292008), tested PR head `53056fc5ed70f7662a24b4617dfe33187ee865e4`; 508 passed, 3 skipped, 0 failed.


### v4.0 regional history profile registry and workbench

| Capability | Status | Scope / remaining work |
|---|---|---|
| Exact-ID regional history profile registry | Verified (CI run #947) | FDA Regional IG v1.9 applicant scope, PMDA JP IG v1.6.0 applicant-to-authority scope, and EU Centralised Procedure Practical Guidance v1.0 applicant scope. Source versions/review dates are recorded. No automated source withdrawal detection or cryptographic source verification. |
| Registry-backed regional history evaluator entry point | Verified (CI run #947) | Requires operator population attestation and the separate admitted-history completeness attestation. Two-way populations remain blocked. |
| Message Intelligence regional profile selector | Verified (CI run #947) | Displays exact profile boundary, source metadata and live scope-gate decision; emits profile evidence in JSON report. The profile panel does not itself execute admitted-history rules. |
| Two-way sender/party partition support | Not implemented | Requires verified XML mapping, authoritative semantics and criterion-specific fixtures. |
| EU MRP, DCP and NP history profiles | Not implemented | Centralised Procedure profile must not be extrapolated to other procedure types. |

CI evidence: run [#947](https://github.com/Veerendra-KM/open-ectd-validator/actions/runs/50032363820), commit `7ef4a603eff83754420f6e01780fb56c3c2e7935`: 541 passed, 3 skipped, 0 failed. No Appendix 2 history-dependent rule was promoted.

### Admitted-history execution in Message Intelligence (2026-12-17)

| Capability | Status | Scope / remaining work |
|---|---|---|
| Exact admitted-evidence assembly from the loaded message set | Verified (CI run #949) | Requires an exact normalized/source fingerprint and identity match to the latest ledger admission record for every selected message, plus an exact match to the integrity-checked reviewer decision log (decision ID, identity, reviewer, rationale and selected snapshot fingerprints). |
| Fresh source and schema revalidation before execution | Verified (CI run #949) | Revalidates the selected source under an operator-selected dossier root, reparses it and checks that it reproduces the selected snapshot. |
| Regional profile + population + completeness execution gates | Verified (CI run #949) | The UI invokes the scoped history evaluator only after all gates pass. Two-way histories remain blocked. |
| Per-finding reviewer/source/schema traceability | Verified (CI run #949) | Reports reviewer decision IDs, source hashes, normalized hashes, schema-package hashes and the completeness attestation. |
| Explicit original-XML selection for stored-only snapshots | Implemented (code; CI verified) | Operator selects the exact source file. The verifier confines it to the selected dossier root, rejects symlink path components, checks the recorded basename, source bytes, schema, identity and normalized fingerprint. |
| Session-scoped inclusion of admitted stored-only messages | Implemented (code; CI verified) | Only after an exact retain-stored reviewer decision and successful admission are the reparsed messages added to the session candidate set. They are revalidated again during evaluation. A new standard analysis run clears these additions. JSONL records are never imported automatically. |
| Independent proof of complete dossier history and message origin | Not established | Completeness and population attestations remain operator assertions; they are not independent proof. |
| Two-way sender/party partitioning and rule promotion | Not implemented | Requires independently verified XML mapping, authoritative sender semantics and criterion-specific fixtures. |

CI evidence: run [#961](https://github.com/Veerendra-KM/open-ectd-validator/actions/runs/50036085567), executable-code commit `8efb98b631f7e863aa2d11b83023ab077b1a959c`: 544 passed, 3 skipped, 0 failed. Subsequent branch commits update documentation only. The three skipped tests are not passes. No Appendix 2 history-dependent catalogue status was promoted.

### Explicit stored-only history inclusion (2026-12-17)

The Message Intelligence workflow now supports the previously stored-only branch of history reconciliation:

1. The operator selects a stored-only comparison row.
2. A reviewer decision must explicitly select `retain_stored`; the decision remains hash-chained and immutable.
3. The operator selects the exact original XML file, not merely a filename match. The file must be inside the selected dossier root, must not traverse symlinks and must match the source basename in the stored snapshot.
4. The source is checked against the stored source SHA-256, the selected ICH schema, application/sequence/message/Submission Unit identity and normalized-message SHA-256.
5. A successful admission is appended to the separate admission ledger. The reparsed message is added to a session-scoped explicit-history candidate set.
6. On Evaluate admitted history, the same explicit source path is revalidated again, the reviewer decision and admission record are matched, and only then can the message enter the application history context.

The explicit candidate set is separate from ordinary message analysis and is cleared when a new standard analysis run starts. It does not mutate the snapshot store or source dossier, and stored JSONL records are not automatically evaluator input. A conflict between a session candidate and a currently loaded message with the same identity but different snapshot is withheld.

Remaining boundaries: the user-supplied completeness attestation is not independent proof of a complete dossier; two-way histories remain blocked pending verified sender/party mapping; no Appendix 2 history-dependent rule status has been promoted. CI verification passed on main in [run #50287753460](https://github.com/Veerendra-KM/open-ectd-validator/actions/runs/50287753460): 635 passed, 3 skipped, 0 failed. This confirms automated regression coverage, not full regulatory coverage.


### Cross-version v3.2.2 to v4.0 legacy Leaf Reference bridge (2026-12-18)

**Status: Partial (merged to `main` in PR #12; CI verified).** The `src/open_ectd_validator/v3_legacy_history_bridge.py` adapter builds an application-scoped index from read-only v3.2.2 sequence-history reconstruction. It requires per-sequence external validation evidence, checks each current `index.xml` SHA-256, records schema/DTD metadata and application-association evidence, and resolves only unique Leaf IDs active at the end of reconstructed history. Missing or changed evidence, reconstruction issues, duplicate IDs and cross-application references fail closed.

The v4 integration in `src/open_ectd_validator/v4/legacy_leaf_history.py` runs only after the normal v4 admission and completeness gates. It maps legacy Leaf references in suspended Context of Use identifiers to the historical-existence portion of eCTD4-080, and references in `relatedContextOfUse` to the historical-existence portion of eCTD4-026. It deliberately does not classify `documentReference` as eCTD4-080. A prior-active related Leaf satisfies the historical-existence check under eCTD4-026. eCTD4-025 separately compares the current and referenced Context of Use code, code system, and complete keyword-code combination (or matching v3.2.2 equivalents). The new `legacy_context_crosswalk.py` model accepts an application- and Leaf-specific reviewer-approved crosswalk, requires source bytes whose SHA-256 matches the declared digest, and compares the complete code/system/keyword tuple. A unique exact match resolves this comparison; a verified mismatch emits an eCTD4-025 error; missing, duplicate, rejected, wrong-application, malformed, or digest-invalid evidence remains a warning. Byte integrity does not authenticate reviewer identity or establish the correctness of the crosswalk interpretation. Integration regression tests cover match, code mismatch, keyword mismatch, provenance retention, and independence of eCTD4-080. The bridge retains source/evidence provenance and does not mutate submissions.

The adapter does not execute or independently authenticate official DTD validation, external validation reports, application mapping, reviewer identity or validator identity. The v4 completeness attestation remains an operator assertion. This is a bounded integration foundation, not full eCTD4-080/eCTD4-026 coverage; no Appendix 2 rule is promoted by this change. CI verification passed: [run #50290270021](https://github.com/Veerendra-KM/open-ectd-validator/actions/runs/50290270021), official FDA CV v1.2 application integration test passed; post-merge main baseline [run #50290643718](https://github.com/Veerendra-KM/open-ectd-validator/actions/runs/50290643718): 636 passed, 2 skipped, 0 failed.


### Official ICH CV v1.0.3 package integration in CI (2026-12-18)

PR #16 enables the checked-in official ICH eCTD v4.0 CV package in the full CI test job through `OPEN_ECTD_ICH_V4_CV_PACKAGE=docs/eCTD_v4.0_CV_Package_v1.0.3_0.zip`. The specific test `test_official_ich_cv_v103_package_when_configured` executed and passed. It verified package version 1.0.3, workbook Code List v7.0 and the ten expected vocabulary lists. The post-merge main workflow [#50292196678](https://github.com/Veerendra-KM/open-eCTD-validator/actions/runs/50292196678) on `61131514b4cf07af5c2005d0eb07e29c8c8447a7` completed with 637 passed, 1 skipped and 0 failed. The remaining skip is not counted as a pass. This verifies package loading and the covered ICH vocabulary integration path; it does not establish complete regional vocabulary coverage or full eCTD v4.0 conformance.


### FDA US-eCTD4-510 application number format pre-check

Implemented as an independently executable FDA criterion handler and registered in the FDA-ECTD-4.0 profile. The handler checks every Submission entry in each local `submissionunit.xml`, requires exactly six ASCII digits in `application.id.item@extension`, and fails closed when the message or identifier structure cannot be evaluated. It does not claim to validate application-type compatibility, form selection, or application references. Criterion-specific tests cover valid and invalid values, grouped applications, absent files, missing extension, malformed XML and profile execution.


### FDA US-eCTD4-513 implementation

US-eCTD4-513 is merged to main and independently checks the FDA Regional IG v1.9 applicant sponsoring-company name path. Missing or blank values produce a Warning. Criterion-specific tests and post-merge main CI [#50304104039](https://github.com/Veerendra-KM/open-eCTD-validator/actions/runs/50304104039) passed. Current main baseline is 26/69 (37.7%). FDA regional coverage remains Partial.

### FDA US-eCTD4-514 implementation

US-eCTD4-514 is merged to main and independently checks each application's applicationReference.id@extension against the finite uppercase prefix list in FDA Regional IG v1.9 section 10 followed by six ASCII digits. Criterion-specific tests and post-merge main CI [#50305303872](https://github.com/Veerendra-KM/open-ectd-validator/actions/runs/50305303872) passed with 704 passed, 1 skipped and 0 failed. FDA regional coverage remains Partial.


### FDA US-eCTD4-524 implementation

US-eCTD4-524 is merged to main and independently checks that an initial sequence 1 Submission for a new FDA regulatory activity (Submission Type `us_submission_type_1`) contains at least one Contact Party. Any Contact Party type satisfies the presence requirement, consistent with the FDA corrective action. Post-merge main CI [#50306859008](https://github.com/Veerendra-KM/open-ectd-validator/actions/runs/50306859008) passed with 722 passed, 1 skipped and 0 failed. This is a presence pre-check, not full FDA contact validation.

### FDA US-eCTD4-559 implementation

PR #32 is merged to main. Post-merge CI run #50308753133 passed with 731 passed, 1 skipped and 0 failed. The handler compares Contact Party code/codeSystem across supplied sequence history, scoped by FDA application identity and stable Contact Party ID.

The merged implementation is covered by post-merge main CI run #50308753133. It flags a changed type under the same stable Contact Party identifier; a new identifier is allowed for a new role. FDA IG v1.9 permits multiple Contact Party elements for an individual when multiple roles are assigned.


### FDA US-eCTD4-561 implementation (PR verification pending)

The FDA Submission Type consistency pre-check compares code/codeSystem across supplied sequences, keyed by application identity and Submission UUID. It handles the first v4.0 message for an activity initiated in v3.2.2 by using the UUID item as the activity key while retaining the FDA namespace/legacy sequence item as a separate identifier. It emits a High Error when a later sequence in the same activity changes Submission Type. The handler is bounded by the supplied local history and cannot prove dossier completeness. Same-sequence grouped submission consistency remains US-eCTD4-507 and is not claimed here. Criterion-specific tests are included; PR CI and post-merge main CI are required before this capability enters the strict verified baseline.


## Latest FDA regulatory-activity history implementation (PR #33)

PR #33 implements US-eCTD4-561 as an independent High Error pre-check. It compares FDA Submission Type code/codeSystem across supplied sequence history, keyed by FDA Application identity and the unique Submission UUID for a regulatory activity. It supports the first v4.0 message for an activity initiated in v3.2.2 by using the UUID item as the activity key while retaining the FDA namespace/legacy sequence item separately. The handler does not claim same-sequence grouped-submission consistency (US-eCTD4-507) and cannot prove that the local history is complete.

PR #33 was squash-merged to main as `b0a3e1ff96f3b9396b4d3d7a54f9e52d3acf2881`. Post-merge main CI [#50310114585](https://github.com/Veerendra-KM/open-ectd-validator/actions/runs/50310114585) passed with **740 passed, 1 skipped, 0 failed**. The strict capability baseline therefore advances from 30/73 to **31/73 (42.5%)**. The FDA regional profile remains Partial.

## Latest FDA grouped-submission capability evidence (2026-12-18)

- **PR #34, US-eCTD4-560 one-time Submission Unit Type history:** merged as `26c668ba8976739f7b004c9e1929ccbb88c92f68`. Post-merge main CI [#50311084171](https://github.com/Veerendra-KM/open-eCTD-validator/actions/runs/50311084171) passed with **754 passed, 1 skipped, 0 failed**. The rule is a Warning-level history pre-check limited to supplied local sequence history, scoped by FDA Application identity and Submission UUID. It cannot prove omitted history is complete.
- **PR #35, US-eCTD4-507 grouped Submission Type consistency:** merged as `45b95a4614c2039e2664479390248050d925d058`. Post-merge main CI [#50320718526](https://github.com/Veerendra-KM/open-eCTD-validator/actions/runs/50320718526) passed with **761 passed, 1 skipped, 0 failed**. It compares FDA Submission Type code/codeSystem among grouped Submission entries in one message; separate messages and US-eCTD4-508 compatibility are outside scope.
- PR #36 was closed as a duplicate of PR #35 and is not counted separately.
- The strict capability baseline advances from **31/73 (42.5%)** after PR #33 to **33/75 (44.0%)** after PRs #34 and #35. Documentation and CI-only changes do not increase this count. FDA regional coverage remains Partial.


### FDA US-eCTD4-507 grouped Submission Type consistency

PR #35 implements an independent pre-check comparing Submission Type
code/codeSystem values within one FDA grouped submission message. It does not
compare separate submissionunit.xml files or implement application-type
compatibility (US-eCTD4-508). Do not include it in the strict verified
capability baseline until merged and post-merge CI passes.


- **PR #37, US-eCTD4-509 grouped Application Type consistency:** merged as `3b9f9f269baf3203bfc363fb14b713d3f6200c56`. PR CI [#50321223608](https://github.com/Veerendra-KM/open-eCTD-validator/actions/runs/50321223608) passed with **767 passed, 1 skipped, 0 failed**. Post-merge main CI is running as [#50345606791](https://github.com/Veerendra-KM/open-eCTD-validator/actions/runs/50345606791). The rule compares grouped Application Type code/codeSystem values in one FDA submissionunit.xml; it does not validate each value against the complete FDA Application Type vocabulary.
- The strict capability baseline advanced to **34/75 (45.3%)** after PR #37. Subsequent main-branch verification passed in run [#50345851475](https://github.com/Veerendra-KM/open-eCTD-validator/actions/runs/50345851475) with 767 passed, 1 skipped and 0 failed.


## FDA US-eCTD4-508 application-type compatibility (PR #39)

PR #39 implements US-eCTD4-508 as an independent FDA High Error pre-check. It loads the Application Type vocabulary and code-system OID from the operator-supplied official FDA Regional CV v1.2 package, then evaluates the FDA Technical Conformance Guide v1.5 Table 2 compatibility matrix for all 11 Submission Types. Prohibited Application Type / Submission Type combinations produce High Error findings. Unknown vocabulary, missing package evidence and ambiguous message relationships fail closed as not evaluable rather than being treated as passes.

The implementation includes synthetic vocabulary and matrix tests, allowed and prohibited combination tests, unknown-code handling, FDA profile dispatch coverage, and an official-package integration test. PR #39 CI [#50346373214](https://github.com/Veerendra-KM/open-eCTD-validator/actions/runs/50346373214) passed with **773 passed, 1 skipped, 0 failed**. The official test `test_official_fda_cv_v12_us_ectd4_508_application_submission_compatibility` executed and passed using `docs/usfda_cv_package_v1_2.zip`.

PR #39 was squash-merged as `26e1c4eaeee651c43cbe51e40e10bf95e33ace13`. Post-merge main CI [#50355521555](https://github.com/Veerendra-KM/open-eCTD-validator/actions/runs/50355521555) also passed with **773 passed, 1 skipped, 0 failed**, including the same official FDA package integration test. The strict verified capability baseline therefore advances from **34/75 (45.3%) to 35/75 (46.7%)**. Three additional fully implemented capabilities are required to reach 50%. FDA regional coverage remains Partial; this criterion-specific pre-check is not complete FDA validation.


## FDA US-eCTD4-527 file-extension pre-check (PR #41)

PR #41 implements US-eCTD4-527 as an independent FDA Warning-level pre-check. It scans regular, non-symlink package files and compares each case-insensitive final suffix with the accepted extension inventory in FDA Specification for File Format Types Using eCTD Specifications v9.3. Missing and unlisted extensions produce Warning findings. The rule does not validate file contents, media signatures, accepted Module/location, application-specific permissible uses or archival-copy requirements.

PR #41 CI [#50356233934](https://github.com/Veerendra-KM/open-eCTD-validator/actions/runs/50356233934) passed with **778 passed, 1 skipped, 0 failed**. It was squash-merged as `55acfa6eed3aa03aba9154c3d9d28467f50e49b6`. Post-merge main CI [#50356464072](https://github.com/Veerendra-KM/open-eCTD-validator/actions/runs/50356464072) also passed with **778 passed, 1 skipped, 0 failed**. The strict verified capability count advanced from 35/75 to **36/75 (48.0%)**.

## FDA US-eCTD4-528 empty-folder pre-check (PR #42)

PR #42 implements US-eCTD4-528 as an independent FDA Warning-level pre-check. It inspects the selected package root and real subdirectories, warning for folders with no regular files and no non-symlink subdirectories. Symlinks are not followed or counted as package content. Empty child folders are reported separately; a parent containing a child directory is not itself classified as empty.

The first PR CI run exposed an incorrect test fixture containing an empty nested folder; the fixture was corrected so the populated-folder test uses a file inside that nested folder. The rerun [#50356909865](https://github.com/Veerendra-KM/open-eCTD-validator/actions/runs/50356909865) passed with **782 passed, 1 skipped, 0 failed**. PR #42 was squash-merged as `74001430323908b0e957e041c04babc29c826c26`. Post-merge main CI [#50357111898](https://github.com/Veerendra-KM/open-eCTD-validator/actions/runs/50357111898) also passed with **782 passed, 1 skipped, 0 failed**. The strict verified capability count advanced from 36/75 to **37/75 (49.3%)**. One additional fully implemented capability is required to reach 50%.

Both rules are criterion-specific pre-checks. FDA regional coverage remains Partial; neither change implies complete FDA eCTD v4.0 validation.


## FDA US-eCTD4-529 PDF processability pre-check (PR #44)

PR #44 implements US-eCTD4-529 as an independent FDA Warning-level pre-check. It uses `pypdf` to open each regular, non-symlink PDF in the selected package, enumerate pages, access page content streams and attempt text extraction. Corrupt or invalid PDFs that cannot be processed produce Warning findings. Password-protected PDFs that cannot be opened with an empty password are marked not evaluable under this criterion rather than mislabeled as corrupt; password protection is a separate criterion.

The PR promotes `pypdf` to a core dependency so the check is available in the standard installation. Regression tests cover valid PDFs, corrupt PDFs, packages without PDFs, password-protected PDFs and selected-profile execution.

PR #44 CI [#50357796181](https://github.com/Veerendra-KM/open-eCTD-validator/actions/runs/50357796181) passed with **787 passed, 1 skipped, 0 failed**. It was squash-merged as `32f728a1fbaacb9219262aa863e313b2e2acb280`. Post-merge main CI [#50358009884](https://github.com/Veerendra-KM/open-eCTD-validator/actions/runs/50358009884) also passed with **787 passed, 1 skipped, 0 failed**.

The strict verified capability baseline advances from **37/75 (49.3%) to 38/75 (50.7%)**. This is a criterion-specific PDF processability pre-check, not full PDF validation or complete FDA regional validation. FDA regional coverage remains Partial.

## FDA PDF font and security pre-checks (2026-12-21)

PR #46, US-eCTD4-530, is merged as `af35012b1dee27c439fbebf7d49bd5e660cabe90`. Its post-merge main CI run [#50706024922](https://github.com/Veerendra-KM/open-eCTD-validator/actions/runs/50706024922) passed with **793 passed, 1 skipped, 0 failed**.

PR #47, US-eCTD4-531, is merged as `77e237b9bef992f9ca1767bb32ad5dcc0c43ef63`. Its PR CI run [#50706378534](https://github.com/Veerendra-KM/open-eCTD-validator/actions/runs/50706378534) passed with **799 passed, 1 skipped, 0 failed**. The post-merge main CI run [#50706723751](https://github.com/Veerendra-KM/open-eCTD-validator/actions/runs/50706723751) is running.

The merged implementation count is now **40/75 (53.3%)**. The strict verified baseline remains **39/75 (52.0%)** until PR #47's post-merge main CI passes.

Both checks are criterion-specific PDF pre-checks. The font check warns about non-standard unembedded fonts; the security check warns about reviewer permission restrictions and narrowly recognizes FDA Forms using explicit filename or metadata identifiers. Neither is a complete PDF validation suite. FDA regional validation remains Partial.


## Repository progress snapshot (2026-12-23)

The latest main commit reviewed is `9854292f180e6b7fd92e87848eecf9026006c82b` (PR #94). Its post-merge main-branch GitHub Actions run [#51068766742](https://github.com/Veerendra-KM/open-eCTD-validator/actions/runs/51068766742) completed successfully: **948 passed, 1 skipped, 0 failed**. The skipped test is not counted as a pass.

A fresh count of the feature-inventory rows finds **75 tracked capabilities**: 43 marked Implemented (code present), 23 Partial, 2 Pending, 3 Blocked on source evidence, 3 Verification required, and 1 Pending / partial foundation. Therefore the inventory's *code-present status share* is **43/75 (57.3%)**. This is a status-label count, not the strict verified capability percentage: individual code-present rows still have differing evidence requirements, and this snapshot does not promote criterion-level PMDA checks into separate product capabilities. The historical strict verified baseline of 39/75 (52.0%) after PR #47 is retained as a historical reference only; a full evidence audit of every capability row is required before publishing a replacement strict verified percentage.

PRs #93 and #94 add scoped PMDA criteria JP-eCTD4-149 and JP-eCTD4-150. They improve the PMDA rule coverage inside an existing regional capability and therefore do not independently increase the 75-row product-capability denominator. PR #94's merged main revision is covered by the successful run above. PMDA remains Partial, not PMDA-equivalent or authority-qualified.


## PMDA criterion 151 partial implementation update (2026-12-23)

PRs #98 through #102 established and extended the PMDA JP-eCTD4-151 evaluator. PR #102 was squash-merged to main as `b0540840e4d53038a1ae71301937c5f5ca3d03e8`; its full PR CI run [#51271502888](https://github.com/Veerendra-KM/open-eCTD-validator/actions/runs/51271502888) passed **962 tests, 1 skipped, 0 failed**.

The current implementation supports a bounded single-file CSR comparison path, including loaded-ICH-vocabulary document classification, coded study ID/title and indication matching, Context of Use and Study Group Order matching with the permitted OID-version suffix handling, type-b deferral and fail-closed ambiguity/incomplete-history outcomes. The work adds criterion-level implementation evidence within the existing PMDA regional capability; it does not add a new product-capability denominator row or justify increasing the overall completion percentage.

Outstanding criterion 151 work includes authoritative multi-file CSR classification/grouping, lifecycle-aware current Context of Use selection, source-derived end-to-end fixtures for all supported representations, and full application-pipeline verification. PMDA remains Partial. See [PMDA package inventory](PMDA_JP_ECTD4_PACKAGE_INVENTORY.md) and [Regulatory Profile Registry](REGULATORY_PROFILE_REGISTRY.md) for boundaries.


### Versioned validation error database (2026-12-23)

A starter offline diagnostic knowledge base is being added with stable error
codes, severity, scope, remediation, source provenance and implementation
references. Regulatory criterion references are stored separately from
executable diagnostics so an indexed criterion cannot be mistaken for an
implemented rule. The initial database is deliberately limited to diagnostics
already emitted by the FDA sample archive inspector and FDA 562/563 traceability
records. This is a foundation, not an exhaustive regulatory error catalogue.


### Validation error explorer UI (2026-12-23)

The desktop application now exposes the versioned validation error database through a dedicated offline explorer. The diagnostic catalogue is searchable by text and filterable by authority, eCTD version, category and severity. Selecting a diagnostic displays its description, operator remediation, source references and implementation references. A separate regulatory-reference tab displays criterion status and interpretation boundaries; it does not execute or promote indexed rules. UI tests cover catalogue loading, the initial FDA 562/563 not-evaluable state and filtering.


## Diagnostic coverage in validation report exports (2026-12-24)

The JSON validation report now embeds the deterministic diagnostic coverage
API. HTML displays curated catalogue size, regulatory-rule reference count,
observed issue-record count and unmapped count. CSV emits separate coverage
rows for catalogue and observed-record dimensions.

The underlying API distinguishes diagnostic catalogue entries from
regulatory-rule implementation states and observed finding enrichment. The
metrics are not criterion pass rates, compliance scores or a proxy for
regulatory validation coverage. This extends the existing reporting workflow;
it is not counted as a new top-level product capability until the feature
register receives a complete evidence-based recount.


## FDA US-eCTD4-525 package-format recognition (PR pending)

The new criterion-specific handler recognizes the eCTD v3.2.2 `index.xml`
backbone and the eCTD v4.0 `submissionunit.xml` / `controlActProcess`
message shape in numeric sequence folders. A package with no candidate
backbone produces the FDA High Error. Malformed, unreadable, symlinked or
unrecognized candidate files remain not-evaluable to avoid false non-eCTD
classification. This is a format-identification pre-check only, not schema,
regional, package-completeness or FDA-acceptance validation. Capability
status remains pending CI verification.
