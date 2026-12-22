# PMDA Japan eCTD v4.0 package inventory

**Evidence status:** v1.6.0.5 public-index metadata verified; package binary remains inaccessible to the current execution environment and has not been inspected.  
**Latest domestic package:** v1.6.0.5, published 2026-12-18.  
**Official index:** https://www.pmda.go.jp/int-activities/int-harmony/ich/0103.html  
**Official Japanese ZIP:** https://www.pmda.go.jp/files/000283876.zip  
**Official English ZIP:** https://www.pmda.go.jp/files/000283877.zip  
**Repository-bundled prior package:** `docs/000283350.zip` (v1.6.0.4; do not treat as v1.6.0.5).

This inventory deliberately records only facts visible on PMDA's official package pages. It is not a substitute for extracting and hashing the package archive.

## Components

| Component | Official filename / folder | Version | Published / updated | Current repository status |
|---|---|---:|---|---|
| Package history | `JP_eCTDv4_0_Implementation_Package_History_v1_6_0_5.pdf` | v1.6.0.4 | 2026-12-18 package | Pending archive inspection |
| Japan Implementation Guide | `JP_eCTDv4_0_IG_v1_6_0.pdf` | v1.6.0 | 2025-03-10 | Profile source recorded; content review pending |
| Japan Controlled Vocabularies | `JP_eCTDv4_0_CV_2026_12.xlsx` | 2026-12 | 2026-12-18 | Importer mapping pending workbook inspection |
| Japan Genericode | `JP_Genericode/` | Package release | 2026-12-18 | Existing generic importer available; files pending |
| Japan OID listing | `JP_OID_Listing_261218.xlsx` | 2026-12-18 | 2026-12-18 | OID schema and mappings pending workbook inspection |
| Domestic checklist | `eCTDv4_0_国内チェック項目一覧_v1_6_0_0.pdf` | 1.6.0.0 | 2025-03-26 | Rule transcription pending PDF inspection |

## CV change history visible on PMDA's CV page

The 2026-12 release records changes to:
- JP Terminology (Tabulation)
- JP Terminology (Analysis)

The 2026-11 code-set detail above is retained only as historical v1.6.0.4 context and must not be assumed unchanged in v1.6.0.5. The current package index identifies the v1.6.0.5 workbook as `JP_eCTDv4_0_CV_2026_12.xlsx`, Genericode directory `JP_Genericode/`, and OID workbook `JP_OID_Listing_261218.xlsx`.

Official CV page: https://www.pmda.go.jp/int-activities/int-harmony/ich/0104.html

## Important distinction

PMDA describes the domestic checklist as a list of operational rules specified in the implementation guide and related materials. The package page separately directs implementers to the eCTD v4 validation-tool operation manual for validation checks performed by PMDA's submission system. These must be modelled as separate sources and rule families, not conflated.

Checklist page: https://www.pmda.go.jp/int-activities/int-harmony/ich/0113.html

## v1.6.0.5 source-index confirmation\n\nThe official PMDA package index identifies the v1.6.0.5 components as follows:\n- History PDF: `JP_eCTDv4_0_Implementation_Package_History_v1_6_0_5.pdf`.\n- JP IG: `JP_eCTDv4_0_IG_v1_6_0.pdf` (guide remains v1.6.0).\n- CV workbook: `JP_eCTDv4_0_CV_2026_12.xlsx`.\n- Genericode directory: `JP_Genericode/`.\n- OID workbook: `JP_OID_Listing_261218.xlsx`.\n- Domestic checklist: `eCTDv4_0_国内チェック項目一覧_v1_6_0_0.pdf` (listed as v1.6.0.0, 2025-03-10).\n\nThe index explicitly separates operational checklist rules from PMDA submission-system validation checks, which are documented in the separate eCTD v4 validation-tool manual. Keep those rule families separate.\n\n## Work that can proceed before archive access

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

No PMDA validation criterion should be marked implemented from this index-only inventory. The current environment could not download either official ZIP, so archive member paths, hashes, workbook worksheets, OID mappings and v1.6.0.5 change details remain unverified.
