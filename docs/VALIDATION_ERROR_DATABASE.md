# Validation Error Database

The repository includes a versioned, offline JSON knowledge base at
`src/open_ectd_validator/data/validation_error_database.json`. The loader and
query API are in `open_ectd_validator.validation_error_database`.

## What is stored

- **Diagnostics:** stable diagnostic code, plain-language description,
  category, severity, lifecycle status, detection stage, affected authority
  and eCTD-version scope, remediation guidance, source references and
  implementation references.
- **Regulatory rule references:** authority criterion ID, severity,
  effective date, implementation status, source links and an explicit
  interpretation boundary.

Diagnostic records document errors the application can emit. Regulatory
references are a separate index and do not imply the corresponding criterion
is executable. For example, FDA US-eCTD4-562 and -563 are indexed with their
effective date and remain `not_implemented_not_evaluable`; this database
does not infer activity start/continuation semantics or promote either rule.

## Python API

```python
from open_ectd_validator.validation_error_database import (
    load_validation_error_database,
)

database = load_validation_error_database()
diagnostic = database.get_diagnostic("UNSAFE_ARCHIVE_PATH")
fda_xml_diagnostics = database.search_diagnostics(
    authority="FDA",
    ectd_version="4.0",
    category="xml_structure",
)
criterion = database.get_regulatory_rule("US-eCTD4-562")
```

The loader validates the schema, required fields, allowed severities/statuses
and duplicate IDs. Search uses exact scope filters and case-insensitive text
matching. No network access is required.

## Governance

- Keep diagnostic codes stable; add a new code rather than silently changing
  the meaning of an existing code.
- Pin regulatory source versions, effective dates and artifact fingerprints
  before adding criterion-specific semantics.
- Distinguish a diagnostic severity from a regulatory criterion severity.
- Never convert `not_evaluable`, blocked, skipped or unimplemented rules into
  passes.
- Add positive, negative and boundary tests for every new diagnostic mapping.
- Treat remediation text as operator guidance, not an automatic dossier edit.

This is the first curated database increment, not an exhaustive catalogue of
all FDA, EMA, Health Canada, TGA, PMDA or ICH errors. Future entries should be
added only when their source and implementation mapping are traceable.


## Desktop application explorer

Open **Validation error knowledge base** from the main desktop window. The diagnostic tab supports free-text search and catalogue-driven filters for authority, eCTD version, category and severity. Selecting a row displays its description, detection stage, remediation, source references and implementation references. The regulatory-reference tab is deliberately separate and displays implementation status and interpretation boundaries. It is an offline reference workspace, not an additional rule executor.


## Diagnostic enrichment in FDA sample inventories

FDA sample archive inventory schema **1.1** adds an `issue_diagnostics`
collection. Each archive issue is linked to the knowledge base by exact,
case-sensitive diagnostic code. A matched entry carries the catalogue title,
description, severity, scope, remediation, source references and
implementation references. Unknown codes are retained with
`match_status: "unmapped"` and a null diagnostic. No fuzzy matching or
severity inference is performed.

The original `issues` array is unchanged. Diagnostic severity remains
catalogue metadata and is not converted into a regulatory criterion severity.
The enrichment is descriptive only and does not execute additional rules.
