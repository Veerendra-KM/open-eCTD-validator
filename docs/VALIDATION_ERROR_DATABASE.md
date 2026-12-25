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

The catalogue is an evolving curated database, not an exhaustive catalogue of
all FDA, EMA, Health Canada, TGA, PMDA or ICH errors. Version 2026.12.25.8 contains 47 curated diagnostic entries. PDF navigation
diagnostics now separately document missing package-relative targets, unreadable
targets, unresolved local destinations, chained multiple actions and external
web/email URI hyperlinks. These entries document scoped pre-checks for FDA
US-eCTD4-546 through -550; they do not claim full PDF viewer interoperability
or replace the FDA criterion source. Future entries should be added only when their source and
implementation mapping are traceable.


## Desktop application explorer

Open **Validation error knowledge base** from the main desktop window. The diagnostic tab supports free-text search and catalogue-driven filters for authority, eCTD version, category and severity. Selecting a row displays its description, detection stage, remediation, source references and implementation references. The regulatory-reference tab is deliberately separate and displays implementation status and interpretation boundaries. It is an offline reference workspace, not an additional rule executor.

## Finding enrichment bridge

The report analysis pipeline attaches a diagnostic_knowledge object to each finding. Matching is exact-code only: an explicit diagnostic_code takes precedence; otherwise rule_id is compared exactly with a knowledge-base diagnostic code. No message-text, prefix or fuzzy matching is performed.

Matched records expose the knowledge-base description, remediation, implementation references and descriptive knowledge severity. These values are additive metadata: the bridge does not overwrite finding severity, rule ID, category, message or recommendation. Knowledge severity is not substituted for regulatory criterion severity. Unmatched findings are explicitly marked unmapped rather than assigned guessed guidance.

Regulatory rule references remain separate. This bridge does not activate FDA US-eCTD4-562 or -563 and does not change rule execution status. Tests cover exact matching, explicit-code precedence, near-match rejection, preservation of original fields and report-pipeline integration.


## v3.2.2 lifecycle issue enrichment

The sequence-history report enriches its structured `issues` records using the
same exact-code bridge. The database includes internal diagnostic entries for
missing/unreadable sequence indexes, unsupported lifecycle operations, unsafe
or missing hrefs, duplicate active paths, unresolved/ambiguous modified-file
references and missing/unsafe document files. Each issue retains its original
`code`, `severity`, message and contextual fields; `diagnostic_knowledge`
adds the matched description and remediation. The entries are explicitly
internal diagnostics, not ICH or regional regulatory criteria. The v3.2.2
sequence-history adapter remains separate from eCTD v4.0 Context of Use
semantics.


## eCTD v4.0 activity-history issue enrichment

The FDA v4.0 Submission-activity projection exposes `issue_records`, a
serializable view of its structured history and activity issues. Each record
retains its original code, message, sequence number and message ID. The
`diagnostic_knowledge` field is added through exact-code matching only.
Unmapped codes remain explicitly unmapped. The v4.0 entries describe internal
history and identity diagnostics, not FDA validation criteria.

This enrichment does not alter the projection's `evaluable` decision and
does not activate FDA US-eCTD4-562 or -563. Activity evaluation continues to
require admitted complete history and an unambiguous projection.


## eCTD v4.0 package finding records

`V4PackageFinding.issue_record` exposes a serializable issue record for
ICH and PMDA package pre-check findings. It preserves the original `rule_id`,
severity, category, message and path, then adds `diagnostic_knowledge` through
the shared exact-code enrichment bridge. Regulatory rule IDs are not treated
as internal diagnostic codes: where no exact curated diagnostic entry exists,
the record is explicitly marked `unmapped`. No rule identifier, severity or
regulatory status is inferred from message text or a similar-looking code.

## Diagnostic enrichment in FDA sample inventories

FDA sample archive inventory schema **1.1** adds an `issue_diagnostics`
collection. Each archive issue is linked to the offline knowledge base by
exact diagnostic code. A matched entry carries the diagnostic title,
description, category, knowledge severity, lifecycle status, detection stage,
remediation, source references and implementation references. Unknown codes
are retained with `match_status: "unmapped"` and a null diagnostic. No fuzzy
matching or severity inference is performed.

The existing `issues` collection and its additive `diagnostic_knowledge`
metadata remain intact. The separate `issue_diagnostics` collection provides
a compact index with the issue's original array index and code. Knowledge-base
severity remains descriptive diagnostic metadata, not regulatory criterion
severity. This enrichment does not execute additional rules or alter archive
inspection outcomes.


The catalogue includes `PDF_LINK_DESTINATION_UNRESOLVED` for the scoped FDA US-eCTD4-548 local hyperlink destination check. This knowledge-base entry documents the emitted diagnostic and does not imply that all PDF viewer navigation behavior is tested.


The catalogue also includes `PDF_LINK_MULTIPLE_ACTIONS` for the scoped FDA US-eCTD4-549 PDF hyperlink action-chain check.

The catalogue also includes `PDF_EXTERNAL_HYPERLINK` for the scoped FDA US-eCTD4-550 URI-action check. It documents external web/email URI links, including URI actions nested in `/Next` chains; internal navigation and package-relative remote-file actions are excluded.


The catalogue also includes `PDF_INACTIVE_HYPERLINK` for the scoped FDA US-eCTD4-551 check. It identifies Link annotations with neither a direct destination nor an action dictionary; unresolved destinations are left to US-eCTD4-548.


The catalogue also includes `PDF_NON_RELATIVE_HYPERLINK` for the scoped FDA US-eCTD4-552 absolute GoToR file-target check. It distinguishes absolute file locations from package-relative remote targets and external web/email URI actions.


The catalogue includes `PDF_LINK_ZOOM_NOT_INHERITED` for the scoped FDA US-eCTD4-553 PDF link destination zoom check.
