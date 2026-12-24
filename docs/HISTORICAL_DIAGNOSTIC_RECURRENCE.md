# Historical diagnostic recurrence intelligence

The desktop Run history insights workspace now aggregates diagnostic enrichment across saved validation reports.

## Matched diagnostic recurrence

For findings whose `diagnostic_knowledge.status` is exactly `matched`, the workspace groups occurrences by the exact curated diagnostic code and reports:
- Total occurrences across saved reports.
- Number and ordinal positions of runs in which the code appeared.
- First and last observed report timestamps.
- Curated title, category and knowledge-base severity.

The code is not normalized, fuzzily matched or inferred from message text. The counts describe observed finding records in the loaded report history, not unique root causes or regulatory criterion failures.

## Unmapped requested-code recurrence

For records explicitly marked `unmapped`, the workspace separately aggregates the exact `requested_code`. These rows are potential knowledge-base coverage gaps. They are not treated as validated diagnostic definitions, and no mapping is proposed automatically.

## Interpretation boundaries

- A recurring diagnostic code does not prove the same underlying issue persisted; findings may arise in different files or contexts.
- A change in knowledge-base matching does not change the original validation finding or a regulatory criterion result.
- Knowledge severity is descriptive catalogue metadata, not criterion severity.
- Run counts are based on the report snapshots available to the workspace. Missing historical reports are not reconstructed.
- This feature is descriptive analytics only. It does not activate validation rules or predict authority acceptance.
