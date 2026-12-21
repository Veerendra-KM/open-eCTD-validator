# PMDA Japan eCTD v4.0 package inventory

**Evidence status:** official public-index metadata verified; v1.6.0.5 archive binary not yet inspected. The repository's existing `docs/000283350.zip` is v1.6.0.4 and is stale relative to the current official release.  
**Latest domestic package:** v1.6.0.5, published 2026-11-12.  
**Official index:** https://www.pmda.go.jp/int-activities/int-harmony/ich/0092.html

This inventory deliberately records only facts visible on PMDA's official package pages. It is not a substitute for extracting and hashing the package archive.

## Components

| Component | Official filename / folder | Version | Published / updated | Current repository status |
|---|---|---:|---|---|
| Package history | `JP_eCTDv4_0_Implementation_Package_History_v1_6_0_4.pdf` | v1.6.0.5 | 2026-12-18 package | Pending archive inspection |
| Japan Implementation Guide | `JP_eCTDv4_0_IG_v1_6_0.pdf` | v1.6.0 | 2025-03-10 | Profile source recorded; content review pending |
| Japan Controlled Vocabularies | `JP_eCTDv4_CV_2026_12.xlsx` | 2026-12 | 2026-12-18 | Importer mapping pending workbook inspection |
| Japan Genericode | `JP_Genericode/` | Package release | 2026-11-12 | Existing generic importer available; files pending |
| Japan OID listing | `JP_OID_Listing_261218.xlsx` | 2026-12-18 | 2026-12-18 | OID schema and mappings pending workbook inspection |
| Domestic checklist | `eCTDv4_0_国内チェック項目一覧_v1_6_0_0.pdf` | 1.6.0.0 | 2025-03-26 | Rule transcription pending PDF inspection |

## CV and OID change history visible on PMDA's official pages

The 2026-12 CV release (published 2026-12-18) revises six code sets:
- JP Category Event (version 5)
- JP Initial Submission Type (version 4)
- JP Context of Use (version 5)
- JP Substance Name Type (version 4)
- JP Application (version 5)
- JP Analysis Type (version 5)

The 2026-11 versions of JP Terminology (Tabulation) v23 and JP Terminology (Analysis) v14 remain the latest versions listed for those two sets. The public CV page lists 14 code sets in total.

The 2026-12-18 OID listing adds the same six code-set versions above. Exact OID values, worksheet layout, row-level mappings and effective-use semantics remain pending workbook inspection.

Official CV page: https://www.pmda.go.jp/int-activities/int-harmony/ich/0104.html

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

- Archive member listing and path-safety checks against the real v1.6.0.5 archive.
- Replacement of the repository's stale v1.6.0.4 ZIP with the official v1.6.0.5 archive and SHA-256 fingerprinting.
- SHA-256 fingerprints of the archive and each extracted component.
- Exact worksheet names, column mappings, OID/code-set crosswalks and Genericode file-to-code-set mapping.
- Checklist rule IDs and precise requirement text.
- Regression fixtures derived from actual PMDA examples.

No PMDA validation criterion should be marked implemented from this index-only inventory.
