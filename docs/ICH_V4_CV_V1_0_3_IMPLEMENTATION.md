# ICH eCTD v4.0 CV Package v1.0.3 implementation

## Context of Use keyword matrix

Source: ICH_eCTDv4_0_CV_v7.xlsx, sheet `ICH Context of Use`, active code rows,
column `Keyword Type that can be applied to this CoU (R=required, O=optional)`.
The importer retains the required/optional distinction for each active heading.
Retired headings are not loaded into the executable matrix.

### Keyword type resolution

1. For an externally controlled keyword, the keyword code-system OID identifies
   the ICH vocabulary. The package maps the vocabulary OID to its keyword type.
2. For a sender-defined keyword, the keyword code and code-system pair must match
   the code and code-system pair in an application's keywordDefinition value item.
3. The keywordDefinition code is interpreted as a keyword type only when its
   code-system OID matches the ICH Keyword Definition Type vocabulary.

### Executed rules

- `eCTD4-070`: report each required keyword type absent from an ICH Context of Use.
- `eCTD4-071`: report a resolved keyword type not permitted by the ICH heading matrix.

Unknown OIDs and regional code systems are not guessed from code text. They are
left to regional validation. Therefore, these rules are partial for messages
containing regional headings or unresolved external vocabularies.

### Important boundaries

- This implementation uses the CV v1.0.3 workbook (Code List v7.0).
- It does not load regional Module 1 heading-to-keyword matrices.
- It does not claim complete ICH or regional eCTD v4.0 conformance.
- Matrix validation requires the official CV package ZIP and parses the workbook
  locally with openpyxl; no network access is required.
