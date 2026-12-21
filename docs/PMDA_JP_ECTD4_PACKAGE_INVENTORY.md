# PMDA Japan eCTD v4.0 package inventory

**Evidence status:** official public-index metadata verified through 2026-12-21; latest package binaries remain inaccessible to the current execution environment.  
**Latest domestic package:** v1.6.0.5, published 2026-12-18.  
**Official index:** https://www.pmda.go.jp/int-activities/int-harmony/ich/0092.html

This inventory deliberately records only facts visible on PMDA's official package pages. It is not a substitute for extracting and hashing the package archive.

## Components

| Component | Official filename / folder | Version | Published / updated | Current repository status |
|---|---|---:|---|---|
| Package history | `JP_eCTDv4_0_Implementation_Package_History_v1_6_0_5.pdf` | v1.6.0.5 | 2026-12-18 package | Pending archive inspection |
| Japan Implementation Guide | `JP_eCTDv4_0_IG_v1_6_0.pdf` | v1.6.0 | 2025-03-10 | Profile source recorded; content review pending |
| Japan Controlled Vocabularies | `JP_eCTDv4_CV_2026_12.xlsx` | 2026-12 | 2026-12-18 | Importer mapping pending workbook inspection |
| Japan Genericode | `JP_Genericode/` | Package release | 2026-11-12 | Existing generic importer available; files pending |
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
2. Implement reusable workbook inventory and OID-list parsing primitives only after workbook structure is confirmed from a representative source or documented layout.
3. Harden the existing Genericode importer with namespace and status fixtures.
4. Add profile-level tests that ensure JP rules remain unimplemented until evidence-backed fixtures pass.
5. Prepare a rule-transcription template with source page, requirement text, applicability, severity, implementation status and fixture references.

## Deferred until the ZIP is available

- Archive member listing and path-safety checks against the real archive.
- SHA-256 fingerprints of the archive and each extracted component.
- Exact worksheet names, column mappings, OID/code-set crosswalks and Genericode file-to-code-set mapping.
- Checklist rule IDs and precise requirement text.
- Regression fixtures derived from actual PMDA examples.

## Executable package checks now staged

A separately callable implementation has been added for JP-eCTD4-025 through JP-eCTD4-030 in `src/open_ectd_validator/v4/package_validation.py` (`validate_pmda_jp_v4_package`). These cover extension length, archive exclusion in Modules 2-5, permitted PDF/XLSX formats, the 500 MB limit, PDF annotation detection and the submissionunit.xml SHA-256 checksum file. Regression tests are included. Their status remains `implemented_pending_ci` until the complete repository workflow passes. JP-eCTD4-031 and all message-level checks remain unimplemented.

The English checklist is explicitly provisional; the Japanese original prevails. The six checks are a pre-submission implementation based on the English reference and are not a claim of PMDA certification or parity with PMDA's submission validation tool.

The PMDA CV and OID version inventory is recorded separately in `profiles/japan_ectd_v4_0_cv_manifest.yaml`; this is source metadata, not executable CV validation. No PMDA OID values have been fabricated while the December 2026 workbook remains inaccessible.
