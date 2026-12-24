# Diagnostic coverage analytics

The `open_ectd_validator.diagnostic_coverage` module produces a deterministic,
machine-readable inventory of the validation-error knowledge base and optional
observed issue records.

## Python API

```python
from open_ectd_validator.diagnostic_coverage import (
    build_diagnostic_coverage_report,
    write_diagnostic_coverage_report,
)

report = build_diagnostic_coverage_report(issue_records)
write_diagnostic_coverage_report("diagnostic-coverage.json", issue_records)
```

The report includes catalogue counts by authority, eCTD version, diagnostic
status, severity and category; regulatory-rule counts by authority, version
and implementation status; and observed issue-record counts by enrichment
status, code, authority and version.

## Interpretation safeguards

- Catalogue entries are diagnostic knowledge, not executable validation rules.
- Regulatory-rule implementation status is tracked separately from diagnostic
  knowledge coverage.
- An unmapped issue record means no exact curated diagnostic entry was found.
  It does not mean that a regulatory criterion failed.
- Records without enrichment metadata are counted as `not_enriched`, not
  silently discarded.
- These metrics are not compliance scores, criterion pass rates or a substitute
  for criterion-by-criterion evidence and tests.


## Desktop knowledge explorer

The offline Validation Error Knowledge Base includes a Coverage summary tab.
It displays curated diagnostic counts by authority, eCTD version, status,
severity and category, plus regulatory-reference counts by authority, version
and implementation status. This is a catalogue view; it does not load
validation-session findings. Observed issue-record enrichment remains available
in report exports where issue records are supplied. The desktop view explicitly
states when no validation-session report is loaded.


## Observed findings in the desktop explorer

After a validation run, the main desktop window passes the current report's
structured finding records into the Validation Error Knowledge Base. Its
Coverage summary tab then displays observed findings by exact enrichment
status, diagnostic code, authority and eCTD version, along with unmapped codes.
When the explorer is opened before a validation run, the observed-record
counts are zero.

A matched record means an exact curated diagnostic-code entry was found.
An unmapped record means no exact curated entry was found. Neither status
establishes whether a regulatory criterion passed or failed. Finding severity
and regulatory criterion status remain separate from knowledge-base metadata.
