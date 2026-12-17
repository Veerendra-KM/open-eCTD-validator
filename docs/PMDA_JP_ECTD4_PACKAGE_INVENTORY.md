# PMDA Japan eCTD v4.0 package inventory

**Evidence status:** public-index metadata verified; package binaries not yet inspected.  
**Latest domestic package:** v1.6.0.4, published 2026-11-12.  
**Official index:** https://www.pmda.go.jp/int-activities/int-harmony/ich/0092.html

This inventory deliberately records only facts visible on PMDA's official package pages. It is not a substitute for extracting and hashing the package archive.

## Components

| Component | Official filename / folder | Version | Published / updated | Current repository status |
|---|---|---:|---|---|
| Package history | `JP_eCTDv4_0_Implementation_Package_History_v1_6_0_4.pdf` | v1.6.0.4 | 2026-11-12 package | Pending archive inspection |
| Japan Implementation Guide | `JP_eCTDv4_0_IG_v1_6_0.pdf` | v1.6.0 | 2025-03-10 | Profile source recorded; content review pending |
| Japan Controlled Vocabularies | `JP_eCTDv4_CV_2026_11.xlsx` | 2026-11 | 2026-11-12 | Importer mapping pending workbook inspection |
| Japan Genericode | `JP_Genericode/` | Package release | 2026-11-12 | Existing generic importer available; files pending |
| Japan OID listing | `JP_OID_Listing_261112.xlsx` | 2026-11-12 | 2026-11-12 | OID schema and mappings pending workbook inspection |
| Domestic checklist | `eCTDv4_0_国内チェック項目一覧_v1_6_0_0.pdf` | 1.6.0.0 | 2025-03-26 | Rule transcription pending PDF inspection |

## CV change history visible on PMDA's CV page

The 2026-11 release records changes to:
- JP Terminology (Tabulation)
- JP Terminology (Analysis)

The page lists 14 code sets. The two terminology sets are version 23 and version 14 respectively. The other listed code-set versions are: JP Submission Unit 3; JP Category Event 4; JP Initial Submission Type 3; JP Context of Use 4; JP Submission 3; JP Product Category 4; JP Substance Name Type 3; JP Application 4; JP Application Reference Reason 3; JP Study Data Category 3; JP Analysis Type 4; JP Japanese Character Code 4.

Official CV page: https://www.pmda.go.jp/int-activities/int-harmony/ich/0104.html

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

No PMDA validation criterion should be marked implemented from this index-only inventory.
