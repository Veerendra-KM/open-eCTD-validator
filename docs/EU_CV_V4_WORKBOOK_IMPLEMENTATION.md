# EU eCTD v4.0 Controlled Vocabularies v4 Workbook

## Source reviewed

- **Source:** EMA, EU eCTD v4.0 Controlled Vocabularies v4 workbook
- **Publication/package date recorded in workbook Index:** December 2026
- **Workbook filename supplied for this implementation:** `EU eCTD v4.0 - Controlled Vocabularies v4.xlsx`
- **Workbook SHA-256:** `f30237baee11d00779f4eced02a955ea0b3711346714ae2b26cb7b6ccc724388`
- **Worksheets:** 18 total, comprising the Index and 17 regional vocabulary worksheets
- **Rows inspected:** 990 vocabulary code rows across the 17 regional worksheets

The workbook Index also lists several controlled-vocabulary or implementation-guide resources that are delivered separately as Genericode or other package materials. The 17 worksheets in this workbook are not a complete inventory of every resource named in the Index.

## Workbook inventory

| Worksheet | Code rows |
|---|---:|
| EU Application Legal Basis | 24 |
| EU Application Reference Reason | 3 |
| EU Application Submission Type | 53 |
| EU Contact Party Role | 8 |
| EU Context of Use | 26 |
| EU CoU Keyword Definition Type | 6 |
| EU Data Classification | 3 |
| EU Document Type | 29 |
| EU Language Code | 26 |
| EU Manufactured Product Form | 694 |
| EU PI Document Type | 15 |
| EU Procedure Type | 9 |
| EU Product Category Code | 14 |
| EU Submission Mode | 4 |
| EU Submission Unit Type | 9 |
| EU Territorial Authority | 35 |
| EU Territorial Country Code | 32 |
| **Total** | **990** |

## Version observations from the Index

The December 2026 Index entries identify these updates:

| Vocabulary / resource | Code-system or resource OID | Support start | Workbook revision note |
|---|---|---|---|
| EU Application Submission Type | `2.16.840.1.113883.3.6905.1.11.3` | 2026-12 | 2 missing terms added |
| EU Context of Use | `2.16.840.1.113883.3.6905.1.17.3` | 2026-12 | Updated optional keywords |
| EU Product Category Code | `2.16.840.1.113883.3.6905.1.9.2` | 2026-12 | 2 new terms |
| EU M1 Implementation Guide | `2.16.840.1.113883.3.989.5.1.1.6.1.3` | 2026-12 | New version |
| EU-IG Controlled Vocabularies | `2.16.840.1.113883.3.989.5.1.1.6.2.4` | 2026-12 | New version |

The last two entries identify resource versions in the Index; they are not worksheet code lists. The workbook's CV package OID is `2.16.840.1.113883.3.989.5.1.1.6.2.4`.

## Implementation added

`load_eu_cv_workbook(path, version="4")` in `open_ectd_validator.v4.controlled_vocabulary` imports the regional worksheet data into the existing versioned `V4VocabularyRegistry`.

- Uses the workbook Index to identify the regional vocabulary worksheets.
- Finds each worksheet's code-system OID by the explicit `codeSystem OID` metadata label in its metadata rows, including worksheets with multiple XPATH entries.
- Reads code and description columns explicitly.
- Reads the Status column from column J for Context of Use and column D for the other regional worksheets.
- Preserves supplied status values and does not reinterpret blank or dash status cells as active.
- Stores the source filename and SHA-256 fingerprint with each loaded vocabulary.
- Uses an explicit package version argument. It does not silently select another vocabulary release.

## Scope and limitations

This change implements **offline workbook ingestion**, not full EU regional vocabulary validation. It does not yet map XML field paths to each EU code system, enforce the EU Context of Use keyword matrix, or implement the EU-specific validation criteria. The workbook's XPATH descriptions and notes are retained in the source workbook but are not yet executed as validation rules.

The EMA EU Implementation Guide v1.3 is identified as a draft in the source review. Vocabulary ingestion must not be represented as regulator-approved validation or complete EU Module 1 coverage.
