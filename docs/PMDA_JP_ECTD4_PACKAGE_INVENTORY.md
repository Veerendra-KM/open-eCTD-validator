# PMDA Japan eCTD v4.0 package inventory

**Evidence status:** official index metadata verified for v1.6.0.5; package binary and its members have not yet been inspected or hashed.  
**Latest domestic package:** v1.6.0.5, published 2026-12-18.  
**Official package index:** https://www.pmda.go.jp/int-activities/int-harmony/ich/0092.html  
**Official ZIP:** https://www.pmda.go.jp/files/000283876.zip

This inventory distinguishes public-index metadata from direct artifact inspection. The v1.6.0.5 package is the current source baseline. The repository's bundled `docs/000283350.zip` remains the older v1.6.0.4 artifact and must not be represented as v1.6.0.5.

## Components in v1.6.0.5

| Component | Official filename / folder | Version | Published / updated | Repository evidence status |
|---|---|---:|---|---|
| Package history | `JP_eCTDv4_0_Implementation_Package_History_v1_6_0_5.pdf` | v1.6.0.5 | 2026-12-18 package | Filename confirmed by index; binary pending |
| Japan Implementation Guide | `JP_eCTDv4_0_IG_v1_6_0.pdf` | 1.6.0 | 2025-03-10 | Same guide version as previous package; direct binary inspection pending |
| Japan Controlled Vocabularies | `JP_eCTDv4_CV_2026_12.xlsx` | 2026-12 | 2026-12-18 | Workbook not yet inspected |
| Japan Genericode | `JP_Genericode/` | Package release | 2026-12-18 | Member list and payloads not yet inspected |
| Japan OID listing | `JP_OID_Listing_261218.xlsx` | 2026-12-18 | 2026-12-18 | Workbook not yet inspected |
| Domestic checklist | `eCTDv4_0_国内チェック項目一覧_v1_6_0_0.pdf` | 1.6.0.0 | 2025-03-26 | Same checklist version listed; direct binary inspection pending |

## CV and OID changes confirmed by official index pages

The 2026-12 CV release records revisions to six code sets:
- JP Category Event
- JP Initial Submission Type
- JP Context of Use
- JP Substance Name Type
- JP Application
- JP Analysis Type

The OID listing published 2026-12-18 records new versions:
- JP Category Event v5
- JP Initial Submission Type v4
- JP Context of Use v5
- JP Substance Name Type v4
- JP Application v5
- JP Analysis Type v5

These are index-level change records only. Exact code values, active/inactive status, OID strings, workbook columns, Genericode member names and cross-file consistency must be established from the actual artifacts before executable mappings are changed.

Official CV page: https://www.pmda.go.jp/int-activities/int-harmony/ich/0104.html  
Official OID page: https://www.pmda.go.jp/int-activities/int-harmony/ich/0114.html

## Separate regulatory source layers

1. **Domestic implementation guide (JP IG):** technical and operational implementation instructions.
2. **Domestic checklist v1.6.0.0:** a consolidated list of operational rules specified in the guide and related materials.
3. **PMDA validation-tool operation manual:** identifies checks performed by the validation tool and PMDA submission system. This must be modelled separately from the domestic checklist.
4. **ICH eCTD v4.0 baseline:** harmonized message/schema requirements and ICH controlled vocabularies. These do not replace Japan's domestic Module 1 profile.

PMDA explicitly directs implementers to the eCTD v4 validation-tool operation manual for checks performed by its system. The domestic checklist and PMDA tool checks must not be conflated.

Official checklist: https://www.pmda.go.jp/int-activities/int-harmony/ich/0113.html  
Official validation-tool page: https://www.pmda.go.jp/int-activities/int-harmony/ich/0109.html  
Official operation manual: https://www.pmda.go.jp/files/000252245.pdf

## Work sequence

1. Obtain and inspect the official v1.6.0.5 ZIP; record archive SHA-256 and safe member inventory.
2. Extract to a controlled temporary location and hash each source artifact.
3. Compare v1.6.0.5 against bundled v1.6.0.4 at the member and content level.
4. Parse the 2026-12 CV workbook and OID workbook; verify the six revised code sets and their OID/version relationships.
5. Validate every Genericode file against its schema and reconcile it with the workbook and OID listing.
6. Inspect the package history PDF and domestic checklist PDF; transcribe exact source page, criterion ID, text, applicability and exceptions.
7. Obtain the current PMDA validation-tool manual/configuration package and map its checks independently.
8. Implement only source-backed rules with positive, negative, boundary and exception fixtures, then test through the application pipeline.

## Current blockers and boundaries

- The official v1.6.0.5 ZIP is linked by PMDA at `https://www.pmda.go.jp/files/000283876.zip`, but the artifact could not be retrieved in the current execution environment. No claim is made that its contents have been inspected.
- The checked-in `docs/000283350.zip` is v1.6.0.4 and cannot substitute for the new release.
- No exact CV values, OID strings, Genericode filenames or PMDA checklist criteria are inferred from the index summaries.
- No PMDA regulatory criterion is marked implemented from metadata-only evidence.
