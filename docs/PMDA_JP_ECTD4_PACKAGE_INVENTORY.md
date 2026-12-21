# PMDA Japan eCTD v4.0 package inventory

**Evidence status:** official public-index metadata verified through 2026-12-21; latest package binaries remain inaccessible to the current execution environment.  
**Latest domestic package:** v1.6.0.5, published 2026-12-18.

Exact official download assets have now been resolved: [PMDA package ZIP](https://www.pmda.go.jp/files/000283876.zip) (2,542 KB), which contains the December CV workbook and OID workbook; [standalone 2026-12 Genericode ZIP](https://www.pmda.go.jp/files/000283878.zip) (77 KB); and [standalone 2026-12 OID workbook](https://www.pmda.go.jp/files/000283875.xlsx) (22 KB). The download endpoints returned errors from the current execution environment, so their contents and SHA-256 digests remain unverified. The URLs and package-member names are recorded in the CV manifest for retrieval when an accessible source or user-provided upload is available.  
**Official index:** https://www.pmda.go.jp/int-activities/int-harmony/ich/0092.html

This inventory deliberately records only facts visible on PMDA's official package pages. It is not a substitute for extracting and hashing the package archive.

## Components

| Component | Official filename / folder | Version | Published / updated | Current repository status |
|---|---|---:|---|---|
| Package history | `JP_eCTDv4_0_Implementation_Package_History_v1_6_0_5.pdf` | v1.6.0.5 | 2026-12-18 package | Pending archive inspection |
| Japan Implementation Guide | `JP_eCTDv4_0_IG_v1_6_0.pdf` | v1.6.0 | 2025-03-10 | Profile source recorded; content review pending |
| Japan CV workbook | `JP_eCTDv4_CV_2026_12.xlsx` (inside package ZIP) | 2026-12 | 2026-12-18 | Workbook contents pending retrieval |
| Japan Genericode | `000283878.zip` | 2026-12 | 2026-12-18 | ZIP importer implemented; official archive inspection pending |
| Japan Genericode | Included in `000283878.zip` | 2026-12 | 2026-12-18 | Exact member inventory pending official archive access |
| Japan OID listing | `JP_OID_Listing_261218.xlsx` | 2026-12-18 | 2026-12-18 | OID schema and mappings pending workbook inspection |
| Domestic checklist | `eCTDv4_0_国内チェック項目一覧_v1_6_0_0.pdf` | 1.6.0.0 | 2025-03-26 | Rule transcription pending PDF inspection |

## CV change history visible on PMDA's CV page

The 2026-12 release records changes to:
- JP Terminology (Tabulation)
- JP Terminology (Analysis)

The page lists 14 code sets. JP Category Event is v5; JP Initial Submission Type v4; JP Context of Use v5; JP Substance Name Type v4; JP Application v5; and JP Analysis Type v5, all published 2026-12-18. JP Terminology (Tabulation) remains v23 and JP Terminology (Analysis) remains v14, both published 2026-11-12. The other code-set versions remain: JP Submission Unit 3; JP Submission 3; JP Product Category 4; JP Application Reference Reason 3; JP Study Data Category 3; JP Japanese Character Code 4.

Official CV page: https://www.pmda.go.jp/int-activities/int-harmony/ich/0104.html

## 2026-12 OID listing change history

The 2026-12-18 OID listing adds updated releases for JP Category Event v5, JP Initial Submission Type v4, JP Context of Use v5, JP Substance Name Type v4, JP Application v5 and JP Analysis Type v5. The actual dotted-decimal OID values have not yet been inspected from the workbook; no new PMDA OID registration is asserted.

Official OID page: https://www.pmda.go.jp/int-activities/int-harmony/ich/0114.html

## Important distinction

PMDA describes the domestic checklist as a list of operational rules specified in the implementation guide and related materials. The package page separately directs implementers to the eCTD v4 validation-tool operation manual for validation checks performed by PMDA's submission system. These must be modelled as separate sources and rule families, not conflated.

Checklist page: https://www.pmda.go.jp/int-activities/int-harmony/ich/0113.html

## Work that can proceed before archive access

1. Build the package manifest and source provenance model.
2. Inspect the official OID workbook and implement its worksheet/column mappings only after the actual workbook structure is available.
3. Run the PMDA Genericode ZIP importer against the official 2026-12 archive and reconcile all declared OIDs against the December OID listing.
4. Add profile-level tests that ensure JP rules remain unimplemented until evidence-backed fixtures pass.
5. Prepare a rule-transcription template with source page, requirement text, applicability, severity, implementation status and fixture references.

## Deferred until the ZIP is available

- Archive member listing and path-safety checks against the real archive.
- SHA-256 fingerprints of the archive and each extracted component.
- Exact OID workbook worksheet/column mappings, OID-to-code-set crosswalks and the actual Genericode member inventory.
- Checklist rule IDs and precise requirement text.
- Regression fixtures derived from actual PMDA examples.

## PMDA validation-tool baseline

The official PMDA eCTD v4 validation-tool operation manual is version 1.7.0, updated 2025-10-14. The downloadable tool is version 1.7.0, updated 2026-11-12; PMDA publishes its SHA-256 as `7d0c0fbc682f00faabcf25ac1115331046a1ccf671a1ee2a63419f0efc1b3304`. The separately published configuration-data update page currently lists 2026-11-05 and says it reflects JP CV 2026-11. PMDA's domestic package page now lists JP CV 2026-12, published 2026-12-18. Therefore, do not assume the currently listed tool configuration includes the latest December 2026 vocabularies. This discrepancy is tracked in the CV manifest pending a newer official configuration package or confirmation.

The tool manual maps the implemented package checks to internal PMDA tool rule IDs as follows:

| Checklist ID | PMDA tool rule ID | PMDA class | Description |
|---|---:|---|---|
| JP-eCTD4-003 | 7, 8 | Error, NG | Sequence-folder contents and required files |
| JP-eCTD4-004 | 6 | NG | Maximum six folder levels below sequence |
| JP-eCTD4-005 | 4 | NG | No empty folders |
| JP-eCTD4-007 | 1 | NG | Required m1/jp folder |
| JP-eCTD4-008 | 2 | NG | Module 1 files under m1/jp |
| JP-eCTD4-002 | 11 | Error | Sequence folder matches XML sequence number |
| JP-eCTD4-016 | 15, 16 | NG | Permitted lowercase names and characters |
| JP-eCTD4-017 | 14 | NG | Electronic study-data name character set |
| JP-eCTD4-018 | 12 | NG | 180-character non-study path limit |
| JP-eCTD4-019 | 13 | NG | 160-character study-data path limit from m5 |
| JP-eCTD4-020 | 19 | NG | 64-character non-study folder limit |
| JP-eCTD4-021 | 20 | NG | 32-character study-data folder limit |
| JP-eCTD4-022 | 17 | NG | 64-character non-study filename limit |
| JP-eCTD4-023 | 18 | NG | Study-data filename limit, including 32-character dataset limit |
| JP-eCTD4-024 | 22 | NG | Single extension only |
| JP-eCTD4-025 | 23 | NG | Extension length |
| JP-eCTD4-026 | 21 | NG | Compressed archives in Modules 2-5 |
| JP-eCTD4-027 | 3 | Warning | Permitted PDF/XLSX file format |
| JP-eCTD4-028 | 559 | NG | 500 MB maximum, excluding electronic study data |
| JP-eCTD4-029 | 561 | Warning | PDF annotations, excluding electronic study data |
| JP-eCTD4-030 | 635 | NG | sha256.txt matches submissionunit.xml |
| JP-eCTD4-031 | 560 | NG | No unreferenced files except sha256.txt and cover.pdf |

The PMDA manual's revision history states that PDF form fields were excluded from the annotation check in tool version 1.1. The implementation therefore excludes `/Widget` annotations and reports the PMDA Warning classification for JP-eCTD4-027 and JP-eCTD4-029.

Official sources: validation-tool manual https://www.pmda.go.jp/files/000252245.pdf ; tool download page https://www.pmda.go.jp/int-activities/int-harmony/ich/0109.html ; configuration update page https://www.pmda.go.jp/int-activities/int-harmony/ich/0121.html.

## Executable package checks now staged

A separately callable implementation is being expanded to cover JP-eCTD4-002 through JP-eCTD4-008, JP-eCTD4-016 through JP-eCTD4-024, and JP-eCTD4-025 through JP-eCTD4-031 in `src/open_ectd_validator/v4/package_validation.py` (`validate_pmda_jp_v4_package`). It is also registered as `JP-ECTD4-PKG-PRECHECK` in the Japan profile and runs through the application's profile execution ledger for every discovered `submissionunit.xml`. The implemented checks cover sequence-folder identity and layout, module 1 placement, empty-folder and hierarchy limits, path/name character and length rules, extension handling, archive exclusion in Modules 2-5, permitted PDF/XLSX formats, the 500 MB limit, PDF annotation detection, the submissionunit.xml SHA-256 checksum, and unreferenced-file detection within the selected Submission Unit. Regression tests are included. All 22 checks passed the full repository CI workflow on 2026-12-21 (882 passed, 1 skipped) and are marked `implemented_independent_precheck`. All are independent pre-submission checks, not PMDA certification. Other message-level and lifecycle checks remain unimplemented.

The English checklist is explicitly provisional; the Japanese original prevails. The implemented checks are pre-submission implementations based on the English checklist and PMDA tool manual mappings. They are not a claim of PMDA certification or full parity with PMDA's submission validation tool.

The PMDA CV/Genericode and OID version inventory is recorded separately in `profiles/japan_ectd_v4_0_cv_manifest.yaml`; this is source metadata, not executable CV validation. No PMDA OID values have been fabricated while the December 2026 package, Genericode ZIP and OID workbook remain inaccessible.

## Genericode ingestion readiness

A local archive importer is now available as `load_pmda_cv_genericode_archive` in `src/open_ectd_validator/v4/pmda_cv_package.py`. It expects the 14 PMDA code sets and their versions from the 2026-12 index, reads Genericode members without extracting archive paths, rejects unsafe ZIP members and duplicate/unexpected code sets, preserves each member SHA-256 and status column, and registers only OIDs explicitly declared in Genericode. The importer has synthetic-package regression tests. It has not yet been exercised against PMDA's actual 2026-12 ZIP because the official download endpoint is inaccessible from this environment. Therefore, this is ingestion readiness, not verified PMDA vocabulary validation.

An explicit-mapping OID workbook importer is also available as `import_pmda_oid_workbook` in `src/open_ectd_validator/v4/pmda_oid_importer.py`. It requires the exact worksheet, header row and column names from the workbook; it does not guess the PMDA layout. It preserves workbook SHA-256 provenance, rejects duplicate or malformed registrations, and rejects numeric OID cells to avoid Excel precision loss. Synthetic workbook tests pass. The actual PMDA OID workbook has not been imported because its download endpoint is inaccessible.

