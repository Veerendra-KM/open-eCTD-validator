# Historical run analytics workspace

The Visual Analytics workspace includes a **Run history insights** tab backed by local validation report snapshots.

It reports three independent dimensions:

1. **Finding deltas between adjacent runs:** new, persistent and not-reproduced findings. Finding identity prefers the stable finding ID and otherwise uses a deterministic fingerprint of rule, path, location, category and message.
2. **Diagnostic knowledge coverage per run:** exact enrichment statuses recorded on findings, including matched, unmapped and not-recorded. This is catalogue-enrichment coverage, not a regulatory criterion pass rate.
3. **Profile execution per run:** counts of executed, not-evaluable, not-implemented, not-recorded and other recorded statuses.

The adjacent-run table separately reports the number of diagnostic enrichment transitions and profile execution changes. These transitions are not added to or subtracted from finding totals.

## Interpretation safeguards

- A finding absent from a later run is described as **not reproduced**, not proven remediated, accepted or resolved.
- A diagnostic status change from unmapped to matched is a knowledge-base coverage change. It does not change the finding itself or a regulatory criterion outcome.
- Profile execution counts reflect only profile data recorded in each report. Missing execution metadata is not evidence that a rule passed.
- The operational quality indicator remains distinct from regulatory compliance and authority acceptance.

## Data source and privacy

The workspace reads the existing local report history. It does not send report content to a service or inspect source documents again. Report snapshots can contain local paths and finding details; protect the local history directory accordingly.
