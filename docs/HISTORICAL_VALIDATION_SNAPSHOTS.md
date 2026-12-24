# Historical validation snapshots and run comparisons

The desktop application stores report snapshots beside the submission review sidecar, outside the submission package. Snapshot files are local JSON and remain usable offline.

## Snapshot format

New snapshots include:
- `snapshot_schema`: `open-ectd-validation-snapshot/1.0`
- `snapshot_id`: unique local identifier
- Original report fields and findings, preserved without mutating the in-memory report

The loader continues to read legacy report snapshots that predate the schema marker. Unreadable or malformed JSON files are skipped.

## Run comparison

The history API compares adjacent reports chronologically and keeps three dimensions separate:

1. **Finding identity:** new findings, persistent findings, and findings not reproduced by the later run. Existing stable finding IDs are preferred. Imported reports without IDs use a deterministic SHA-256 fingerprint over rule, path, location, category and message.
2. **Diagnostic knowledge enrichment:** exact knowledge-base status/code transitions for persistent findings. A transition from unmapped to matched is a knowledge-base coverage change, not a validation outcome change.
3. **Profile execution:** per-rule execution status, mode and finding-count changes, when those fields are present in the reports.

A finding absent from a later run is described as not reproduced. This does not prove remediation, reviewer acceptance or regulatory acceptance. Profile execution changes are not a complete compliance determination. The comparison does not infer criterion pass/fail from diagnostic enrichment.

## Privacy and boundaries

Snapshots are stored locally beside the existing review sidecar, never inside the eCTD submission package. Reports may contain local paths and finding details, so users should treat the history directory as sensitive project data. No network service or cloud storage is required.
