# PMDA Japan eCTD v4.0 package inventory

**Evidence status:** official public-index metadata verified; v1.6.0.5 archive binary not yet inspected. The repository's existing `docs/000283350.zip` is v1.6.0.4 and is stale relative to the current official release.  
**Latest domestic package:** v1.6.0.5, published 2026-12-18.  
**Official index:** https://www.pmda.go.jp/int-activities/int-harmony/ich/0092.html

This inventory deliberately records only facts visible on PMDA's official package pages. It is not a substitute for extracting and hashing the package archive.

## Components

| Component | Official filename / folder | Version | Published / updated | Current repository status |
|---|---|---:|---|---|
| Package history | `JP_eCTDv4_0_Implementation_Package_History_v1_6_0_5.pdf` | v1.6.0.5 | 2026-12-18 package | Pending archive inspection |
| Japan Implementation Guide | `JP_eCTDv4_0_IG_v1_6_0.pdf` | v1.6.0 | 2025-03-10 | Profile source recorded; content review pending |
| Japan Controlled Vocabularies | `JP_eCTDv4_CV_2026_12.xlsx` | 2026-12 | 2026-12-18 | Importer mapping pending workbook inspection |
| Japan Genericode | `JP_Genericode/` | Package release | 2026-12-18 | Existing generic importer available; files pending |
| Japan OID listing | `JP_OID_Listing_261218.xlsx` | 2026-12-18 | 2026-12-18 | OID schema and mappings pending workbook inspection |
| Domestic checklist | `eCTDv4_0_国内チェック項目一覧_v1_6_0_0.pdf` | 1.6.0.0 | 2025-03-26 | Rule transcription pending PDF inspection |

## Legacy bundled archive member audit (v1.6.0.4)

The repository's current docs/000283350.zip was inspected at the ZIP central-directory level. It is a 2,600,801-byte archive with 23 entries (21 files and 2 directories). The listing below records uncompressed member sizes and ZIP CRC-32 values; it does not claim that PDF, workbook or XML payloads were parsed or semantically validated.

| Member (relative to archive root) | Uncompressed bytes | ZIP CRC-32 |
|---|---:|---|
| eCTDv4_0_国内チェック項目一覧_v1_6_0_0.pdf | 1,012,868 | 408aa9a6 |
| JP_eCTDv4_0_CV_2026_11.xlsx | 52,033 | bef3cf45 |
| JP_eCTDv4_0_IG_v1_6_0.pdf | 1,328,608 | 8d994cde |
| JP_eCTDv4_0_Implementation_Package_History_v1_6_0_4.pdf | 258,363 | 4cb52e2c |
| JP_Genericode/genericode.xsd | 54,826 | 807ed1ea |
| JP_Genericode/jp-japanese-character-code.gc_v4.xml | 3,922 | 4177cbdf |
| JP_Genericode/JP_CL1-submission-unit.gc_v3.xml | 2,792 | 606b4f38 |
| JP_Genericode/JP_CL10-study-data-category.gc_v3.xml | 3,712 | b7220d5e |
| JP_Genericode/JP_CL11-analysis-type.gc_v4.xml | 4,641 | c73bf6b9 |
| JP_Genericode/JP_CL14-terminology(tabulation).gc_v23.xml | 30,099 | 4958e797 |
| JP_Genericode/JP_CL15-terminology(analysis).gc_v14.xml | 13,540 | 94fd72be |
| JP_Genericode/JP_CL2-category-event.gc_v4.xml | 4,912 | ab42495e |
| JP_Genericode/JP_CL3-initial-submission-type.gc_v3.xml | 4,173 | 3ded73e4 |
| JP_Genericode/JP_CL4-context-of-use.gc_v4.xml | 60,928 | 5d51d848 |
| JP_Genericode/JP_CL5-submission.gc_v3.xml | 3,145 | a65eca34 |
| JP_Genericode/JP_CL6-product-category.gc_v4.xml | 12,967 | 037353b4 |
| JP_Genericode/JP_CL7-substance-name-type.gc_v3.xml | 3,102 | 41f7bf22 |
| JP_Genericode/JP_CL8-application.gc_v4.xml | 3,223 | b47ebea6 |
| JP_Genericode/JP_CL9-application-reference-reason.gc_v3.xml | 2,953 | 8399f888 |
| JP_Genericode/JP_eCTD_Codelist.xsl | 16,321 | 3ea35269 |
| JP_OID_Listing_261112.xlsx | 21,667 | 395433c6 |

This confirms the bundled ZIP is the November 2026 v1.6.0.4 package, not the current December 2026 v1.6.0.5 release. CRC-32 is an archive-integrity field, not a cryptographic provenance hash. SHA-256 fingerprints and payload-level parsing remain pending.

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
