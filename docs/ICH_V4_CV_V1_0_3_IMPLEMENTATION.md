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


## Context of Use Keyword Type uniqueness (eCTD4-072)

The evaluator resolves the type of each keyword attached to a Context of Use,
then reports a second occurrence of that type within the same Context of Use.
The comparison is by resolved Keyword Type, not by the keyword's value or its
code/codeSystem pair. This catches distinct sender-defined values assigned to
the same type. ICH controlled-vocabulary OIDs resolve through the selected
CV package; sender-defined values resolve through the application's
keywordDefinition/value/item code and codeSystem pair.

Different types may coexist in one Context of Use, and the same type may be
used once in each of multiple Context of Use elements. Unknown or regional
code systems are ignored by this ICH-only evaluator rather than guessed.
Consequently, eCTD4-072 is marked partial pending authority-specific vocabulary
mappings and is skipped when no CV package is supplied.


## Study Id and Study Title format (eCTD4-073)

The evaluator enforces the ICH Implementation Guide section 9.2.18.5.1
`studyID_$studyTitle` structure: exactly one `_$` separator, with a
non-empty Study ID on the left and a non-empty Study Title on the right.
Spaces inside the title are accepted. The submitted display name is not
rewritten or normalized. Missing displayName values remain the responsibility
of eCTD4-058, and multiple value.item elements remain the responsibility
of eCTD4-057.
