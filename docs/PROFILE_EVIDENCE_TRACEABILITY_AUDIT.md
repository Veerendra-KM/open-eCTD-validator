# Profile Evidence Traceability Audit

## Purpose

The profile evidence audit creates a machine-readable inventory of the evidence links declared by each authority/version profile. It is designed to expose missing source fingerprints, non-final source states, missing regulatory metadata and rules whose Python runtime handler still needs an explicit traceability mapping.

It is a governance and engineering aid. It does not prove that a cited document is authentic or current, interpret legal applicability, execute validation logic, verify test quality, or establish regulatory acceptance.

## Run the audit

Audit every installed profile:

```bash
open-ectd-profile-audit --output profile-evidence-audit.json
```

Audit one exact profile:

```bash
open-ectd-profile-audit --profile FDA-ECTD-4.0 --output fda-profile-evidence-audit.json
```

For a source checkout:

```bash
python -m open_ectd_validator.profile_evidence_audit --profile FDA-ECTD-4.0
```

The JSON report includes profile identity, source records, rule status counts, per-rule source IDs, missing evidence indicators and explicit limitations. Exit code 0 means the report was generated, not that the profile passed a compliance assessment. Exit code 2 indicates an audit invocation or profile-loading error.

## Interpretation

- `source_artifact_hash_not_pinned`: the profile has a title/version/URL reference but no SHA-256 for a local source artifact. This is an evidence gap, not proof that the source is wrong.
- `source_release_status_not_final`: source status is draft, pilot, withdrawn or unknown and needs human review.
- `regulatory_severity_missing` / `effective_date_missing`: a regulatory rule lacks criterion metadata in its profile record.
- `runtime_handler_evidence_mapping_required`: the rule is marked implemented, but its executable path is not represented by the YAML rule DSL. The runtime handler may exist in Python. A handler-to-test mapping should be added before this path is treated as fully traceable.

No rule is promoted to Verified. A zero-issue report still does not establish regulatory completeness. Human review of source content, effective dates, applicability, handler implementation, targeted tests and end-to-end evidence remains necessary.
