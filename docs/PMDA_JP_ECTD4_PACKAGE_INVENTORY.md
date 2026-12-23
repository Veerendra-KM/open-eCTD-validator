# PMDA Japan eCTD v4.0 package inventory

**Evidence status:** Official Japanese v1.6.0.5 ZIP retrieved, hashed and inspected on 2026-12-22.  
**Package:** v1.6.0.5, published 2026-12-18.  
**Archive SHA-256:** 11ebbdb8400ff003d241a3dbe7d2758a7b3218cd59a692aa730cdd49168af18c  
**Official package index:** https://www.pmda.go.jp/int-activities/int-harmony/ich/0103.html  
**Official Japanese ZIP:** https://www.pmda.go.jp/files/000283876.zip  
**Repository-bundled prior package:** docs/000283350.zip (v1.6.0.4; not relabelled as v1.6.0.5).

## Inspected archive components

The archive contains 23 entries. Its principal components are:

| Component | Version / date | SHA-256 | Inspection result |
|---|---|---|---|
| Package history PDF | v1.6.0.5 | 6842e90bb4c779f3cd94bed3bf03d786a8c3f6aa520e61266cc0006088b50caf | Release notes inspected |
| Japan Implementation Guide | v1.6.0 | 7feee44a912d25b1e8ab1b091ab77178f7d280193106ec1a39f5fd50aef5bebe | 83 pages; version history and contents inspected |
| CV workbook | 2026-12 | 83921ce68a991a9aa246f4d902f095f24fcccfd1a0ed04d40dd675077d30ce69 | 15 worksheets including INDEX; all 14 code-set sheets inspected |
| OID workbook | filename/footer 2026-12-18 | 740ea66d56f8d7b31f9a4d60d4e632d4176c69cc3b6c40928fbee8d1aa6f2ef6 | OID rows and latest version crosswalk inspected |
| Domestic checklist | v1.6.0.0, 2025-03-26 | 60b7468537e8eb0901a44bea56cea3c4fa3568f18df089754dae1d1e16a8f028 | 67 pages; numbered criteria and release history inspected |
| Genericode schema | v1.0 | 7fbb45ceb5138a363cf341e65b3380de5c6de909d9ad33022e62b7056a4e6a11 | Present |
| Genericode stylesheet | v1.0 | 3ea8c9c659a2bf9075d807bbe6471160a46b41fc4f300be4394e264eafa2f427 | Present |

Per-file hashes for every archive member, plus code-set counts, versions, OIDs, source XPaths and individual Genericode fingerprints are recorded in docs/PMDA_JP_ECTD4_V1605_CV_MANIFEST.json.

## CV and OID reconciliation

The loader reads the official workbook's INDEX and worksheet metadata, parses each Genericode CodeList, and compares:

1. Workbook code inventory against the corresponding Genericode code inventory.
2. Workbook OID against the Genericode CanonicalVersionUri.
3. The latest OID workbook registration against the CV code-set version and OID.
4. Workbook and Genericode status values.

**Verified result:** 14 code sets, 193 code values, 13 current OID-bearing code sets, and a successful OID crosswalk. The Japanese Character Code vocabulary has no active OID in the CV workbook (shown as n/a).

| PMDA code set | Version | Codes | Current OID |
|---|---:|---:|---|
| JP Submission Unit | 3 | 2 | 2.16.840.1.113883.3.989.5.1.3.3.1.1.3 |
| JP Category Event | 5 | 7 | 2.16.840.1.113883.3.989.5.1.3.3.1.2.5 |
| JP Initial Submission Type | 4 | 4 | 2.16.840.1.113883.3.989.5.1.3.3.1.3.4 |
| JP Context of Use | 5 | 27 | 2.16.840.1.113883.3.989.5.1.3.3.1.4.5 |
| JP Submission | 3 | 3 | 2.16.840.1.113883.3.989.5.1.3.3.1.5.3 |
| JP Product Category | 4 | 24 | 2.16.840.1.113883.3.989.5.1.3.3.1.6.4 |
| JP Substance Name Type | 4 | 3 | 2.16.840.1.113883.3.989.5.1.3.3.1.7.4 |
| JP Application | 5 | 3 | 2.16.840.1.113883.3.989.5.1.3.3.1.8.5 |
| JP Application Reference Reason | 3 | 2 | 2.16.840.1.113883.3.989.5.1.3.3.1.9.3 |
| JP Study Data Category | 3 | 4 | 2.16.840.1.113883.3.989.5.1.3.3.1.10.3 |
| JP Analysis Type | 5 | 6 | 2.16.840.1.113883.3.989.5.1.3.3.1.11.5 |
| JP Japanese Character Code | 4 | 5 | n/a |
| JP Terminology (Tabulation) | 23 | 73 | 2.16.840.1.113883.3.989.5.1.3.3.1.14.23 |
| JP Terminology (Analysis) | 14 | 30 | 2.16.840.1.113883.3.989.5.1.3.3.1.15.14 |

One English-label difference is retained in the manifest: JP Analysis Type / jp_other_cp has a footnote marker after “Technical Conformance Guide” in the workbook label but not in the Genericode label. The code, OID and status agree. The loader preserves the workbook label and records the difference rather than silently rewriting either source.

### OID application-date selection

The v1.6.0.5 OID workbook's fourth column, 利用可能な申請, contains application-date applicability conditions. The package parser now preserves each numeric OID/version row and parses three explicit states: unrestricted ("-"), inclusive bounded date ranges, and start-date-inclusive "以降" ranges. Blank or unrecognized wording remains undetermined and is never silently treated as unrestricted.

The helper select_pmda_oid_for_application(package, code_set_name, application_date) selects the highest version among registrations whose date scope includes the supplied application date. This is a source-backed OID selection utility with synthetic boundary fixtures; it is not yet wired into message-field validation or the desktop submission pipeline.

### OID date discrepancy

The package-history PDF labels the OID list version 2026-11-05. The actual workbook supplied in the archive is named JP_OID_Listing_261218.xlsx and its final worksheet row says it was updated 20261218. The workbook rows reconcile with the CV workbook's current OIDs and versions. The version-label discrepancy is explicitly retained in the profile and generated manifest; it is not silently resolved.

## Package-history changes

The v1.6.0.5 history PDF records, among other items:

- CV workbook 2026-12, including English-package preparation corrections.
- Genericode changes to status columns across multiple code sets.
- Description updates for jp_after_department_review, jp_initial_a, jp_m1.13.4.1, jp_ns, jp_rmpa and jp_other_cp.
- A Context of Use remarks update for jp_m1.13.4.1.2.
- New terminology values jp_sdtm_20260925 and jp_adam_20260925.
- Domestic checklist remains v1.6.0.0.

The PMDA CV index page also identifies six code sets revised in the December 2026 CV release. The package-history PDF provides more granular per-file release notes; both sources are retained.

## Submission-pipeline integration

The normal `validate_submission` API now exposes optional `jp_cv_package_path` and `ich_cv_package_path` inputs for the PMDA CV pre-check wrapper. When both packages are supplied, the pipeline runs the workbook-declared PMDA code/OID checks and the Context of Use keyword matrix for each discovered `submissionunit.xml`. If either package is absent or cannot be loaded, the wrapper records a `not_evaluable` execution rather than implying that the checks passed.

The standalone OID application-date selector remains separate: historical CV release selection is not yet wired into this message-validation path.

## Package-level checklist pre-checks

The official Japanese checklist pages 7-11 define 22 package-level criteria that now have an independent pre-check entrypoint:

- JP-eCTD4-002/-003/-004/-005: numeric sequence folder, sequence-folder contents, maximum folder depth and empty folders.
- JP-eCTD4-007/-008: Japanese Module 1 folder and file placement.
- JP-eCTD4-016 through -024: permitted filename characters, path/name length limits and extension rules.
- JP-eCTD4-025 through -031: extension length, archive restrictions, file format, 500 MB file-size limit, PDF annotation restriction, SHA-256 message checksum and unreferenced-file detection.

The implementation is registered under a non-regulatory wrapper rule, JP-ECTD4-PKG-PRECHECK. The 22 checklist IDs are tracked separately and are not counted as 22 ICH Appendix 2 criteria. The Japanese checklist is the controlling source; the English translation remains provisional. The checks are independent pre-submission checks, not PMDA tool/server parity or authority qualification.

## Domestic checklist and scoped implementation

The checklist is 67 pages and contains 362 numbered criterion entries from JP-eCTD4-001 through JP-eCTD4-362. JP-eCTD4-299 is explicitly retired. Its v1.6.0.0 change history says the “valid code value” condition was added to these 12 entries: 075, 097, 135, 178, 221, 239, 255, 272, 295, 316, 345 and 356.

The new PMDA package loader and field-level pre-check execute PMDA code-value membership/status checks for these nine criteria:

- JP-eCTD4-075 Submission Unit code
- JP-eCTD4-178 Submission code
- JP-eCTD4-221 Substance Name Type
- JP-eCTD4-239 Product Category
- JP-eCTD4-255 Application
- JP-eCTD4-272 Application Reference Reason
- JP-eCTD4-295 Japanese Character Code
- JP-eCTD4-345 Category Event
- JP-eCTD4-356 Initial Submission Type

Two criteria are explicitly partial:

- JP-eCTD4-097 admits ICH or JP Context of Use vocabularies; this PMDA module executes the JP branch only.
- JP-eCTD4-135 includes PMDA keyword vocabularies and Keyword-Definition-defined code lists; this module executes the PMDA CV branch only.

The ICH Keyword Definition Type check JP-eCTD4-316 is not counted as a PMDA CV implementation. The pre-check emits a warning for the active jp_other value because PMDA says it should generally be avoided and used only in unavoidable circumstances after consulting the authority.

This is a scoped independent pre-check, not full implementation of the nine full criterion workflows. Separate checks for codeSystem presence, every OID condition, context keyword applicability, lifecycle dependencies and other surrounding checklist requirements remain necessary.


### Context of Use keyword matrix pre-check

The 2026-12 CV workbook has 27 JP Context of Use rows. Their keyword-type
assignments are now preserved by Context of Use code rather than flattened
into one global list. All 27 rows currently mark their listed keyword types
optional; the parser retains required/optional semantics for future source
releases.

The additional function validate_pmda_context_keyword_matrix(root, package,
ich_package) resolves:
- ICH controlled keyword types from the ICH CV package's code-system OIDs.
- Sender-defined keyword types from the matching application Keyword
  Definition code/codeSystem pair.
- The PMDA workbook's allowed types for the specific JP Context of Use code.

Scoped rule checks now include JP-eCTD4-138 (required types if the matrix marks
any as required), -139 (unpermitted types for CTD document references), -140
(unpermitted types for electronic-data references, with the four specified JP
electronic-data CV families allowed), -141 (duplicate keyword types in one
Context of Use), and -142 (Study Group Order requires study id_study title).

The study-data checks -143, -144, -145, -146, -147, -148, -149 and -150 are implemented as scoped
independent pre-checks:

- -143 requires JP Study Data Category and JP Analysis Type keyword types on
  electronic-study-data Contexts of Use for declared eCTD types a/b.
- -144 prohibits the four specified study-data keyword types on
  non-electronic-study-data Contexts of Use for declared types a/c; type b is
  excluded.
- -145 requires a JP Study Data Category Keyword on every Context of Use
  for declared eCTD type b. Applicability is based on the declared type, not
  an inferred Document path.
- -146 prohibits a JP Study Data Category Keyword on every Context of Use
  for declared eCTD type c, including contexts whose path resembles a study
  data directory.
- -147 requires a non-empty Document/text/description@value when a JP Analysis
  Type other than jp_non_cp is assigned for declared types a/b.
- -148 requires JP Terminology(Tabulation) for referenced files under
  tabulation/sdtm or tabulation/sdtm_j for declared types a/b.
- -149 requires JP Terminology(Analysis) for referenced files under
  analysis/adam or analysis/adam_j for declared types a/b.
- -150 compares the study ID portion of the sender-defined
  study_id_study_title Keyword with the study-ID folder immediately below
  m5/datasets, case-insensitively, for declared types a/b. If no eligible
  folder can be resolved from the referenced Document path, the check is
  not_evaluable rather than guessed.

The operator must explicitly declare the Japan eCTD type. If it is omitted
where relevant study-data contexts exist, the validator emits a warning and
does not guess applicability. For -147, an unresolved documentReference or
multiple matching Document identifiers is reported as not_evaluable rather
than silently passing or checking an ambiguous set. Path matching uses
directory boundaries, so similarly named directories such as
m5/datasets-old and tabulation/sdtm_extra do not enter the intended scopes.
These are scoped checks, not a complete application-level validation of all
JP study-data metadata.

The Context of Use matrix implementation requires the ICH CV package to
resolve ICH-controlled and sender-defined keyword types. It does not yet
provide the complete application-level Keyword Definition history workflow,
all codeSystem-presence/OID criteria, or complete validation of all 362
domestic checklist entries.

## PMDA validation mode: all sequences or latest only

The PMDA operation manual exposes two modes: validate from the initial sequence through the latest sequence, or validate only the latest sequence. The public `validate_submission` API now accepts `jp_validation_mode="all"` (default) or `jp_validation_mode="latest"`. Both the PMDA package pre-check and PMDA CV/Context of Use pre-check use the selected numeric sequence scope. Invalid mode values are reported as `not_evaluable`; sequence directories are ordered numerically rather than lexically.

This selection currently scopes the two PMDA pre-check wrappers. It does not suppress the validator's generic package scan or prove that the dossier contains every sequence ever transmitted to PMDA. The operator must still provide the complete application dossier when choosing latest-only, consistent with the PMDA manual's instruction to retain all sequences in the input folder.

## Application-date-effective OID validation

The date-effective OID selector is now wired into `validate_submission` through the optional `jp_application_date` argument (ISO date, `YYYY-MM-DD`). The PMDA CV message validator uses the OID workbook's published availability windows to select the expected OID for each applicable code set and reports a field-level finding when a registered PMDA OID is not effective on that date.

Unknown or ambiguous availability wording is not treated as unrestricted. When a historical OID is selected but the supplied package contains only the current CV workbook, the validator checks the OID date but deliberately skips historical code-membership assertions and emits a warning explaining that the corresponding historical CV artifact is required. This avoids applying December 2026 code values retroactively to earlier applications.

Without `jp_application_date`, existing current-package CV validation behavior is retained. The date is supplied explicitly by the operator; automatic extraction from message metadata is not claimed.

## API

    from open_ectd_validator.v4 import (
        load_pmda_japan_cv_package,
        validate_pmda_japan_cv_message,
        validate_pmda_context_keyword_matrix,
    )

    package = load_pmda_japan_cv_package("000283876.zip")
    findings = validate_pmda_japan_cv_message("submissionunit.xml", package)
    # Supply the loaded ICHCVPackage to validate_pmda_context_keyword_matrix
    # when evaluating JP Context of Use keyword permissions.

The loader rejects unsafe archive paths, missing artifacts, duplicate codes, workbook/Genericode inventory mismatches, OID mismatches and status mismatches. It records the package, workbook and per-Genericode SHA-256 fingerprints.

## Evidence boundaries and next work

The PMDA domestic checklist and the PMDA validation-tool operation manual are separate rule sources. The package guide, checklist and manual must not be conflated. The current code does **not** claim:

- Full coverage of the 362 domestic checklist entries.
- PMDA validation-tool or PMDA server parity.
- Full ICH/JP or Keyword Definition keyword matrix validation.
- Full codeSystem presence and OID rule coverage.
- Full application-history-aware validation of relationships spanning multiple submission units. The scoped checks -143 through -150 are dispatched through the PMDA CV pre-check pipeline, but criterion 151 and lifecycle-wide CSR/data relationships remain outstanding.
- Official PMDA acceptance or qualification.

Next implementation work is to implement the electronic-study-data/clinical-study-report relationship check JP-eCTD4-151 using application-history-aware relationship resolution, then expand the remaining checklist and PMDA manual criteria in separate source-linked rule packs with positive, negative, boundary and exception fixtures.


### JP-eCTD4-150: Study ID folder consistency

Implemented as a scoped independent pre-check for eCTD types a and b. The study ID portion of the sender-defined `study_id_study_title` Keyword is compared case-insensitively with the study-ID directory immediately below `m5/datasets` in the referenced Document path. If the path does not expose an eligible study-ID directory, the result is `not_evaluable` rather than a guessed pass or failure. Type c is excluded. Source: PMDA JP eCTD v4.0 Check Item List v1.6.0.0, Section 4.9, criterion 150.


### JP-eCTD4-149: ADaM analysis terminology

Implemented as a scoped independent pre-check for declared eCTD types a and b. Contexts of Use referencing files under the supported `analysis/adam` and `analysis/adam_j` path scopes require the PMDA JP Terminology (Analysis) keyword. Boundary and type-scope regression fixtures are included. This does not establish complete study-data validation.

### JP-eCTD4-151: electronic study data and clinical study report relationship

**Partial: single-file CSR comparison implemented; multi-file CSR and lifecycle-wide coverage remain outstanding.**

PR #98 established the application-scope fail-closed evaluator foundation; PR #99 exported its API; PR #100 preserved ordered, repeated Context of Use keyword pairs; PR #101 tightened sender-defined Keyword Type resolution against the loaded ICH Keyword Definition Type vocabulary; and PR #102 added single-file CSR matching using the loaded ICH `ich-document` vocabulary. PR #102 was merged as `b0540840e4d53038a1ae71301937c5f5ca3d03e8`. Its PR CI run [#51271502888](https://github.com/Veerendra-KM/open-eCTD-validator/actions/runs/51271502888) passed **962 tests, 1 skipped, 0 failed**.

The implemented single-file path compares the study ID/title coded pair and, against at least one identified single-file CSR CoU, the Context of Use, ICH Study Group Order and indication coded pairs. The Context of Use and Study Group Order comparisons permit only the documented terminal numeric OID-version suffix difference anchored to the loaded ICH vocabulary OID. Type b is deferred. Missing/ambiguous classification and incomplete history remain not_evaluable; known mismatches fail.

**Not yet implemented or not yet demonstrated:** authoritative multi-file CSR grouping, complete lifecycle-aware active/superseded Context of Use selection, and end-to-end execution against a source-derived official-package fixture covering all supported CSR forms. Existing synthetic unit fixtures do not establish the complete regulatory scope. Do not infer CSR relationships from filenames or directory names, and do not mark criterion 151 fully implemented.
