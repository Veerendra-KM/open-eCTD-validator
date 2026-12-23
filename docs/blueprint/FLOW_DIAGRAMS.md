# Validator Workflow Diagrams

**Purpose:** A visual companion to the [Engineering Blueprint](README.md). These diagrams explain the intended architecture and evidence gates across package intake, profile selection, rule execution, review and release.

> **Status convention:** These are engineering workflow diagrams. A path shown here is not a claim that every node is implemented. Refer to the [Master Feature Register](../MASTER_FEATURE_REGISTER.md), [Regulatory Profile Registry](../REGULATORY_PROFILE_REGISTRY.md), and [FDA Readiness and Gap Register](../FDA_READINESS_AND_GAP_REGISTER.md) for implementation status. A blocked or not-evaluable result must never be converted to pass.

## 1. End-to-end package processing

```mermaid
flowchart TD
    A[Operator selects package folder] --> B[Read-only file inventory]
    B --> C[Identify sequences and package metadata]
    C --> D[Parse XML and capture parse diagnostics]
    D --> E[Build normalized message and document model]
    E --> F[Resolve exact authority and version profile]
    F --> G{Profile is registered and selected explicitly?}
    G -->|No| H[Run generic checks only or stop]
    G -->|Yes| I[Evaluate profile prerequisites]
    H --> J[Execute eligible generic checks]
    I --> K{Required schema, CV, source and history available?}
    K -->|No| L[Record blocked or not-evaluable checks]
    K -->|Yes| M[Execute eligible profile rules]
    J --> N[Aggregate execution evidence]
    L --> N
    M --> N
    N --> O[Findings plus rule execution ledger]
    O --> P[Reviewer workflow and reports]
```

## 2. Profile resolution and rule dispatch

```mermaid
flowchart TD
    A[User selects authority, region and eCTD version] --> B[Resolve exact registry profile ID]
    B --> C{Exact profile exists?}
    C -->|No| D[Do not infer or silently substitute a profile]
    C -->|Yes| E[Load pinned source and package manifest]
    E --> F[Check profile status and effective-date applicability]
    F --> G{Profile permitted for this run?}
    G -->|No| H[Explain unavailable or provisional scope]
    G -->|Yes| I[Load shared ICH core services where applicable]
    I --> J[Load authority-specific adapter]
    J --> K[Build applicable rule set]
    K --> L[Check each rule prerequisite]
    L --> M{Prerequisites satisfied?}
    M -->|No| N[Blocked, skipped or not-evaluable with reason]
    M -->|Yes| O[Execute rule handler]
    N --> P[Unified result aggregation]
    O --> P
```

## 3. Keep eCTD v3.2.2 and v4.0 semantics separate

```mermaid
flowchart TD
    A[Parsed submission input] --> B{Selected eCTD version}
    B -->|v3.2.2| C[Read index.xml and leaf lifecycle operations]
    C --> D[Resolve New, Replace, Append and Delete references]
    D --> E[Build v3 sequence-history model]
    B -->|v4.0| F[Parse message, Submission and Document elements]
    F --> G[Resolve Context of Use and Document references]
    G --> H[Load ICH v4 vocabulary and message semantics]
    H --> I[Build v4 message/history model]
    E --> J[Version-specific rule dispatch]
    I --> J
    J --> K[Shared reporting and evidence envelope]
    L[Cross-version assumptions] -.-> M[Prohibited: no implicit semantic conversion]
```

## 4. FDA sample archive inspection and inventory

```mermaid
flowchart TD
    A[Operator supplies FDA sample ZIP] --> B[Fingerprint archive bytes]
    B --> C[Inspect ZIP central directory]
    C --> D{Archive passes safety checks?}
    D -->|No| E[Reject unsafe archive and record issue]
    D -->|Yes| F[Enumerate members and fingerprint each]
    F --> G[Locate submissionunit.xml]
    G --> H[Parse declarations and message metadata]
    H --> I{XML parse succeeds?}
    I -->|No| J[Retain parse error and source path]
    I -->|Yes| K[Preserve every Submission declaration]
    J --> L[Build inspection inventory]
    K --> L
    L --> M[Export deterministic JSON inventory]
    M --> N[Attach family evidence and source locators]
    N --> O{Message-level lifecycle evidence sufficient?}
    O -->|No| P[Keep lifecycle classification not evaluable]
    O -->|Yes| Q[Send interpretation for separate source review]
    P --> R[Do not infer criterion 562 mapping]
    Q --> R
```

**Current evidence boundary:** the archive inspector and deterministic JSON exporter are implemented, but the official FDA forward-compatibility archive has not yet been acquired and inspected in this development thread. The empty sample inventory is pending acquisition, not evidence that the archive contains zero samples.

## 5. FDA criterion 562 and 563 evidence gates

```mermaid
flowchart TD
    A[Admit application history] --> B[Verify source XML, identity and schema]
    B --> C[Confirm reviewer decision and admission ledger]
    C --> D[Attest history population completeness]
    D --> E[Parse each Submission declaration]
    E --> F[Preserve application, sequence, message and identifier aliases]
    F --> G[Resolve activity-start semantics from authoritative source]
    G --> H{Normative mapping and message evidence available?}
    H -->|No| I[562 remains not evaluable]
    H -->|Yes| J[Evaluate unique activity-start identifier]
    J --> K[Evaluate same identifier across activity sequences]
    K --> L[Record separate 562 and 563 outcomes]
    I --> M[Evidence ledger and report]
    L --> M
```

**Important:** the declaration ledger is groundwork, not a completed 562 evaluator. A test-type label, a guessed Submission Unit Type mapping, or criterion 560's separate one-time uniqueness rule cannot substitute for authoritative activity-start semantics. Criterion 563 also requires a complete and correctly grouped activity population.

## 6. Controlled vocabulary package loading

```mermaid
flowchart TD
    A[Operator selects local official CV ZIP] --> B[Fingerprint package]
    B --> C[Validate expected package inventory]
    C --> D[Inspect workbook and Genericode members]
    D --> E[Read list identity, version, OID and codes]
    E --> F[Compare against pinned profile manifest]
    F --> G{Package identity and structure acceptable?}
    G -->|No| H[Reject or mark dependent checks unavailable]
    G -->|Yes| I[Register exact vocabulary release]
    I --> J[Resolve code by authority, list, release and code system]
    J --> K{Code present and active?}
    K -->|Yes| L[Provide vocabulary evidence to rule]
    K -->|No| M[Return precise invalid, retired or unresolved state]
    L --> N[Attach package fingerprint to execution record]
    M --> N
```

## 7. Finding triage, reviewer decisions and report comparison

```mermaid
flowchart TD
    A[Rule engine emits finding] --> B[Create deterministic diagnostic fingerprint]
    B --> C[Persist immutable finding evidence]
    C --> D[Load reviewer sidecar]
    D --> E{Existing reviewer decision?}
    E -->|No| F[Default status Open]
    E -->|Yes| G[Display current reviewer status]
    F --> H[Reviewer adds comment or decision]
    G --> H
    H --> I[Store reviewer identity, rationale and timestamp]
    I --> J[Generate report copy with reviewer metadata]
    J --> K[Compare with prior run]
    K --> L[Classify new, persistent or absent findings]
    L --> M[Export JSON, CSV and HTML]
    C --> N[Analytics from finding and execution records]
    I -.-> O[Reviewer decision remains separate from finding]
```

## 8. Rule change impact and regression promotion

```mermaid
flowchart TD
    A[New or revised authority source] --> B[Capture version, date, URL and digest]
    B --> C[Compare source release and rule text]
    C --> D[Identify affected profile and criteria]
    D --> E[Create impact review record]
    E --> F[Reviewer approves interpretation]
    F --> G[Update rule mapping and implementation]
    G --> H[Add positive, negative and boundary fixtures]
    H --> I[Unit and package tests]
    I --> J[Application pipeline tests]
    J --> K[Full CI on exact proposed commit]
    K --> L{All checks pass and evidence reviewed?}
    L -->|No| M[Fix, defer or retain blocked status]
    L -->|Yes| N[Merge with exact-head protection]
    N --> O[Post-merge main CI]
    O --> P{Post-merge CI passes?}
    P -->|No| Q[Investigate regression and correct]
    P -->|Yes| R[Record verified commit and evidence]
```

## 9. Release and capability status control

```mermaid
stateDiagram-v2
    [*] --> Planned
    Planned --> InProgress: work starts
    InProgress --> Implemented: code exists
    Implemented --> Partial: known scope limitation
    Implemented --> EvidenceReview: tests and source mapped
    Partial --> EvidenceReview: additional scope completed
    EvidenceReview --> Verified: all promotion gates pass
    EvidenceReview --> Blocked: source or evidence missing
    Blocked --> InProgress: blocker resolved
    EvidenceReview --> NotEvaluable: runtime evidence insufficient
    NotEvaluable --> InProgress: missing evidence supplied
    Verified --> EvidenceReview: source or implementation changes
```

A documentation or diagram update does not increase the product capability count. A capability is only promoted when its implementation, targeted tests, merged-main state and applicable CI evidence are linked in the feature register.

## Related controlled records

- [Engineering Blueprint Hub](README.md)
- [Blueprint Overlay](../BLUEPRINT_OVERLAY.md)
- [Master Feature Register](../MASTER_FEATURE_REGISTER.md)
- [Regulatory Profile Registry](../REGULATORY_PROFILE_REGISTRY.md)
- [FDA Readiness and Gap Register](../FDA_READINESS_AND_GAP_REGISTER.md)
- [FDA 562/563 implementation specification](../FDA_562_563_IMPLEMENTATION_SPEC.md)
