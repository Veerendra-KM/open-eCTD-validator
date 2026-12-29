# Open eCTD Validator

An independent, offline-first desktop application for inspecting eCTD submission packages and running transparent, profile-driven checks.

> **Project status:** version 0.4.0 development milestone. This project is not affiliated with or endorsed by Lorenz Life Sciences, FDA, EMA, Health Canada, or any other regulator. It does not claim parity with commercial validation products or complete regulatory validation coverage.

## About

**Open eCTD Validator (eValidator)** is an independent, open-source project for inspecting electronic Common Technical Document (eCTD) submission packages and performing transparent, profile-driven validation pre-checks. It is designed for regulatory operations, publishing teams, submission publishers, quality reviewers and developers who need an inspectable local tool to examine submission structure, selected regulatory requirements, findings and review history.

The project combines a Python validation engine with a PySide6 desktop application and command-line entry point. It is intended to help users:
- Inventory eCTD package contents and inspect XML, sequence indexes, document references and selected lifecycle relationships.
- Run generic structural checks and selected authority/version-specific checks where the required profile, source package and evidence are available.
- Review findings with rule identifiers, affected paths, technical details, diagnostic knowledge and remediation guidance.
- Compare validation reports, inspect recurring diagnostic patterns, manage reviewer decisions and export JSON, CSV and HTML results.
- Explore regulatory knowledge, controlled vocabularies, implementation status and candidate change impacts without silently converting incomplete evidence into a pass.

The project is developed as a **free, offline-first and independently inspectable alternative for scoped submission checks**. It is not a replacement for official authority validation systems, a guarantee of submission acceptance, or a claim of parity with commercial eCTD validators. The current implementation is incremental: eCTD v3.2.2 and v4.0 coverage, as well as FDA, EU, PMDA, TGA and Health Canada regional coverage, varies by profile and criterion. Each check must be interpreted within its documented scope; unsupported, ambiguous or evidence-dependent checks must remain not implemented, blocked or not evaluable.

The application is built primarily with Python, lxml, PySide6, PyYAML, openpyxl and pypdf. It is distributed under the MIT License. See [Quick start](#quick-start), [Validation profiles](#validation-profiles), [Not yet implemented](#not-yet-implemented), [Safety and scope](#safety-and-scope), the [Master Feature Register](docs/MASTER_FEATURE_REGISTER.md), and the [Industry Reliability Gap Assessment](docs/INDUSTRY_RELIABILITY_GAP_ASSESSMENT.md) before relying on a particular rule or regional profile.

**Project principles:** offline operation by default, read-only inspection of source submission packages, exact authority/version selection, traceable source evidence, deterministic reporting, conservative handling of ambiguity, and a clear separation between code presence, tested behavior and regulatory completeness.

## Implementation and verification status

- **Latest PMDA study-data implementation:** PRs #90, #92, #93 and #94 are merged. Scoped PMDA independent pre-checks now cover JP-eCTD4-143/-144/-145/-146/-147/-148/-149/-150, including type applicability, Document-reference ambiguity handling, SDTM/ADaM path scope and study-ID folder matching. Main commit `9854292f180e6b7fd92e87848eecf9026006c82b` passed post-merge CI [#51068766742](https://github.com/Veerendra-KM/open-eCTD-validator/actions/runs/51068766742): **948 passed, 1 skipped, 0 failed**. Criterion 151 and the remaining PMDA checklist/manual coverage are outstanding. This is scoped pre-check coverage, not complete PMDA validation or authority parity.

**Repository verification snapshot: 2026-12-22**

- Latest verified main-branch CI after PRs #21 and #22: [run #50297411841](https://github.com/Veerendra-KM/open-eCTD-validator/actions/runs/50297411841), merge commit `3ddd81b6bf3b63f12fd10de96f5fe419d06249ea`: **645 passed, 1 skipped, 0 failed**. The parallel PR #22 merge also passed main-branch CI in [run #50297347941](https://github.com/Veerendra-KM/open-eCTD-validator/actions/runs/50297347941) with **643 passed, 1 skipped, 0 failed**. Both runs executed the official FDA CV v1.2 and ICH CV v1.0.3 package integration tests. The single skip is not a pass.
- PR #26 branch CI [#50300965522](https://github.com/Veerendra-KM/open-eCTD-validator/actions/runs/50300965522) passed **650 tests, 1 skipped, 0 failed**. The new end-to-end test uses the checked-in official FDA CV v1.2 ZIP through the desktop application, confirms a US-eCTD4-502 finding, and verifies per-rule execution evidence in desktop output and JSON/HTML/CSV exports. PR #26 is open, so this is not yet main-branch functionality.
- PR #18 was squash-merged to main as `a28233ab3dc6b54433864c5db99efc13a4e0bbd1`. Its pre-merge CI run [#50294264237](https://github.com/Veerendra-KM/open-eCTD-validator/actions/runs/50294264237) passed **639 tests, 1 skipped, 0 failed**, including positive document-byte SHA-256 verification and rejection of a non-SHA256 integrity algorithm. The post-merge main-branch run [#50294706222](https://github.com/Veerendra-KM/open-eCTD-validator/actions/runs/50294706222) also completed successfully with **639 passed, 1 skipped, 0 failed**. This adds regression evidence, not a new product capability or a claim of complete regulatory validation.
- The official FDA CV v1.2 integration test was executed in [run #50290270021](https://github.com/Veerendra-KM/open-ectd-validator/actions/runs/50290270021) with `FDA_CV_PACKAGE_V1_2=docs/usfda_cv_package_v1_2.zip`. The test `test_official_fda_cv_v12_full_502_application_integration` **passed**, exercising the checked-in official package, all seven CL13 values, all eleven Submission Type mappings, allowed/prohibited cases through the application pipeline, and JSON/CSV/HTML report output.
- The official ICH CV v1.0.3 package integration test `test_official_ich_cv_v103_package_when_configured` **passed** with `OPEN_ECTD_ICH_V4_CV_PACKAGE=docs/eCTD_v4.0_CV_Package_v1.0.3_0.zip`. It checks package version 1.0.3, workbook Code List v7.0 and the ten expected vocabularies.
- US-eCTD4-502 therefore has successful official-package application-integration evidence in CI. This verifies the tested compatibility matrix and pipeline behavior only; it does not establish complete FDA eCTD v4.0 validation or authority acceptance.
- PR #12's bounded legacy Leaf Reference bridge and PR #13's documentation reconciliation are included in the post-merge main-branch test baseline. The bridge remains explicitly partial for eCTD4-025, eCTD4-026 and eCTD4-080.
- CI success is engineering regression evidence, not regulatory certification or proof of complete FDA/ICH/regional coverage.

- PR #21 (merged as `3ddd81b6bf3b63f12fd10de96f5fe419d06249ea`) improves heuristic structured-PDF table matching across page shifts using normalized headers and occurrence order, retains page/index fallback for headerless tables, and records page-shift/matching-basis evidence. It does not establish semantic table identity, OCR, visual comparison or complete table reconstruction.
- PR #22 (merged as `96561637e4c9ce0712e46a8fe590bdaadfc61ab6`) makes sender-defined ICH Keyword Type resolution fail closed when the same code/code-system pair has conflicting definitions. Ambiguous pairs remain unresolved; this is not an automatic ICH violation finding and does not expand regional vocabulary coverage.

### Overall implementation snapshot (2026-12-24)

The master feature register now contains **75 tracked product capabilities**, with **43/75 (57.3%) labelled Implemented (code present)**. The latest increment is the independently tracked historical diagnostic recurrence workspace, implemented in PR #156 and merged as `a1b157c9c6072eb51f138a3a3dc311f5edd823ed`. Its PR-head CI passed in [run #51589098369](https://github.com/Veerendra-KM/open-eCTD-validator/actions/runs/51589098369), and post-merge main CI [run #51589661430](https://github.com/Veerendra-KM/open-eCTD-validator/actions/runs/51589661430) passed **1,093 tests, 1 skipped, 0 failed**. This 57.3% is a register-label/code-present share, **not strict verified completion**. Strict verified completion remains unassigned until every capability row has implementation, targeted-test, merged-main and applicable CI evidence mapped. See [Master Feature Register](docs/MASTER_FEATURE_REGISTER.md) for the audited distribution and limitations.

### Run the official FDA CV v1.2 integration test

Keep the official ZIP outside the repository and provide its local path through the environment variable.

PowerShell:

```powershell
$env:FDA_CV_PACKAGE_V1_2 = "C:\\path\\to\\usfda_cv_package_v1_2.zip"
pytest -q tests/integration/test_fda_cv_v12_official_package.py
```

macOS/Linux:

```bash
export FDA_CV_PACKAGE_V1_2="/path/to/usfda_cv_package_v1_2.zip"
pytest -q tests/integration/test_fda_cv_v12_official_package.py
```

The integration test checks the package version and workbook version, expects seven active CL13 values and eleven active Submission Type mappings, evaluates every compatibility pair, runs allowed and prohibited examples through the application validation pipeline, and checks the resulting report exports. A missing package causes the test to skip; a skip is not a pass.

[Blueprint Overlay](docs/BLUEPRINT_OVERLAY.md) defines the layered architecture, rule lifecycle, regional profile strategy and ordered delivery backlog. [Master Feature Register](docs/MASTER_FEATURE_REGISTER.md) is the project-wide capability and backlog index. The [Regulatory Profile Registry and Support Matrix](docs/REGULATORY_PROFILE_REGISTRY.md) lists exact authority/version profiles and their evidence boundaries. Both distinguish code presence from verified behavior and do not imply complete regulatory coverage.

## Engineering blueprint and execution hub

The **[Profile Evidence Traceability Audit](docs/PROFILE_EVIDENCE_TRACEABILITY_AUDIT.md)** adds a machine-readable audit of profile source records, regulatory metadata and rule-to-runtime evidence gaps. Run `open-ectd-profile-audit --output profile-evidence-audit.json` after installation. A generated report is an evidence inventory, not a compliance verdict.
The **[Golden Submission and Fixture Corpus](docs/GOLDEN_SUBMISSION_CORPUS.md)** documents the current synthetic eCTD v4.0 fixture inventory and the evidence required before any fixture can be promoted to golden-submission status.

The **[Blueprint Overlay](docs/BLUEPRINT_OVERLAY.md)** is the governing engineering plan for architecture, source-to-rule traceability, profile execution, evidence handling, promotion gates and delivery order. It is an engineering control document, not a regulatory specification or certification claim.

Start here:
- **[Blueprint hub](docs/blueprint/README.md):** architecture map, workstreams, profile roadmap, governance and links to the controlled project records.
- **[Blueprint Overlay](docs/BLUEPRINT_OVERLAY.md):** canonical architecture and execution strategy.
- **[Regulatory Profile Registry](docs/REGULATORY_PROFILE_REGISTRY.md):** authority/version scope, source status and evidence boundaries.
- **[Master Feature Register](docs/MASTER_FEATURE_REGISTER.md):** capability inventory and implementation status.
- **[FDA Production Readiness and Gap Register](docs/FDA_READINESS_AND_GAP_REGISTER.md):** FDA-specific scope, evidence gates, outstanding criteria and reliance boundaries.
- **[FDA v4 History Admission Manifest](docs/FDA_HISTORY_ADMISSION_MANIFEST.md):** operator-attested message inventory, SHA-256 verification, admission workflow and limitations.
- **[PMDA criterion 151 lifecycle/source audit](docs/PMDA151_LIFECYCLE_SOURCE_AUDIT.md):** source limitations and outstanding multi-file mapping questions.

The blueprint is maintained as a dedicated documentation area under `docs/blueprint/`. The same canonical blueprint content is intended to be mirrored to the GitHub Wiki page **Blueprint Overlay**; repository documentation remains the source of truth so the plan stays version-controlled with the code.


## Current capabilities

### Validation workflow

The diagram below shows the application's high-level validation and review path. Profile-specific checks run only when their required inputs and scope gates are satisfied. Missing, ambiguous or unverified evidence is reported as blocked or **not evaluable**, rather than silently treated as a pass.

```mermaid
flowchart TD
    A[Select submission folder] --> B[Inventory package and locate sequence content]
    B --> C[Parse XML and build message or lifecycle model]
    C --> D[Select authority and version profile]
    D --> E{Profile scope and prerequisites satisfied?}
    E -->|No| X[Record blocked or not-evaluable status]
    E -->|Yes| F{Does the check require history?}
    F -->|No| H[Run selected structural and profile rules]
    F -->|Yes| G[Verify source, schema, reviewer decision and admitted history]
    G --> I{History and population gates satisfied?}
    I -->|No| X
    I -->|Yes| H
    H --> J[Collect findings, evidence and execution status]
    X --> J
    J --> K[Reviewer triage and comments]
    K --> L[JSON, CSV and HTML reports]
    K --> M[Dashboards and portfolio analytics]
```

#### PMDA eCTD v4.0 criterion 151 workflow status

The following is the currently implemented single-file CSR path in the repository. It is not a representation of complete criterion 151 coverage. Multi-file CSR classification and full lifecycle-aware context selection remain outstanding.

```mermaid
flowchart TD
    A[Admitted application history] --> B{eCTD submission type}
    B -->|Type b| C[Defer CSR comparison]
    B -->|Type a or c| D[Identify electronic study-data CoUs]
    D --> E[Resolve keyword types using loaded ICH CV and verified sender definitions]
    E --> F[Classify single-file CSR CoUs using ich-document vocabulary]
    F --> G{CSR classification unambiguous and active?}
    G -->|No or unsupported| N[Not evaluable]
    G -->|Yes| H[Match study ID and study title]
    H --> I[Compare Context of Use, Study Group Order and indication]
    I --> J{Required code and codeSystem pairs match?}
    J -->|Yes for every data CoU| P[Pass for implemented single-file scope]
    J -->|Known mismatch or missing corresponding CSR| Q[Fail]
    J -->|Ambiguous or incomplete evidence| N
    F -.->|Multi-file CSR mapping not implemented| N
```

**Interpretation:** a pass in the PMDA diagram is limited to the implemented single-file CSR scope and the supplied, admitted history. It is not proof that all PMDA criterion 151 scenarios, all CSR representations, or the complete dossier have been validated. The evaluator must not infer missing vocabulary mappings or multi-file CSR relationships.

- Select a reviewed regional history profile in the v4.0 Message Intelligence workbench and inspect its exact procedure scope, source version/review date and scope-gate result. The separate admitted-history workflow requires both the integrity-checked admission ledger and reviewer decision log, exact snapshot-to-decision matches, fresh source/schema revalidation, a regional population attestation and a separate history-completeness attestation before executing history-dependent checks. Findings include reviewer decision IDs and source/schema fingerprints. The evaluator uses messages currently loaded and validated in the workbench plus stored-only snapshots explicitly selected as original XML, reviewer-approved with `retain_stored`, revalidated and admitted during the session. Stored-only snapshots are never silently imported, and the operator attestation is not independent proof of dossier completeness.
- Select an exact authority/version profile ID from the registry-backed desktop selector, or choose generic checks only. Profile execution status is recorded separately from findings.
- Evaluate selected v4.0 application history with the evidence-gated v3.2.2 legacy Leaf Reference bridge after the normal admission and completeness gates. Suspended legacy Leaf references are checked against the historical-existence portion of eCTD4-080, related legacy Leaf references against eCTD4-026, and Context of Use equivalence against eCTD4-025 only with a reviewer-approved, digest-verified crosswalk. Missing or uncertain evidence remains fail-closed; this is not complete coverage of those criteria.
- Select a submission folder in a PySide6 desktop interface.
- Inventory files and directories without modifying the submission.
- Identify XML documents and report malformed or unreadable XML.
- Optionally validate one explicitly selected XML document against a locally selected XSD.
- Run selected FDA eCTD v4.0 independent pre-checks, including sequence-folder criterion US-eCTD4-503, grouped-submission per-application sequence consistency criterion US-eCTD4-504, and duplicate Context of Use priority criterion US-eCTD4-505, with explicit not-evaluable states when required identifiers are ambiguous or absent.
- Run selected ICH eCTD v4.0 Appendix 2 message and package checks, including document path existence, checksum, name/path length and allowable path-character checks when the submission package root is supplied.
- Inspect eCTD `index.xml` files for missing local leaf targets and references escaping the package root.
- Recognize four-digit sequence folders directly under the selected root and check for each sequence's `index.xml`.
- Verify `index-md5.txt` against its sequence's `index.xml` when the checksum file contains one recognizable MD5 value.
- Detect duplicate leaf IDs within an individual sequence index.
- Report sequence-number gaps as informational findings.
- Display findings with rule ID, severity, affected path, parser line/column where available, diagnostic category, source context, technical detail, and remediation guidance.
- Summarize each run by total findings, errors, warnings, informational findings, and triggered rule IDs.
- Export a self-contained HTML report for review/printing, UTF-8 CSV findings for spreadsheet triage, and structured JSON for downstream analytics.
- Run the independent FDA eCTD v4.0 US-eCTD4-502 Submission Unit Type compatibility pre-check when the operator supplies the official FDA Regional CV v1.2 ZIP; the check uses the active CL13 values and Submission Type compatibility matrix.
- Optionally run an independent FDA criterion 2 pre-check for `us-regional.xml` in each detected sequence folder (US eCTD v3.2.2 / Regional DTD 3.3).
- Optionally run an EU M1 v3.1.1 pre-check for `eu-regional.xml` in each detected sequence folder and validate it against a user-selected local EU regional DTD, including relative companion modules.

## eCTD v3.2.2 structural and lifecycle pre-checks

The generic v3.2.2 validation path now adds independent checks for:
- The sequence index document root being an `ectd` element.
- Leaf identifiers, `xlink:href`, and title presence.
- Supported lifecycle operation values (New, Replace, Append, Delete).
- A `New` leaf carrying an extraneous `modified-file` reference.
- Replace, Append and Delete leaves missing a `modified-file` reference.
- Cross-sequence modified-file resolution, ambiguous document lineage, duplicate active references, and missing referenced document files through the sequence-history engine.

These checks run automatically for generic/v3.2.2 validation and are deliberately not applied to a selected v4.0 profile. Missing operation is treated as New for lifecycle reconstruction. Unresolved references are not guessed. Findings identify independent pre-checks, not a claim of full ICH or regional conformance.

**Important boundary:** this is an incremental structural/lifecycle layer, not complete eCTD v3.2.2 validation. It does not replace validation against the authoritative ICH v3.2.2 DTD and companion modules, and it does not yet cover every technical specification requirement, file-format restriction, checksum convention, or regional criterion. A user-supplied schema/DTD is only as authoritative and version-matched as the package selected by the user.

### Local ICH eCTD v3.2.2 DTD validation

The desktop application can select a local ICH eCTD v3.2.2 DTD and validate every detected sequence `index.xml` against it. Keep the DTD and all referenced companion modules in their expected relative locations. No DTD package is downloaded automatically, so the workflow remains offline and the operator controls package provenance.

The selected DTD's MD5 is compared with the checksum published on the [official ICH eCTD v3.2.2 specification page](https://ich.org/guidelines-products/estri/ich-electronic-common-technical-document-ectd-v3-2-2-specification-and-related-files/) (`1d6f631cc6b6357f0f4fe378e5f79a27`). A mismatch is a provenance warning, not an automatic declaration that the DTD is invalid; verify the selected release and package. A matching digest confirms only that the selected DTD file matches that published digest. It does not establish that every regional module, validation rule, or companion resource is current.

The loader preflights external DTD references, permits companion files only when they are local to the selected DTD package directory tree, and disables network resolution. Missing, remote or out-of-package external modules prevent DTD validation and are reported as setup errors. Select the DTD from an extracted, trusted package with its companion modules intact.

This DTD validation is opt-in. It is distinct from FDA's US Regional DTD 3.3 and the EU regional DTD, which validate separate Module 1 structures. It does not implement all technical conformance guidance or regional criteria.

## Error identification and triage

Each report finding receives a deterministic diagnostic fingerprint derived from its rule ID, normalized path, parser coordinates, message, and technical detail. Existing validator categories are retained; other findings receive a broad category inferred from the rule family. Reports include category distribution and exact-duplicate summaries. Duplicate grouping is conservative and requires matching diagnostic signatures. Every occurrence remains in the detailed findings and CSV/JSON exports. A duplicate group is not a root-cause assertion. The current engine does not infer causal relationships between separate findings. Reviewer dispositions, comments, and resolution states are managed separately in the reviewer workflow below.

## Reviewer decisions and quality management

Reviewer decisions are stored in a versioned JSON sidecar under the submission folder's parent directory, not inside the selected submission package. Each decision is keyed to the diagnostic fingerprint and supports **Open**, **In Review**, **Resolved**, and **Accepted**, with reviewer name, comment, resolution note, and UTC timestamps. The validator's finding objects are not modified; reviewer metadata is attached only to report copies. Keep the sidecar with the related submission workspace if review history must be retained.

The desktop application provides **Manage reviewer decisions** and **Compare with previous JSON report**. The comparison classifies findings as new, persistent, or absent from the later run. An absent finding is described as *not reproduced*, not automatically confirmed as corrected or regulatorily accepted. Finding fingerprints depend on diagnostic details, so materially changed messages or coordinates can produce a new fingerprint.

JSON reports include quality analytics by CTD top-level module and four-digit sequence, including a sequence/module matrix and severity counts. Module and sequence assignments are inferred only from recognizable path segments; ambiguous paths are grouped as **Unassigned** rather than guessed. The analytics are diagnostic workload summaries, not measures of submission compliance.

## Visual analytics and management dashboard

The desktop application includes a dedicated **Visual Analytics** workspace with interactive Qt charts for sequence trends, module distribution, review status and reviewer workload; a sequence-by-module heatmap; reviewer performance metrics; and frequently triggered rules. Charts support drag-to-zoom and double-click reset. The sequence trend can be filtered to an individual sequence.

Management exports are available as:
- **Standalone HTML:** self-contained inline SVG charts, module heatmap, reviewer performance, rule frequency, methodology and a reviewer-name filter. No external web assets are loaded.
- **CSV:** long-form management dataset covering sequence trends, module distribution, heatmap cells, rule frequency, review status and reviewer performance.

Reviewer completion rates are descriptive workload metrics, not staff rankings. Turnaround is calculated only where the sidecar contains both the first recorded review timestamp and a resolved/accepted timestamp. Missing timestamps are reported as unavailable. Analytics and exports cover only selected implemented validation checks and remain separate from submission content.

## Validation intelligence dashboard

The desktop dashboard aggregates the latest validation run and locally retained report snapshots. It provides:

- **Sequence trends:** finding counts by four-digit sequence across saved runs. A trend begins only after multiple snapshots exist.
- **Module distribution:** finding counts by inferred CTD top-level module; uncertain paths remain Unassigned.
- **Review status:** Open, In Review, Resolved, and Accepted counts, based on the latest run and the external reviewer sidecar.
- **Frequently triggered rules:** the ten most common rule IDs in the latest run.
- **Reviewer workload and turnaround:** assignments and completed review counts by reviewer, with average elapsed time from first recorded review entry to resolution/acceptance where timestamps exist.

Each validation run is saved as an immutable JSON snapshot under the per-submission `.open-ectd-validator` history directory beside the submission folder. Snapshots and reviewer decisions remain outside the eCTD package. Older runs created before snapshot history was introduced are not reconstructed automatically; they can be loaded into the dashboard only by running validation again or importing a report in a future enhancement.

### Transparent operational score

The initial score is deliberately simple and configurable through `calculate_quality_score(findings, config)` in `dashboard.py`:

`score = clamp(100 - Σ(severity weight × review-status multiplier), 0, 100)`

Default severity weights: ERROR 5.0, WARNING 2.0, INFO 0.25. Default status multipliers: Open 1.0, In Review 0.75, Resolved 0.25, Accepted 0.5. The dashboard shows the formula and uses these weights only as an operational prioritization signal. Adjusting weights or multipliers changes the score without changing validation findings. The score is **not** a regulatory compliance score, validation pass/fail, authority acceptance prediction, or certification. A score of 100 means only that this configured arithmetic produced no penalty for the findings in the selected checks.

## Multi-submission portfolio intelligence

The portfolio engine in `open_ectd_validator.portfolio` aggregates locally imported validation snapshots and reviewer sidecars across projects. Each project record accepts metadata for project, product, application and regulatory authority, a list of report snapshots, and optional resolution-store data. It compares project-level finding totals, authority/product/application coverage, recurring rule IDs, open-review age, overdue reviews, bottlenecks and quality trends across saved runs.

The desktop workflow accepts multiple JSON validation reports and exports a self-contained HTML portfolio dashboard. Imported reports can be enriched with product, application and authority labels before comparison. A single snapshot per project is a baseline only; meaningful trend analysis requires multiple dated snapshots. Overdue review detection uses recorded reviewer timestamps and a configurable age threshold (default 72 hours); records without usable timestamps are not silently classified as overdue.

The desktop workflow now maintains a persistent local project registry at `~/.open-ectd-validator/portfolio/registry.json` (Windows resolves this beneath the current user's home directory). When importing reports, assign the selected snapshots to an existing project or create a project with a unique ID, product, application and authority. Reports are copied into the registry's adjacent `snapshots` directory, grouped under the project, sorted by report timestamp and deduplicated by SHA-256 of the report bytes. The original report and submission package are not modified. If the source submission's reviewer sidecar is present, its path is associated with the imported snapshot so current review decisions can be incorporated into the portfolio. Keep the registry and its snapshots backed up together. Moving the registry requires preserving relative folder structure or re-importing source reports.

### Submission sequence lifecycle intelligence

The portfolio dashboard now normalizes finding identity across four-digit sequence folder names using the rule ID, sequence-independent relative path and diagnostic message. It shows first/last observed timestamps, the sequences in which a finding appeared, how many snapshots contained it, and whether it recurred across sequences, persisted into the latest snapshot, appeared once, or was not reproduced in the latest snapshot. A per-snapshot sequence timeline also shows finding counts by sequence.

These lifecycle labels are evidence-tracking aids, not automated remediation decisions. “Not reproduced in latest snapshot” does not mean resolved, accepted by an authority, or proven corrected. Different findings can share a rule or path without sharing an underlying root cause. Finding identity depends on the stability of the reported path and message; changed wording or location can produce a separate lifecycle record. The analysis uses imported JSON snapshots only.
### Interactive application lifecycle workspace

The multi-submission portfolio workflow opens inside the Visual Analytics workspace and adds an **Application lifecycle** tab. It includes:

- An application selector that filters the sequence timeline and finding table.
- A lifecycle-state filter for recurring, persistent, not reproduced in latest snapshot, and observed-once findings.
- A sequence timeline chart with series grouped by application and sequence.
- An application comparison chart showing latest-snapshot finding counts alongside recurring finding counts.
- A finding-level table with rule, normalized path, observed sequences, snapshot/occurrence counts, and first/last observed timestamps.
- Double-click drill-down for each lifecycle finding, showing source report snapshot references, per-snapshot severity/path/line/column/source/technical details, recommendations, and the finding's reviewer disposition.
- Reviewer audit history showing actor, UTC timestamp, event type, and previous/new field values for each correlated finding ID.
- An export action for the self-contained portfolio HTML report.

The comparison is descriptive, not a league table: applications can differ in size, scope, selected validation checks, and number of imported snapshots. Interpret counts in that context. The lifecycle matching heuristic and its non-remediation caveat still apply. Drill-down details are read from locally imported report snapshots and reviewer sidecars. The sidecar audit history is operational evidence, not cryptographically tamper-proof.

### Reviewer audit trail

Every change to a finding's status, reviewer, comment or resolution note now appends an audit event to the separate reviewer sidecar. Each event records a unique event ID, finding ID, UTC timestamp, actor, event type and field-level previous/new values. Existing events are retained when later decisions are saved. The audit trail is operational history, not a cryptographically signed or tamper-proof audit log; protect and back up the sidecar using the organization's normal records controls.

Portfolio metrics aggregate only imported report snapshots and reviewer metadata. They do not read, copy or upload original submission documents. Recurring rule counts are diagnostic frequencies, not evidence that one underlying root cause explains multiple findings. Overdue and bottleneck indicators depend on the quality of review timestamps and assignment metadata.

## Finding details and report exports

Each finding is recorded independently with its rule ID, severity, message, affected relative path, and recommended action. XML parser and local XSD/DTD validation diagnostics also retain line and column coordinates where the parser supplies them, plus category, source, and technical diagnostic context. Not every filesystem or structural check has a meaningful line/column coordinate.

After running checks, use **Export HTML report**, **Export CSV findings**, or **Export JSON report** in the desktop application. Reports include the submission folder, UTC generation time, application version, severity totals, unique triggered rules, and detailed findings. HTML is self-contained and designed for browser review and printing. CSV is UTF-8 with a byte-order mark for spreadsheet compatibility. JSON preserves all finding fields for downstream analysis.

An empty report means only that the selected implemented checks returned no findings. It is deliberately labelled **No findings from selected checks**, never “compliant” or “passed regulatory validation.”

## Version 0.3 rule IDs

| Rule ID | Meaning |
| --- | --- |
| XML-WF-001 | XML is malformed or cannot be read |
| XSD-000 | XSD selected but no XML target selected |
| XSD-001 | Selected XSD cannot be loaded |
| XSD-002 | Selected XML does not satisfy selected XSD |
| XSD-003 | Selected XML target is outside submission folder |
| REF-001 | Local leaf href points to a missing file |
| REF-002 | Leaf href resolves outside submission root |
| SEQ-000 | No four-digit sequence folders detected directly under selected root |
| SEQ-001 | Detected sequence folder has no index.xml |
| SEQ-002 | Sequence numbering has a gap (informational) |
| MD5-000 | No index-md5.txt found (informational) |
| MD5-001 | Checksum file exists but index.xml is missing |
| MD5-002 | Checksum file is unreadable or has an unrecognized format |
| MD5-003 | Calculated index.xml MD5 does not match checksum file |
| LIFE-001 | Duplicate leaf ID within a sequence index |
| PKG-001 | Selected folder contains no files |
| FDA-CRIT-0002 | FDA criterion 2 pre-check: missing us-regional.xml in a detected sequence (opt-in) |

## EU Module 1 pre-check scope and setup

The EU v3.2.2 option checks for `eu-regional.xml` at the root of each detected four-digit sequence folder. If a local DTD is selected, the application validates that file against the DTD. Select the EU M1 v3.1 DTD from the official EMA package (the EMA states the DTD from v3.1 remains valid for M1 v3.1.1). Keep `eu-envelope.mod`, `eu-leaf.mod`, and any other package dependencies in their original relative locations beside the DTD. The application does not download schemas, and the user is responsible for choosing the applicable official package. A missing DTD selection means only the regional backbone presence check is performed. This pre-check does not validate all EU M1 metadata, controlled vocabularies, file formats, placement rules, or EU Validation Criteria v8.2.

## Checksum scope and limitations

The current checksum check is deliberately narrow: it computes the MD5 digest of the bytes in a sequence's `index.xml` and compares it with the single 32-character hexadecimal token found in `index-md5.txt`. If the file has a different layout, it is not guessed; a warning is emitted for manual review.

MD5 is used here only as a legacy file-integrity comparison where a submission workflow expects it. It is not a secure modern cryptographic hash and must not be used for security or authenticity decisions.

The presence or absence of `index-md5.txt` is not treated as a universal regulatory requirement by this generic tool. Confirm the applicable eCTD version and regional technical specification.

## Sequence and lifecycle scope

The current sequence inspection recognizes four-digit folders directly beneath the selected root. It checks for `index.xml`, reports numbering gaps informationally, and detects duplicate non-empty leaf IDs within each sequence's index. It does not yet validate the full eCTD lifecycle, operation attributes, document replacement relationships, sequence history, or regional sequence rules.

Leaf references are resolved relative to the sequence folder containing the index. Remote URI references are not checked. References that remain inside the selected submission root are permitted, including relative paths to earlier sequences.

## Validation profiles

The YAML profile catalogue keeps specification versions and implementation status explicit:

- `profiles/fda_ectd_3_2_2.yaml`: FDA eCTD v3.2.2 / US Regional DTD 3.3 profile. It includes the independent, opt-in Criterion 2 file-presence pre-check.
- `profiles/fda_ectd_4_0.yaml`: FDA eCTD v4.0 reference catalogue. This is **not an executable v4.0 validator**.
- `profiles/eu_ectd_3_2_2.yaml` and `profiles/eu_ectd_4_0.yaml`: EU regional profiles for ICH v3.2.2 and v4.0.
- `profiles/health_canada_ectd_3_2_2.yaml`: Health Canada v3.2.2 regional profile.
- `profiles/australia_ectd_3_2_2.yaml` and `profiles/australia_ectd_4_0.yaml`: TGA regional profiles for ICH v3.2.2 and v4.0.
- `profiles/japan_ectd_4_0.yaml`: PMDA domestic v4.0 reference profile.

The regional manifests distinguish reference-only coverage from executable checks. The EU v3.2.2 profile now includes a limited independent pre-check for the presence of `eu-regional.xml` and optional validation against a user-selected local EU regional DTD. This is not full EU M1 validation and does not implement the individual EU Validation Criteria v8.2, controlled vocabularies, accepted file formats, or all placement and metadata requirements. Other regional profiles remain reference catalogues.

Rule statuses are explicit:

- `implemented_generic`: a generic application check exists; this is not by itself a claim that an FDA validation criterion has been implemented.
- `implemented_independent_precheck`: an independent local pre-check exists; it is not an authority-certified validation result.
- `planned`: identified for future development.
- `not_implemented`: known scope, not yet automated.
- `reference_only`: retained as supporting reference information.

The v3.2.2 FDA criterion 2 check verifies only the presence of `us-regional.xml`, not its XML validity, DTD conformance, or metadata. FDA's v3.2.2 criteria document states that error codes 2 through 7 are not validated by a commercial off-the-shelf product; this independent implementation must not be presented as an FDA-certified result.

### eCTD v4.0 message intelligence and Appendix 2 rule engine

The isolated \`open_ectd_validator.v4\` package now includes:

- A parser for the HL7 RPS message hierarchy, mapping message, application, submission unit, sequence number, Context of Use, Document Reference, document metadata and selected identifiers into v4 domain models.
- Local-only ICH schema package inspection and validation using an explicitly selected XSD entry point.
- Versioned Genericode imports and exact-release vocabulary-to-field mappings.
- Context of Use relationship checks and v4-specific lifecycle reconstruction, including suspension, replacement relationships and document reuse. Document entities are not assigned v3.2.2 New/Replace/Append/Delete operations.
- A declarative ICH Appendix 2 rule catalogue and execution engine. The desktop **Analyze eCTD v4.0 messages and Context of Use** workspace now runs schema validation and the implemented harmonized checks and displays findings, executed rules and skipped rules.

The v4.0 workbench can recursively discover candidate XML messages under an operator-selected dossier root using a secure, read-only scan. It identifies XML containing exactly one `submissionUnit`, excludes symlinks, reports malformed/multiple-unit files, and stops after a configurable internal scan ceiling (currently 25,000 XML files). Every discovered candidate must still pass the operator-selected local ICH XSD before semantic analysis. The application-history review table summarizes validated application histories, sequence numbers, snapshot counts and issues; selecting an application displays sequence gaps and duplicate identities. The review warns that a clean result does not prove the dossier contains every historical submission. Source and normalized fingerprints remain in the JSON report. An explicit **Save application-history snapshots to JSONL…** action appends snapshots to a separately selected local store. An operator can also load an existing JSONL store; records are checked for contract version, normalized-content fingerprint and envelope identity before comparison. The comparison reports matching, discovered-only, stored-only and conflicting snapshots. Stored-only snapshots are not silently added to evaluator input. Existing identical snapshots are skipped on append; conflicting identities are rejected before batch writing. The destination is blocked when it falls inside a selected source submission folder. Persistence is never automatic. The JSONL store is append-only but is not transactionally or multi-process concurrency safe. A snapshot-level comparison panel displays differing discovered and stored versions, including both normalized payloads and source/normalized fingerprints. A reviewer can record **Prefer discovered**, **Retain stored**, or **Defer / unresolved**, with reviewer identity and mandatory rationale. Decisions are written to a separate, append-only, hash-chained JSONL audit log; existing logs are verified before appending. The decision captures both snapshot fingerprints and does not edit either snapshot, overwrite the snapshot store, or authorize evaluator input. The audit log detects content edits and record reordering but is not a digital signature, trusted timestamp or multi-process transaction system. Reviewer decision logs are also blocked from source dossier folders and must be kept separate from the snapshot store.

**Source provenance:** the official ICH Implementation Guide v1.7 package was inspected on 2026-12-12. Its archive and PDF SHA-256 fingerprints, schema inventory and local schema preflight results are recorded in `profiles/ectd_v4_0_package_manifest.yaml`. The declarative catalogue is reconciled against Appendix 2 of that v1.7 guide. The official ICH page identifies v1.7 as the current Step 4 implementation guide endorsed in June 2026. The engine reports both the source rule-pack version and operator-selected target version; it does not silently relabel a different source version.

The initial executable catalogue covers selected message-level checks for submission-unit identity and status, sequence number, Context of Use identifiers/status/priority, related-context identifier presence, Document Reference presence, keyword code-system syntax, Submission and Application identifiers/codes, and Document identifiers/title/checksum/path. When a package root is supplied, it also checks the exact `submissionunit.xml` name, the adjacent `sha256.txt`, the message checksum, sequence-folder placement, document file existence and SHA-256 integrity, and selected file/folder/path length and character constraints. Some rules remain deliberately skipped because they require an exact regional vocabulary, application history, forward-compatibility mapping, or further source verification. The unassociated-file check (eCTD4-069) is conditional on a selected submission root and explicit regional package allow-list. Results without a verified regional inventory remain provisional to avoid false positives. Rule failures are reported as errors because Appendix 2 states that a submission unit failing one or more message validation criteria is returned for correction and resubmission.

The engine can optionally validate the message against the selected local ICH XSD before executing business checks. Schema validation is reported separately from business-rule execution. The current implementation is a partial independent validator, not complete ICH v4.0 validation and not a regulator-certified tool.

**Not yet implemented in this rule-engine milestone:** complete Appendix 2 v1.7 rule coverage; all application-history and forward-compatibility rules; full Context of Use code/keyword vocabulary applicability; regional Module 1 rules; all package-level checks (including \`sha256.txt\` parsing and verification, complete package inventory, path/name limits and unassociated-file detection); and all document checksum algorithms. Those must be implemented only after their exact source rules, conditions and applicable package versions are verified.

The repository does not bundle ICH schemas or Genericode packages. Operators must download the official package and preserve the \`coreschemas\` and \`schema\` directory structure. The schema inventory fingerprint records the selected files but does not authenticate their official provenance.

Current reference baseline recorded in \`profiles/ectd_v4_0_package_manifest.yaml\`:

| Specification | Version |
| --- | --- |
| ICH eCTD v4.0 Implementation Guide | 1.7 |
| ICH Controlled Vocabulary package | 1.0.3 |
| ICH Code List | 7.0 |
| FDA Regional eCTD v4.0 Module 1 IG | 1.9 |
| FDA Regional Controlled Vocabulary package | 1.2 |
| EMA Regional eCTD v4.0 IG | Draft 1.3 |
| EMA Regional Controlled Vocabulary | 4 |

Regional requirements remain separate from the harmonized ICH message rules. The current ICH guide itself states that the harmonized implementation guide must be used with the relevant Regional/Module 1 guidance.

### Regional profile baselines checked on 2026-12-10

| Jurisdiction | eCTD track | Regional baseline recorded | Status in this repository |
| --- | --- | --- | --- |
| European Union | v3.2.2 | EU M1 3.1.1; validation criteria 8.2; harmonised guidance 6.0.1 | Reference catalogue only |
| European Union | v4.0 | EU IG draft 1.3; CV 4; validation criteria 1.1 final | Reference catalogue only; transition underway |
| Health Canada | v3.2.2 | Validation rules 5.3, effective 2025-05-31; Canadian M1/REP references | Reference catalogue only |
| Australia (TGA) | v3.2.2 | AU Module 1 and Regional Information 3.2; validation criteria 3.2 | Reference catalogue only |
| Australia (TGA) | v4.0 | AU Module 1 v4.0 package published April 2025; pilot/adoption status must be reconfirmed | Reference catalogue only |
| Japan (PMDA) | v4.0 | Domestic implementation package updated 2026-11-12; package sub-version pending extraction | Reference catalogue only |

**Important transition notes:** EU eCTD v4.0 is optional for new CAP MAAs and is moving toward strongly recommended use from Q1 2027 and mandatory use from Q1 2028; v3.2.2 remains accepted during transition. Health Canada's published v3.2.2 validation rules are version 5.3. ICH's regional implementation roadmap lists Canada's v4.0 voluntary implementation in 2028 and mandatory implementation in 2030, so a Canadian v4.0 executable profile should wait for the regulator's own implementation package. TGA's v4.0 package and Japan's domestic package are recorded as separate v4.0 tracks, not inferred from v3.2.2 rules.

The profile catalogue intentionally does not yet include GCC or Thailand rules. We need their current authority-specific technical packages and validation criteria before creating defensible rule manifests; a generic regional placeholder would risk suggesting nonexistent coverage.

## GitHub Packages container image

The headless CLI runtime is published to GitHub Container Registry (GHCR):

```bash
docker pull ghcr.io/veerendra-km/open-ectd-validator:latest
docker run --rm ghcr.io/veerendra-km/open-ectd-validator:latest --help
docker run --rm ghcr.io/veerendra-km/open-ectd-validator:latest --list-profiles
```

To validate a local submission without copying it into the image, mount the
folder read-only and mount a separate report directory:

```bash
mkdir -p reports
docker run --rm \
  -v "$PWD/submission:/submission:ro" \
  -v "$PWD/reports:/reports" \
  ghcr.io/veerendra-km/open-ectd-validator:latest \
  /submission --profile FDA-ECTD-4.0 --output /reports/report.json
```

The GHCR workflow builds and smoke-tests the image for pull requests, then
publishes `latest` and a commit-SHA tag from `main`; version tags matching
`v*` publish versioned tags. GitHub Packages has no native PyPI registry, so
this is a container distribution, not a `pip` index. See
[GitHub Packages distribution](docs/GITHUB_PACKAGES.md) for details,
permissions and package-visibility setup.

## Quick start

```bash
python -m venv .venv
# Windows:
.venv\Scripts\activate
# macOS/Linux:
source .venv/bin/activate

pip install -e ".[dev]"
python -m open_ectd_validator
pytest
```

## Command line

```bash
open-ectd-validator-cli --list-profiles
open-ectd-validator-cli path/to/submission --profile FDA-ECTD-4.0 --format html --output report.html
open-ectd-validator-cli path/to/submission --profile FDA-ECTD-4.0 --ich-cv path/to/ich-cv.zip --application-type NDA --output report.json
```

For FDA study-data checks, provide the official ICH CV package with `--ich-cv`.
The Module 5 US-eCTD4-516 pre-check also accepts `--application-type NDA`,
`BLA`, `ANDA`, or `Commercial IND`. If the clinical application type is
unknown, that check remains not-evaluable rather than assuming applicability.

Exit code 0 means no finding reached the `--fail-on` threshold (default `error`), 1 means one did or a rule failed, and 2 means a usage or input error. Exit code 0 is not proof of compliance: rules can be skipped or not evaluable.

## FDA eCTD v4.0 validation programme

The FDA v4.0 workstream is pinned to FDA Validation Criteria v1.7 (support begins 2026-10-16), FDA Regional Module 1 Implementation Guide v1.9, and FDA Regional Controlled Vocabulary Package v1.2 (both support begins 2026-09-28), alongside ICH Implementation Guide v1.7 and ICH CV ReadMe v1.0.3 / Code List v7.0. The source-version inventory and FDA-specific criterion register are maintained in [FDA eCTD v4.0 Validation Coverage](docs/FDA_ECTD_V4_0_VALIDATION_COVERAGE.md).

The FDA validation-criteria document includes harmonized ICH criteria and FDA-specific criteria. The ICH Appendix 2 catalogue is tracked separately; it must not be interpreted as complete FDA regional coverage. FDA-specific criteria are tracked individually in the coverage register. US-eCTD4-501, US-eCTD4-558 and US-eCTD4-502 have limited independent pre-check implementations; the other FDA-specific criteria remain not implemented unless explicitly marked otherwise in the register. The implementation sequence is message-level checks, regional vocabulary and message semantics, package/file checks, study-data checks, PDF checks, then grouped-submission/history checks.

**Effective-date note:** FDA criteria v1.7 gives eCTD4-084 and eCTD4-085 an effective date of 2027-01-16. This repository baseline was verified on 2026-12-14, so the rules must retain their future-effective status until that date.

## Not yet implemented

- Full eCTD v3.2.2 structural and lifecycle validation.
- Complete eCTD v4.0 message, schema, controlled-vocabulary, lifecycle and regional validation coverage. Implemented and conditional Appendix 2 checks are listed in the rule coverage matrix.
- Full FDA eCTD v4.0 regional validation remains incomplete. US-eCTD4-501, US-eCTD4-558 and US-eCTD4-502 are implemented only as independent pre-checks. For 502, supply the official FDA Regional CV v1.2 ZIP; the handler checks the CL13 Submission Unit Type code and Submission Type-to-Submission Unit Type compatibility. Application Type-to-Submission Type compatibility is the separate US-eCTD4-508 criterion and remains **not implemented**. The official-package integration test is present but still requires execution against the actual ZIP; see the verification section above and [FDA eCTD v4.0 Validation Coverage](docs/FDA_ECTD_V4_0_VALIDATION_COVERAGE.md).
- FDA criterion 2 pre-check is limited to file presence. EU M1 support is limited to `eu-regional.xml` presence and optional user-supplied local DTD validation. Individual FDA, EU, Health Canada and other regional criteria remain unimplemented unless explicitly listed above.
- Broader checksum coverage and authoritative format-specific checksum parsing.
- PDF readability and metadata checks.
- PDF report export (HTML reports can be printed to PDF from a browser).
- Windows installer and offline installation tests.

## Safety and scope

- Test with copies of submissions until the application has been validated for your workflow.
- Do not treat its output as a substitute for the applicable authority's current technical specifications or a qualified regulatory publishing review.
- Never upload confidential or patient-identifiable submission content to public issues.
- No network access is required by the current validation engine.

## Reference specifications

- [ICH eCTD v3.2.2 specification and related files](https://ich.org/guidelines-products/estri/ich-electronic-common-technical-document-ectd-v3-2-2-specification-and-related-files/)
- [ICH eCTD v4.0 implementation package](https://ich.org/guidelines-products/estri/ich-electronic-common-technical-document-ectd-v4-0/)
- [FDA eCTD v3.2.2 and Regional Module 1 standards](https://www.fda.gov/drugs/electronic-regulatory-submission-and-review/ectd-submission-standards-ectd-v322-and-regional-m1)
- [FDA eCTD v4.0 and Regional Module 1 standards](https://www.fda.gov/drugs/electronic-regulatory-submission-and-review/ectd-submission-standards-ectd-v40-and-regional-m1)

Always confirm the applicable current regional specifications before building or relying on a profile.

## License

MIT. See [LICENSE](LICENSE).


## Profile-driven regulatory rule engine

The validation pipeline now supports selecting a versioned YAML authority profile. The rule engine executes only Python handlers explicitly registered by the application and returns a rule-coverage ledger alongside validation findings.

- **Profile isolation:** each profile is evaluated independently; FDA checks are not inherited by EU, Health Canada, Australia, or Japan profiles.
- **Explicit execution states:** executed, skipped because not implemented, skipped because no handler is registered, skipped because required local configuration is missing, and failed.
- **No silent passes:** planned, reference-only, and not-implemented rules are never executed or treated as passed.
- **Provenance:** findings emitted by profile handlers retain the first linked profile source (title, version, and URL) unless the validator provides a more specific source.
- **Failure handling:** a handler failure creates an `ENGINE-001` warning and a failed execution record rather than crashing the full validation run.
- **Local configuration:** EU DTD checks require the user to select the relevant local DTD package. No official schemas are downloaded automatically or redistributed.
- **Generic coverage:** profile entries explicitly marked `implemented_generic` are recorded as covered only when their rule IDs are connected to the generic pipeline.

The desktop application includes a regulatory profile selector. Choosing a profile runs its supported checks and records the execution ledger in JSON report snapshots and HTML exports. The FDA v3.2.2 profile currently executes criterion 2 and criterion 4 presence pre-checks, XPath-based leaf and lifecycle pre-checks for criteria 1034, 1051, 1068, 1085, 1102, 1136, 1170 and 1289, plus a scoped criterion 1306 pre-check for unreferenced files beneath immediate M1-M5 directories, and selected generic structural checks. Criterion 1306 is not a complete FDA file-inventory implementation: sequence-level and UTIL resources and exceptional file classes are outside its scope. The EU v3.2.2 profile executes the regional backbone presence check and, when a local DTD is selected, its DTD load/conformance pre-checks. Other profile criteria remain visibly unimplemented until an independently tested handler is added.

When an eCTD v4.0 profile is selected, the v3.2.2-specific sequence, index.xml, MD5, FDA criterion 2, and EU M1 pre-checks are not inherited. Only generic XML well-formedness and explicitly registered v4.0 handlers may run. The FDA v4.0 profile currently executes US-eCTD4-501 as a warning pre-check for the 128-character Submission Unit title limit and 512-character Document title / Keyword Definition display-name limits, and US-eCTD4-558 as a High Error check for the FDA Regional IG OID in receiver.device.id.item. The OID check uses the value published in the FDA Regional IG v1.9 message-header sample and does not validate identifierName or the separate ICH IG OID. All other FDA-specific v4.0 criteria remain unimplemented unless explicitly documented. This is not complete FDA v4.0 validation.

This is the first rule-engine foundation, not full authority validation. Rule-by-rule regulatory implementation still requires exact current source criteria, version-specific fixtures, boundary tests, and independent review. A profile being selectable does not mean its listed criteria are all supported.


## Regulatory vocabulary and finding semantics

The validator now attaches a structured vocabulary record to each finding. This is separate from rule execution: vocabulary metadata explains the meaning and context of a diagnostic; it does not cause a rule to execute or imply that a regulatory criterion has passed.

### Vocabulary dimensions

- **Regulatory domain:** backbone and sequence structure, file reference integrity, file inventory and placement, XML well-formedness, schema conformance, regional metadata, controlled vocabulary, document format, document metadata, lifecycle operations, checksum integrity, transmission, and Study Tagging Files.
- **Object type:** sequence folder, backbone XML, leaf reference, content file, regional backbone, DTD/XSD package, controlled value, PDF document, lifecycle operation, checksum file, or transmission package.
- **Failure mode:** missing required object, unreferenced object, dangling reference, invalid XML, schema violation, invalid value, invalid location, invalid format, invalid lifecycle, or integrity mismatch.
- **Evidence type:** the kind of local inspection that supports the finding.
- **Remediation class:** add/restore, add reference, remove/relocate, correct XML, correct schema package, correct value, replace document, review lifecycle, regenerate checksum, or manual regulatory review.
- **Authority context:** authority, eCTD version, criterion ID/title, validation group, authority severity, effective date, source version and source URL.
- **Implementation scope:** explicit description of what the current check does and does not inspect.

### FDA v3.2.2 vocabulary records

The first authority-specific mappings include criteria 2 through 7, 1034, 1051, 1068, 1085, 1102, 1136, 1170, 1289 and 1306 from FDA *Specifications for eCTD Validation Criteria* version 4.7, effective 2026-10-16.

| Criterion | FDA group | FDA severity | Vocabulary domain | Current implementation |
|---|---|---|---|---|
| 2: Missing us-regional.xml | File checks | High | Regional metadata | Independent sequence-root file-presence pre-check |
| 4: Submission containing no files | File Check | High | Submission inventory | Recursive empty-package pre-check |
| 1034: Invalid leaf operation | File checks | Medium | Leaf operation metadata | XPath detects missing operation attribute |
| 1051: Extraneous leaf path | File checks | Medium | Leaf operation metadata | XPath detects Delete plus href |
| 1068: Extraneous modified-file path | File checks | Medium | Leaf operation metadata | XPath detects New plus modified-file |
| 1085: Leaf path exceeds 230 characters | File checks | Medium | Leaf href metadata | XPath checks href string length |
| 1102: Invalid characters in leaf path | File checks | Medium | Leaf href metadata | XPath checks restricted characters |
| 1136: Omitted leaf path | File checks | Medium | Leaf href metadata | XPath detects missing href |
| 1170: Omitted modified-file path | File checks | Medium | Lifecycle metadata | XPath detects Append/Replace/Delete without modified-file |
| 1289: Omitted leaf title | File checks | Medium | Leaf metadata | XPath detects missing title |
| 1306: No leaf element for file | File checks | High | File inventory and placement | Scoped M1-M5 unreferenced-file pre-check |

FDA's High severity is distinct from the application's generic ERROR/WARNING/INFO severity. Both are retained in the finding record; the report must not conflate them. Criterion 1306's implementation scope is deliberately limited to files under immediate M1-M5 directories and does not claim complete FDA inventory semantics.

Generic rule families receive taxonomy labels but do not receive fabricated FDA criterion IDs or authority metadata. Unknown rule IDs remain explicitly unclassified. The vocabulary is versioned independently and is not a substitute for the current authority profile, technical specifications, or a full validation engine.

### Report output

JSON retains a nested `regulatory_context` object and a `regulatory_summary`. HTML displays the authority/criterion context and summaries by regulatory domain, failure mode and remediation class. CSV flattens the same context into filterable columns, including authority, criterion, severity, domain, evidence, remediation and implementation scope.

**Primary source:** [FDA eCTD Submission Standards for v3.2.2 and Regional M1](https://www.fda.gov/drugs/electronic-regulatory-submission-and-review/ectd-submission-standards-ectd-v322-and-regional-m1) and [FDA Specifications for eCTD Validation Criteria](https://www.fda.gov/media/87056/download?attachment=).


## Regulatory Rule Knowledge Base

A curated, versioned knowledge base is packaged at `open_ectd_validator/data/regulatory_knowledge_base.yaml`. It is explanatory and traceability metadata, separate from executable rule handlers.

The first release contains:

- **FDA criterion catalogue:** sourced records for criteria 2 through 7, 1034, 1051, 1068, 1085, 1102, 1136, 1170, 1289 and 1306, including criterion ID, title, validation group, regulatory severity, effective date, source version, implementation status and the exact limits of the current independent pre-checks. This is explicitly a partial catalogue, not the full FDA criteria set.
- **ICH terminology:** eCTD, CTD, sequence, leaf element, modified-file, dossier, submission, application, regional Module 1, XML backbone, STF, controlled vocabulary, DTD, XSD and Context of Use.
- **CTD hierarchy:** Modules 1–5 and core section headings, with Module 1 explicitly marked regional and Modules 2–5 marked harmonised.
- **Version-specific lifecycle vocabulary:** New, Append, Replace and Delete semantics for eCTD v3.2.2, including whether a target, modified-file reference and content file are expected. The v4.0 record is deliberately separate and does not reuse v3.2.2 operation semantics.
- **Authority terminology:** contextual entries for FDA, EMA, Health Canada, TGA and PMDA. These entries are not presented as executable validation criteria.
- **Traceability relationships:** supported rule IDs connect to criterion records, terminology, CTD modules, local evidence descriptions, remediation guidance and governing sources.

### Python knowledge-base API

```python
from open_ectd_validator.knowledge_base import (
    get_criterion,
    get_lifecycle_operation,
    get_module,
    get_rule_relationship,
    get_term,
    search_terms,
)

criterion = get_criterion("1306", authority="FDA")
operation = get_lifecycle_operation("replace", version="3.2.2")
module = get_module("M5")
term = get_term("LEAF")
matches = search_terms("Regulatory Enrolment Process")
relationship = get_rule_relationship("FDA-CRIT-1306")
```

The loader validates catalogue structure, unique identifiers and source/relationship references. The query API returns copies so callers cannot mutate the loaded catalogue accidentally. The YAML catalogue is included in package builds.

**Lifecycle caution:** v3.2.2 operation semantics are based on the ICH specification's leaf operation and `modified-file` model. eCTD v4.0 uses a different message/document/Context of Use model; this catalogue does not assert a one-to-one operation mapping. Authority-specific implementation guides may add constraints and must take precedence for regional execution.

**Primary references:** [ICH M4(R4) CTD organisation](https://ich.org/guidelines/m4/), [ICH eCTD v3.2.2 specification](https://ich.org/guidelines-products/estri/ich-electronic-common-technical-document-ectd-v3-2-2-specification-and-related-files/), [FDA eCTD v3.2.2 standards](https://www.fda.gov/drugs/electronic-regulatory-submission-and-review/ectd-submission-standards-ectd-v322-and-regional-m1), [EMA eCTD resources](https://esubmission.ema.europa.eu/ectd/index.html), [Health Canada validation rules](https://www.canada.ca/en/health-canada/services/drugs-health-products/drug-products/applications-submissions/guidance-documents/ectd/notice-validation-rules-regulatory-transactions-submitted-health-canada-electronic-common-technical-document-format-2016-12-1.html), [TGA AU Module 1 v3.2](https://www.tga.gov.au/resources/resources/user-guide/ectd-au-module-1-and-regional-information-v32), and [PMDA eCTD implementation](https://www.pmda.go.jp/int-activities/int-harmony/ich/0009.html).


## Regulatory Knowledge Explorer

The desktop application includes an offline **Regulatory Knowledge Explorer**, opened from the main window. It presents six searchable reference views:

1. **FDA criteria:** criterion identifier, title, severity, effective date and implementation status.
2. **Terminology:** preferred terms, aliases, scope and applicable versions.
3. **CTD hierarchy:** Modules 1–5, harmonised/regional classification and available section headings.
4. **Lifecycle:** version-specific operation semantics, target expectations and content-file expectations.
5. **Authorities:** contextual terminology for FDA, EMA, Health Canada, TGA and PMDA.
6. **Rule traceability:** links from supported rule IDs to criteria, modules, terminology and evidence descriptions.

Select any row to inspect its complete catalogue record. **Open selected source** launches the first linked specification or authority resource in the system browser. Search filters all six views at once. The catalogue is loaded locally from the packaged YAML file; the explorer does not require a network connection to browse it. Opening a source URL requires an internet connection.

The explorer is a reference and navigation aid, not a regulatory decision engine. Its FDA criteria catalogue currently contains only the explicitly curated criterion records described above. Authority terminology is contextual and must not be interpreted as a complete regional glossary or as executable validation requirements.


### Finding-to-knowledge drill-down

After a validation run, select an entry in **Finding knowledge drill-down** and choose **Explain selected finding**. The explorer opens a finding-specific context view containing:

- The original finding identity, severity, message, path and recommendation.
- Curated authority, standard, criterion ID/title and regulatory severity when an explicit mapping exists.
- Related CTD modules and terminology from the rule relationship catalogue.
- Evidence description, remediation guidance and source specification metadata.
- A source selector that opens the linked authority specification in the system browser.

Mappings are intentionally conservative. For example, FDA criterion 1306 resolves to its criterion record, M1–M5 scope, leaf/document terminology and FDA source. A generic `REF-001` finding receives generic classification only; the application does not invent an FDA, EMA or other authority criterion for it. If a rule has no curated relationship, the context view says so.

This is a traceability and explanation feature, not an automated interpretation of the full submission or a regulatory decision. The source specification remains authoritative, and the user must confirm that its version applies to the submission date and regulatory pathway.


### Regulatory remediation intelligence

Reviewer decisions can now be supplemented with a structured corrective-action plan for each finding. Open **Manage reviewer decisions**, select a finding and choose **Manage corrective-action plan**. Plans are stored in the same external reviewer sidecar, never in the eCTD submission package.

A plan records:
- Action owner, plan status, corrective action and rationale.
- Curated authority/criterion context and suggested remediation text when a rule relationship exists.
- Evidence description, evidence type and a controlled document or repository reference. Evidence files themselves are not copied or uploaded by this feature.
- Verification steps with Pending, Pass or Fail outcomes, verifier identity and result notes.
- An independent approval record with reviewer, timestamp and rationale.

Approval is gated: at least one evidence record and a passing result for every verification step are required. A plan with no verification steps cannot be approved. Plan creation, edits, evidence additions, verification and approval append events to the existing reviewer audit trail. The validator finding remains unchanged and validation results are not overwritten by reviewer decisions.

The plan status **Verified** means the configured internal verification workflow was completed. It does not mean that an authority accepted the correction, that the submission is compliant, or that the original finding was necessarily cleared in a new validation run. Re-run the relevant checks and compare report snapshots to assess whether the finding is reproduced. Evidence references should point to controlled records in the organization's approved document repository; this release does not yet manage evidence-file attachments, electronic signatures, or tamper-proof audit storage.


### Remediation effectiveness dashboard

The portfolio workspace includes a **Remediation effectiveness** tab. It compares each imported corrective-action plan with validation report snapshots generated before and after the plan creation timestamp. The view reports plan status, owner, evidence-record count, verification pass/total, internal approval and the latest post-action validation outcome. It can be filtered by application and is available alongside application lifecycle analytics.

Outcome categories are deliberately evidence-based:
- **Reproduced after action:** the finding ID remains in the latest imported post-action report.
- **Not reproduced after action:** the finding appeared in a pre-action report and is absent from the latest imported post-action report.
- **Awaiting post-action snapshot:** no later imported report is available.
- **No baseline finding:** the finding was not observed in the available pre-action snapshots.

These categories describe snapshot observations only. They do not prove that a corrective action caused the finding to disappear, establish that all related issues are resolved, or indicate regulatory acceptance. Comparisons use stable finding IDs and require snapshots and reviewer sidecars to be imported into the local portfolio registry. The dashboard also appears in the standalone portfolio HTML export.


## Regulatory change impact intelligence

The desktop application includes a **Regulatory Change Impact Intelligence** workspace backed by `open_ectd_validator.change_impact`. It provides a local change register for manually recording publications and revisions from official authority sources. Each record can capture authority, source ID, publication and effective dates, previous/new versions, reviewer-entered affected versions, source URL, change summary and review status.

The impact engine matches the selected source ID against explicit source references in the curated knowledge base and YAML validation profiles. It surfaces candidate impacts across:
- Profile rules and their implementation status.
- Curated regulatory criteria.
- Controlled terminology and CTD modules.
- Version-specific lifecycle operations.
- Affected profile identifiers.

Change records and impact assessments are stored locally at `~/.open-ectd-validator/regulatory-changes/changes.json`, outside submission packages. Reviewers can move records through New, Under Review, Impact Assessed, Action Required, Implemented, Closed and Not Applicable. Status changes require a reviewer and note and preserve the previous/new status in a review history.

**Important scope boundary:** this is a manually curated source watchlist, not an automatic regulator-site crawler, RSS monitor or legal interpretation service. It does not fetch publications, compare document contents, infer a legal severity, determine whether a change applies to a specific application, or decide implementation deadlines. A source match means only that the local knowledge base or profile explicitly references that source. Reviewers must inspect the current official publication, transition dates, applicability and affected submissions before assigning actions. An incomplete or outdated local catalogue can miss impacts.


When the local portfolio registry is available, an assessment also shortlists projects by authority and scans imported report snapshots for findings whose rule IDs are linked to the changed source. It reports candidate applications, historical snapshot dates and matching rule IDs. This is a prioritisation aid: authority matching is metadata-based, and version applicability remains unverified unless the project registry contains explicit version metadata. A snapshot without a matching rule cannot be treated as unaffected.


## Regulatory specification version comparator

The desktop application includes a **Regulatory Specification Version Comparator** for two locally selected specification documents. It records SHA-256 fingerprints and compares normalized extracted text, reporting added, removed and modified text hunks, conservatively detected section headings, candidate criterion/rule identifiers, and candidate date strings. The comparator can export HTML, JSON and CSV difference reports.

Supported formats:
- Built-in text extraction: TXT, Markdown, CSV, TSV, HTML, XML, JSON, YAML.
- Optional document extraction: PDF, DOCX and XLSX. Install with `pip install -e ".[documents]"`.

PDF text extraction does not perform OCR. Scanned pages, images, annotations and complex table layouts may not be represented completely. Office/PDF extraction order may differ from visual reading order. The comparator retains source paths and SHA-256 fingerprints in its report, but does not modify source documents.

Candidate criterion IDs and dates are text-pattern matches only. Section detection is heuristic. A changed passage is not automatically treated as a changed regulatory requirement, and a date string is not automatically accepted as an effective date. The tool does not infer severity, legal applicability, transition obligations or required implementation actions. Reviewers must compare the official documents, confirm the change, then record the verified regulatory impact in the Regulatory Change Impact workspace. The comparator is a document-difference aid, not a regulatory interpretation or compliance determination.


The XML text extractor rejects DTD and entity declarations rather than resolving them. CSV exports neutralize spreadsheet-formula prefixes in untrusted extracted text. The comparator uses line-based matching and should be reviewed visually against the original source, especially for long documents with repeated boilerplate.


Where a text-extracted identifier exactly matches a curated knowledge-base criterion or rule relationship, the comparison report records that explicit match and its authority/source references. The match is surfaced as traceability evidence only. The **Record confirmed change** action carries the comparison ID, document fingerprints, summary and exact knowledge-base matches into the local Regulatory Change Register, where a reviewer selects the governing source and assesses potential portfolio impact.


### Regulatory semantic change classification

The specification comparator now includes an explainable semantic classification layer. It examines each text-difference hunk and reports candidate categories for:
- Effective/implementation-date wording.
- Controlled vocabulary, terminology and code-list changes.
- eCTD lifecycle and Context of Use changes.
- Modified validation-criterion wording.
- Newly added normative requirement wording (for example, must, shall or required).
- Removed normative text, distinguishing explicit withdrawal wording from a passage that was simply removed.
- Guidance, clarification and illustrative-text changes.
- Text changes that do not match a configured category.

Each classification includes its text-change type, matched evidence, candidate rule identifiers, method description and a mandatory human-review flag. Categories are deterministic pattern matches with ordered rules. They are not semantic AI, legal interpretation or a finding that a requirement has actually been introduced, changed or withdrawn. In particular, a removed normative passage without explicit withdrawal wording is labelled **removed requirement text**, not a confirmed withdrawal.

The JSON and HTML reports include the classification output; CSV differences include candidate semantic categories. The desktop comparator displays the classifications and carries them into the Regulatory Change Register comparison reference. The register still requires a reviewer to confirm the official source, authority, publication/effective dates, applicability and actions.

The classifier is intentionally conservative and can miss paraphrases, meaning conveyed by tables or diagrams, cross-section context and scanned text. It does not assign regulatory severity, determine applicability to an application, infer implementation deadlines or automatically change validation profiles.


## Regulatory change-to-rule mapping and implementation planning

When a reviewer records a specification comparison in the local Regulatory Change Register, the application now generates a **draft implementation plan** from the comparison's candidate semantic categories and the source-linked impact assessment.

The planner creates traceable review tasks for candidate effective-date, controlled-vocabulary, lifecycle, validation-criterion, new-requirement, withdrawal, removed-normative-text and guidance changes. Candidate rule identifiers are retained. A candidate rule is linked to a profile only when the existing impact assessment contains an explicit matching rule/profile record; unmatched identifiers remain visibly unlinked and are not assigned an inferred source or profile.

The **Manage proposed rule implementation plan** workspace supports:
- Assigning an owner and target date to each task.
- Recording task progress and reviewer notes.
- Recording external regression-suite outcomes with a run/evidence reference and recorder.
- Requiring the latest regression check to pass before independent task approval.
- Requiring every proposed task to be approved before the overall plan can be approved.
- Preserving task history, previous/new status values, reviewer and regression references in the local change register.

**Activation is deliberately not implemented.** This workflow does not edit YAML profiles, alter the executable rule registry, change rule severity, or deploy code. Regression results are manually recorded evidence references; the application does not run a test suite from this workspace. A passing recorded test is not proof of regulatory correctness. Rule changes must still be developed, independently reviewed, tested in the normal software workflow and released through a controlled code change. An empty task plan can occur when no configured semantic category was detected; this is not evidence that the specification has no impact.

## Regulatory Rule Change Development Studio

The desktop **Regulatory Rule Change Development Studio** provides a controlled workspace for authoring proposed rule metadata without editing the active `profiles/*.yaml` files. Drafts are stored locally at `~/.open-ectd-validator/rule-studio/studio.json` (beneath the current user's home directory on Windows).

Capabilities:

- Create a proposed rule against an existing authority/profile/version, including rule ID, description, proposed coverage status, severity, criterion flag, source references and rationale.
- Validate the draft with safe YAML parsing and profile-aware checks. Source IDs must resolve to the selected profile or to a complete, explicitly supplied proposed source record. No YAML tags are constructed and no draft content is executed as code.
- Maintain version numbers and a field-change history. Approved and rejected drafts are locked; a new revision must be forked.
- Compare proposed rule metadata with the current profile entry, showing new-rule versus update intent and field-level differences.
- Generate a structured regression specification with positive, negative and scope-boundary fixture templates. The linked Regression Laboratory executes only the allow-listed declarative predicate language against local fixtures; arbitrary Python tests and user-supplied code are never executed.
- Require a passing regression record for the exact current draft version before review, and require an independent reviewer (not the author) to approve or reject it with a note.
- Export an approved YAML profile patch with the rule metadata, source additions, regression specification and approval record.

**Release boundary:** approval does not deploy, activate, or modify a validation profile. Exported patches are review artifacts for a separate controlled release process. Severity, applicability and regulatory interpretation remain subject to source verification and human review. A manually recorded passing run is evidence entered by a user, not an independently verified execution by this application.


## Automated Rule Regression Laboratory

The Rule Change Development Studio now includes an **Automated Rule Regression Laboratory** for executable, local regression testing of proposed rules. Open a saved rule draft, define its declarative predicate, then choose **Open regression laboratory**.

### Executable rule model

The first laboratory release deliberately supports a small allow-listed predicate language rather than executing Python, shell commands, plug-ins or expressions from YAML:

- `path_exists`: trigger when a relative file or directory exists.
- `path_missing`: trigger when a relative file or directory is absent.
- `file_count_gt`: trigger when the number of files at a relative path exceeds a configured non-negative integer.
- `file_count_eq`: trigger when the number of files at a relative path equals a configured non-negative integer.

A rule definition includes a rule ID, severity, finding message, optional recommendation and one predicate. Paths must be relative and cannot traverse outside the selected submission fixture. XML XPath, arbitrary expressions, network calls and user-supplied code are not supported in this first release. These predicates are a controlled execution substrate, not a complete regulatory rule language.

Example:

```json
{
  "rule_id": "FDA-CRIT-0002",
  "severity": "ERROR",
  "message": "Missing US regional backbone",
  "recommendation": "Include the applicable us-regional.xml backbone.",
  "predicate": {
    "operator": "path_missing",
    "path": "us-regional.xml"
  }
}
```

### Fixture generation and execution

The laboratory converts the saved regression specification into a fixture manifest. Each case must be assigned a local fixture directory and expected result (Pass, Fail or Not applicable). Historical finding IDs can be entered for the baseline comparison. The fixture tree is read locally and is not copied into the laboratory store.

For every fixture, the report records:
- SHA-256 fingerprint of the fixture files and relative paths.
- Expected outcome and imported historical baseline observation.
- Proposed-rule outcome and whether it changed from the baseline.
- True positives, false positives, true negatives, false negatives and not-applicable cases.
- Unexpected outcome count and a release-candidate indicator.

When an old executable predicate is available, it can be compared directly. Otherwise, the baseline is explicitly labelled **historical observations** and uses the finding IDs supplied in the fixture manifest. This is not a full historical replay of the entire validator. The report includes fixture-level evidence and can be exported as self-contained HTML.

### Release controls and profile update

The release path has separate gates:

1. The exact rule draft version receives independent approval in the Rule Change Development Studio.
2. The exact saved executable definition is run against the fixture manifest.
3. The latest regression report must contain zero false positives, zero false negatives and zero other unexpected outcomes.
4. A separate release reviewer records approval and rationale in the local laboratory.
5. Only then can the user explicitly apply the approved executable definition to an existing matching rule in the selected YAML profile.

The profile update validates the resulting profile before replacement, creates a timestamped backup beside the profile and records the applied path in the local release record. Reapplying the same release is blocked. New-rule insertion and updates are supported only when the approved Rule Studio draft carries the complete required profile metadata and the rule ID matches the regression specification. The resulting YAML is validated before replacement; a new rule is appended only through this explicit, reviewer-gated release action.

The laboratory history is stored locally at `~/.open-ectd-validator/regression-lab/laboratory.json`, outside submission packages. Historical submission fixtures remain at their original local locations.

**Evidence limitations:** expected outcomes and historical finding IDs are supplied by the user and are not independently verified ground truth. A clean run proves only that the configured predicate matched the labelled fixtures. It does not prove regulatory applicability, complete submission correctness, authority acceptance or absence of defects in untested scenarios. Reviewers should use representative, version-matched, access-controlled fixtures and retain the original validation reports. The laboratory is not a substitute for the full software test suite or a validated release process.


## Advanced XML, PDF and eCTD lifecycle regression checks

The declarative regression language now supports local XML XPath checks, PDF text/structure checks and a first-pass eCTD v3.2.2 lifecycle metadata interpreter.

### XML XPath

Supported predicates:

- `xml_xpath_exists`: XPath result/expression evaluates as true.
- `xml_xpath_count_eq`: selected node-set count equals a configured integer.
- `xml_xpath_text_equals`: first XPath result, converted to text, equals a configured string.

Example:

```yaml
executable_rule:
  rule_id: EXAMPLE-XML-001
  severity: ERROR
  message: Expected document node is missing
  predicate:
    operator: xml_xpath_exists
    path: 0001/index.xml
    expression: boolean(//*[local-name()='leaf'][@ID='doc-001'])
```

The engine uses libxml2 XPath 1.0, supports explicit namespace mappings, disables network access, DTD loading, entity resolution, XPath extension functions and external-document functions, and confines file paths to the selected fixture root. It is not an XSD/DTD validator and does not claim XPath 2.0/3.1 support. A rule author remains responsible for writing an expression that matches the correct versioned authority schema.

### PDF inspection

The optional `documents` extra installs pypdf. The inspector reports:
- Page count, page dimensions and rotation.
- Document metadata and encryption flag.
- Per-page extractable character counts.
- Annotation counts.
- Extractable text and SHA-256 file fingerprint.

Regression predicates include `pdf_text_contains` and `pdf_page_count_gt`. PDF text checks inspect the embedded text layer only. They do not OCR scanned pages, validate PDF/A, inspect every embedded object, establish signature validity, or guarantee visual fidelity. Encrypted or malformed files may require separate handling. The CI workflow installs the documents extra to exercise PDF tests.

### eCTD lifecycle metadata interpretation

The first lifecycle adapter reads leaf operation metadata for the explicitly supported adapter version `3.2.2` and reports New, Replace, Append, Delete or unspecified/unsupported operations. It surfaces the leaf href, modified-file target, operation counts and review notes. A declarative `lifecycle_operation_count_eq` predicate can be used in regression fixtures.

This is a metadata interpretation aid, not a complete lifecycle validator. It does not yet reconstruct a complete sequence history, prove all prior-document target relationships, validate every operation against every authority's criteria, or translate v3.2.2 lifecycle operations into eCTD v4.0 Context of Use semantics. Missing operation metadata is not silently assumed to mean New.

### FDA, EMA and ICH execution coverage

These engines make more rule types executable, but do not make the current FDA, EMA or ICH catalogues complete. Existing profiles retain per-rule implementation statuses and source references. Only rules marked with an implemented status and backed by a registered handler or validated declarative definition execute. Planned, reference-only and not-implemented rules remain visible as skipped coverage, never silently counted as passes.

A production authority rule pack still needs a criterion-by-criterion evidence process:
1. Identify the governing authority, specification, version, effective date and applicability scope.
2. Encode the rule and its exceptions with explicit source traceability.
3. Build positive, negative, boundary and regression fixtures from approved test material.
4. Independently review expected results against the primary specification.
5. Run regression tests and record execution coverage.
6. Release only the approved versioned profile patch.

The current FDA catalogue remains partial (including the explicitly documented criteria 2 through 7, 1034, 1051, 1068, 1085, 1102, 1136, 1170, 1289 and 1306). EU checks remain limited to the implemented regional backbone/DTD and selected pre-checks; the provisional accepted-format matrix must be verified against the official annex before being treated as definitive. ICH terminology and v4.0 infrastructure are not a complete executable ICH validation pack. No FDA/EMA/ICH certification or authority acceptance is claimed.


## ICH sequence history intelligence

The **ICH Sequence History Intelligence Engine** reconstructs document lifecycle state across ordered four-digit eCTD sequence folders using each sequence's `index.xml`. The first adapter is limited to **eCTD v3.2.2**:

- Applies New, Replace, Append and Delete operations to an in-memory active-document register.
- Preserves a logical document identifier and event history across append and replacement chains.
- Resolves the normative v3.2.2 `modified-file="../<prior-sequence>/index.xml#<leaf-id>"` reference by opening the earlier index and matching the exact leaf ID. A conservative path-based fallback remains for legacy fixtures; ambiguous and unresolved targets are reported rather than guessed.
- Tracks active documents by sequence-scoped package path, so identical relative hrefs in different sequences are not incorrectly treated as the same physical file.
- Flags missing or unreadable indexes, unsafe references, unsupported operations, missing document files and duplicate active paths.
- Exports a deterministic JSON lifecycle report with sequence summaries, operation counts, event-level evidence, active documents and limitations.

The engine reads the selected submission and writes reports only to the caller-selected destination. It does not modify eCTD content. Missing operation attributes are treated as New for this v3.2.2 adapter. The implementation does not claim complete ICH conformance, authority-specific exception handling, or v4.0 support. eCTD v4.0 requires a separate Context of Use model and is intentionally rejected by this adapter.


### Document history visual analytics

The local **Visual Analytics** workspace can now load the selected submission's reconstructed eCTD v3.2.2 sequence history. Its Document history tab provides:

- A selectable logical-document event timeline.
- Replacement-chain counts and ordered source-to-replacement path transitions.
- Before/after active-reference comparisons for each processed lifecycle event, including added and removed paths.

This view uses the sequence-history engine's processed events and does not compare the binary contents of PDF or other documents. It does not infer regulatory acceptance or prove that a replacement is substantively equivalent. The feature is limited to the current v3.2.2 adapter.

## Document Content Intelligence Engine

The desktop application includes a **Document Content Intelligence** workflow for comparing an original PDF with a replacement PDF selected from the local filesystem. It can optionally associate the comparison with a processed eCTD v3.2.2 Replace event from the selected submission's sequence history.

The engine records:
- SHA-256 fingerprints, local source paths, page counts and available PDF metadata for both documents.
- Text-layer additions, removals and modified line blocks, with original/replacement line references.
- Candidate heading changes using numbered-heading and uppercase-line heuristics.
- Candidate table-line changes using delimiter and multi-column spacing heuristics.
- Literal PDF metadata field changes and a concise document-level comparison summary.
- Lifecycle context including logical document ID, sequence, operation, leaf ID and href references when a Replace event is selected.

The comparison can be exported as JSON. **Record in lifecycle audit trail** appends a reviewer-attributed evidence event to the existing local reviewer sidecar at the submission's `.open-ectd-validator` sibling location. It records the comparison ID, document hashes, lifecycle references and summary. It does not modify the PDF, eCTD package, validation findings or reviewer dispositions, and it never automatically marks a finding Resolved or Accepted.

**Important limits:** PDF analysis uses the embedded text layer only. There is no OCR, visual pixel comparison, semantic table-cell reconstruction, signature verification or PDF/A conformance check. Heading and table detection are heuristic candidates; extracted text order can differ from visual reading order. Encrypted PDFs are reported as not comparable, and documents without extractable text are reported as text-layer unavailable rather than as unchanged. A text difference is evidence for reviewer assessment, not a determination of clinical significance, regulatory impact, document equivalence or authority acceptance. This first implementation compares PDF files only; other document formats are not silently coerced into PDF analysis.

### Page-by-page comparison and structured PDF tables

The Document Content Intelligence workflow now includes a **Page-by-page** view that aligns pages by ordinal position and reports unchanged, changed, added, removed and text-unavailable pages. Each page row shows original and replacement text with page-specific line-change details. Page alignment is positional: inserting a page can shift later comparisons, so reviewers should verify the page context when page counts differ.

A **Structured tables** view uses the optional `pdfplumber` dependency (included in the `documents` extra) to extract table candidates into rows and cells. It reports added, removed and modified table candidates and identifies changed cell coordinates with original/replacement values. Install document support with `pip install -e ".[documents]"` (or the development extra used by the project). If `pdfplumber` is unavailable or extraction fails, the report records that status rather than implying there are no tables.

Table extraction is layout-based, not guaranteed semantic reconstruction. It may miss borderless or complex tables, split/merge cells incorrectly, or assign a different extraction index after layout changes. Table matching currently uses page number and extraction order. Page-level text comparison uses embedded text only; scanned/image-only pages remain unassessed without OCR. These views preserve the same comparison ID and optional eCTD v3.2.2 Replace-event linkage, and reviewer evidence continues to be appended to the existing local audit sidecar.


### Document Change Impact Intelligence

The PDF comparison workflow can generate a **Change impact** assessment from the same comparison evidence and optional eCTD v3.2.2 Replace-event link. It provides:

- Candidate CTD module mapping from the lifecycle href, modified-file reference and document paths.
- Candidate CTD section references detected in changed text and paths, with the lexical mapping basis shown.
- Correlation with the current validation report's findings using exact document-path or shared-module matches.
- Reviewer-oriented HTML export and an embedded JSON assessment.
- A lifecycle audit event that retains the impact-assessment ID, candidate module IDs and correlated-finding count when comparison evidence is recorded.

The mapping is intentionally conservative. A module path indicates a likely dossier location, while a section number found in text may be a citation rather than the document's actual section. Finding correlation does not prove causality. The report preserves unmapped evidence and clearly identifies the matching basis. It does not determine regulatory significance, clinical or scientific impact, legal applicability, severity, compliance, remediation or authority acceptance. Reviewer confirmation against the applicable product, authority, specification and submission context is required.


## Regulatory Impact Review Workspace

Candidate impact assessments can be sent to a shared, local review registry outside individual submission packages. The workspace supports:

- One review item per candidate CTD module/section, with a separate unmapped item when no candidate location is identified.
- Project, product, application and authority metadata for cross-application tracking.
- Review statuses: Pending, In Review, Confirmed, Rejected, Deferred and Needs More Information.
- Assignment to an owner, reviewer attribution and written rationale. Confirmed and Rejected decisions require both a reviewer and a non-empty rationale.
- Evidence attachments with title, original file path, file size and SHA-256 fingerprint. Evidence files are not copied or modified.
- Append-only operational audit events for imports, decision/assignment changes and evidence additions.
- Idempotent assessment imports, preventing duplicate review items when the same assessment is imported again.
- Portfolio summaries by application/project and review status.

The registry is user-local and should be backed up with the user's other application data. Evidence file paths refer to the original local files; moving or deleting those files can break access, although their recorded hashes remain. The audit trail is an operational record, not a cryptographically tamper-proof ledger. Confirmed/Rejected records are reviewer decisions about candidate mapping only, not regulator determinations, compliance conclusions or proof of clinical/scientific impact. Revisions to decisions remain auditable rather than deleting prior events.


## Regulatory Impact Review Workspace and Portfolio Dashboard

Candidate document-change impact assessments can be imported into a local review registry at `~/.open-ectd-validator/impact-reviews/registry.json`, outside submission packages. Each candidate module/section becomes an individually tracked review item associated with project, product, application, authority, source assessment and lifecycle evidence. Re-importing the same candidate is idempotent within the same project/product/application/authority scope.

The **Regulatory Impact Review Workspace** supports Pending, In Review, Confirmed, Rejected, Deferred and Needs More Information states; owner assignment; reviewer and rationale capture; evidence-file references with SHA-256 fingerprints; and append-only operational audit events. Confirmed and Rejected decisions require a named reviewer and documented rationale. Evidence files remain at their original locations; the registry stores their path and fingerprint rather than copying or modifying them.

The **Regulatory Impact Portfolio Dashboard** aggregates review workload across applications and authorities. It provides:
- Portfolio totals for active, confirmed, rejected and overdue-by-age review items.
- Application-level review totals and status distribution.
- CTD module and candidate-section distribution.
- Owner workload counts and unassigned review visibility.
- Filters for project, authority, review status and owner.
- A filtered, self-contained HTML portfolio export.
- Audit-event and reviewer-decision counts.

The default overdue indicator uses a configurable 72-hour operational age threshold measured from the review item's `created_at` timestamp. It is not a regulatory deadline or submission due-date calculation. Items without a parseable creation timestamp are not classified as overdue. Reviewer workload is not a performance ranking, and reviewer-confirmed/rejected decisions are not regulatory authority determinations.

The registry is local to the current user profile. It is not a multi-user database or concurrent collaboration service. Back up the registry and any referenced evidence files using the organization's records-management process. The audit trail is operational history, not a cryptographically tamper-proof record. No original eCTD submission files are changed by this workflow.


## Regulatory Change-to-Submission Traceability

The **Regulatory Change-to-Submission Traceability** workspace links a regulatory specification comparison to explicit project, product, application, authority and document-version records. Import a specification comparison JSON produced by the Regulatory Specification Comparator, identify the source authority/title and version pair, then create one or more application/document links.

The local registry is stored at `~/.open-ectd-validator/traceability/registry.json`, outside eCTD submission packages. It preserves:
- Source comparison ID, old/new source document SHA-256 fingerprints, filenames, candidate criterion identifiers, semantic classifications and comparison summary.
- Authority, source title/reference, old and new source versions, and candidate effective date.
- Project/product/application/authority mapping and document ID/path, old/new document versions, eCTD sequence and lifecycle operation.
- Links to existing impact-review IDs, reviewer applicability decisions, rationale, owner and target date.
- Implementation evidence references, evidence type, outcome, recorder, optional local file path and SHA-256 fingerprint.
- Append-only operational audit events for registration, application linking, reviewer decisions, implementation status and evidence records.

Applicability decisions are Pending, Applicable, Not Applicable or Needs Assessment. A final Applicable/Not Applicable decision requires a reviewer and written rationale. Effective dates are stored as candidates and remain unverified until a reviewer confirms them against the controlling source. Implementation states are Not Assessed, Not Applicable, Planned, In Progress, Implemented and Verified. Verified requires a reviewer rationale and at least one recorded passing/verified evidence item. Evidence files are not copied or changed; only their location and fingerprint are recorded.

The traceability matrix reports regulatory changes, linked applications/documents, document versions, review decision, implementation owner/status and evidence count. Filters are available in the engine API, and a self-contained HTML report can be exported. Registry writes use an atomic temporary-file replacement. Re-importing the same source comparison is idempotent by comparison/source fingerprint; repeated application/document links are deduplicated.

This is a local single-user registry, not a concurrent multi-user collaboration platform. Audit history is operational and not tamper-proof. User-entered document versions do not prove deployed content identity unless corroborated by evidence. A link does not establish legal applicability, regulatory impact, a deadline or authority acceptance. Verified implementation is a reviewer workflow state, not regulator approval. No source specification or eCTD package is modified.


### ICH Study Tagging File (STF) DTD validation

The desktop validator can optionally validate conventionally named `stf-*.xml` documents beneath detected four-digit sequence folders against a separately selected local ICH STF DTD. STF validation is intentionally separate from the eCTD backbone `index.xml` DTD check.

The currently supported reference package is **ICH STF DTD 2.2**, listed by FDA for eCTD v3.2.2 submissions. The ICH STF specification describes the `ectd:study` root, the `dtd-version` attribute, and the `stf-<study-id>.xml` naming convention. The published MD5 for the ICH STF DTD is `0972c10a4dadf3df5d2f41b2026a4a5c`; the validator reports whether the selected DTD file matches this digest. The FDA standards table separately lists the backbone specification 3.2.2, STF specification 2.6.1, and ICH-STF DTD 2.2. The current FDA validation criteria include STF version consistency criteria 1765 and 1782.

Implemented checks:
- Local DTD validation for detected `stf-*.xml` files only. Ordinary XML files are not assumed to be STF documents.
- Offline-only DTD loading with local companion-module checks. Network DTD references and dependencies escaping the selected package are rejected.
- DTD package checksum provenance against the published ICH digest.
- An independent version metadata pre-check comparing the STF XML `dtd-version` with the referencing backbone leaf's `version` attribute.
- Informational coverage when no conventionally named STF files are detected. STF absence is not automatically treated as an error because applicability is regional and submission-specific. The ICH STF specification describes STF as required for applicable US study submissions, not required in Europe, and not allowed in Japan; always apply the current regional guidance.

To run it, select the **ICH STF DTD v2.2** separately in the desktop application. Keep its companion files in their original relative locations. The ICH backbone DTD and STF DTD are distinct packages and must not be interchanged.

**Limitations:** the current STF adapter targets DTD 2.2 and the documented filename convention. It does not implement every FDA STF validation criterion, all regional applicability rules, the STF controlled-vocabulary catalogue, or a complete cross-document study-tag consistency engine. The leaf-version comparison is a conservative metadata pre-check, not a complete implementation of FDA criteria 1765/1782. No submission content is changed.


### ICH Appendix 2 evaluator traceability

The 85-rule catalogue has a dedicated [evaluator-to-execution-to-test audit](docs/ICH_V4_APPENDIX2_EVALUATOR_AUDIT.md). It distinguishes message-level evaluators from XML/schema, controlled-vocabulary, package and history-dependent execution paths, and records where focused regression evidence is explicit versus shared or still missing. The runtime YAML catalogue currently classifies 44 rules as implemented and 12 as partial; the remaining rules are conditional on history, regional data, a schema package or a submission root. This is a testability and scope register, not a claim of complete regulatory validation.

### ICH v4.0 Appendix 2 rule execution and v1.7 verification

The repository now includes a declarative catalogue of all **85 unique validation rule identifiers** in Appendix 2 of the ICH Implementation Guide v1.7. The catalogue records each rule's category, title, printed guide page, evaluator, applicability and implementation status. See [the full rule-by-rule coverage matrix](docs/ICH_V4_0_V1_7_APPENDIX_2_COVERAGE.md).

Current catalogue distribution:
- 44 implemented checks.
- 9 partial checks, where executable pre-check logic does not establish the complete normative condition or full package context.
- 11 checks requiring regional vocabulary or implementation configuration.
- 8 checks requiring application or cross-sequence history.
- 10 package checks that execute when the complete submission package root is supplied.
- 1 check requiring a selected local ICH schema package.
- 2 not yet implemented checks.

The desktop v4.0 message workspace reports executed, skipped and partial rule IDs. The write_v4_rule_coverage_reports API exports JSON, Markdown and CSV coverage reports. Rule failures are reported as errors because Appendix 2 states that a submission unit failing one or more message validation criteria is returned for correction and resubmission.

The supplied official ICH-linked v1.7 ZIP was inspected on 2026-12-12:
- Implementation Guide PDF v1.7, 139 pages.
- 21 XSD files in the schema package.
- multicacheschemas/PORP_IN000001UV.xsd compiled successfully with the local-only schema loader.
- A schema-valid XML fixture passed; a negative fixture with an invalid fixed ITSVersion value was rejected.
- Archive, PDF and schema-inventory SHA-256 fingerprints are recorded in profiles/ectd_v4_0_package_manifest.yaml.

The archive itself is not bundled in this repository. To rerun the real-package integration test, extract the official ICH v1.7 ZIP, set OPEN_ECTD_ICH_V4_SCHEMA_ROOT to the extracted ICH_eCTD_v4_SchemaFiles directory, and run the test suite. Without that environment variable, the integration test is skipped; CI continues to use controlled test schemas for its normal regression suite. The local fingerprints document the inspected artefact but do not independently authenticate its provenance.

History-dependent rule execution now includes:
- eCTD4-014 and eCTD4-015: initial sequence and sequence uniqueness within an application.
- eCTD4-025 and eCTD4-026: Context of Use group matching and prior-active relationship checks.
- eCTD4-068: Keyword Definition display-name consistency across application history.
- eCTD4-076: Document Reference resolution across the supplied message history.
- eCTD4-080: suspension requires a previously submitted active Context of Use.
- Multi-message regression manifests can test valid replacement, invalid Context Group changes, unresolved links and sequence collisions against a selected schema release.

Rules requiring full regional code inventories, v3.2.2 transition mapping (eCTD4-078) and complete message-header regional OID configuration remain conditional or unsupported. The Appendix 2 catalogue is harmonized ICH scope only; regional Module 1 requirements remain separate.

Primary references:
- ICH, [Study Tagging File Specification and Related Files](https://admin.ich.org/page/study-tagging-file-specification-and-related-files) (published DTD checksum and package files).
- ICH, [The eCTD Backbone Files Specification for Study Tagging Files v2.6.1](https://admin.ich.org/sites/default/files/inline-files/STFV2-6-1_0.pdf) (STF structure and naming convention).
- FDA, [eCTD Submission Standards for eCTD v3.2.2 and Regional M1](https://www.fda.gov/drugs/electronic-regulatory-submission-and-review/ectd-submission-standards-ectd-v322-and-regional-m1) (current supported package versions).
- FDA, [Specifications for eCTD Validation Criteria, version 4.7](https://www.fda.gov/media/87056/download) (STF criteria 1765 and 1782).


### v3.2.2 sequence integrity and official package baseline

The generic v3.2.2 inspection now checks that each leaf href is package-relative, remains inside its own sequence folder, does not traverse a symbolic link, and resolves to an existing file. Where a leaf declares `checksum` and `checksum-type`, the current verifier validates MD5 values against the referenced file. Unknown algorithms are reported as unverified rather than guessed. Missing checksum metadata is surfaced as a warning for review. The existing per-sequence `index-md5.txt` check remains separate and verifies the checksum of `index.xml`.

The version inventory is maintained in [`profiles/fda_ectd_3_2_2_package_manifest.yaml`](profiles/fda_ectd_3_2_2_package_manifest.yaml). It records the FDA v3.2.2 baseline checked on 2026-12-12, including the ICH backbone specification 3.2.2 and DTD 3.2, STF specification 2.6.1 and DTD 2.2, FDA US Regional DTD 3.3, Regional M1 specification 2.6, FDA Validation Criteria 4.7, Technical Conformance Guide 1.9, File Format Specification 9.3, PDF Specifications 4.1, Transmission Specifications 2.0, CTOC 2.3.5 and Valid Values 6.0. Published MD5 digests are recorded only for resources for which the standards body publishes a digest.

The manifest is a traceable reference snapshot, not an automatic regulatory update service and not a bundled package. DTD validation still requires the user to select the correct official local package and its companion files. The manifest's presence does not mean every listed resource is executable or fully validated by this application.


The sequence integrity layer also reports missing `index-md5.txt` files as review warnings, verifies leaf-declared MD5 checksums where supplied, and identifies unreferenced files in CTD module folders as **informational orphan candidates**. Orphan candidates are not errors: some support files or region-specific artefacts may require contextual review. The inventory deliberately does not label every unreferenced file in the entire sequence as invalid, and it does not claim that MD5 provides authenticity or tamper-proof security.


## eCTD v4.0 harmonized message schema and controlled-vocabulary workbench

The v4.0 path is deliberately separate from v3.2.2. It does not parse v3 `index.xml`, leaf elements, four-digit sequence folders, STF files, or v3 lifecycle attributes.

### Local ICH message schema package

The **eCTD v4.0 Package Workbench** is available from the desktop application. Select the extracted official ICH schema package, preserving the directory names in the archive. The v1.7 archive inspected here contains `coreschemas/` and `multicacheschemas/`; the package inspector accepts either `schema/` or `multicacheschemas/` as the message-schema directory. The workbench inventories local XSD files, allows the operator to select the appropriate message entry-point schema, and validates a selected XML message against it.

Schema imports and includes are resolved locally within the selected package directory. Network references, absolute paths, missing dependencies, and paths escaping the package are rejected. The validator does not guess which XSD is the correct entry point: that selection must be made using the official package documentation and message type. A successful result means only that the selected XML message validates against the selected harmonized XSD. It does not validate regional Module 1, all business rules, controlled-vocabulary semantics, document references, or a complete eCTD submission.

### Versioned Genericode controlled vocabularies

The workbench can import a local OASIS Genericode CodeList file. The operator explicitly supplies:
- Vocabulary identifier and release version.
- The exact Genericode `ColumnRef` used for codes.
- An optional `ColumnRef` used for labels.

The importer preserves codes and labels, rejects duplicate codes, blocks external entity/network resolution, and records the source filename and SHA-256 fingerprint. Multiple versions of the same vocabulary can coexist. Code validation must specify the required version when more than one is loaded; the registry never silently substitutes a different release. Imported vocabularies remain in the current workbench session and source packages are not modified.

The initial ICH reference baseline is tracked in [`profiles/ectd_v4_0_package_manifest.yaml`](profiles/ectd_v4_0_package_manifest.yaml): ICH Implementation Guide Package v1.7, ICH Controlled Vocabulary Package v1.0.3, and ICH Code List v7.0. The manifest also records separate FDA and EU regional package versions for planning. Those regional packages are not loaded as if they were harmonized ICH resources.

### Regulatory boundaries and version management

ICH publishes the harmonized schema files with the Implementation Guide Package and requires the original schema folder structure to be preserved. The v1.7 ZIP inspected for this project uses `coreschemas/` and `multicacheschemas/`, although the ICH webpage describes the second directory generically as `schema`. The ICH Controlled Vocabulary Package is separate and includes Genericode files. Use the exact package release that applies to the target authority and submission date.

As of the checked baseline:
- ICH Implementation Guide v1.7 and Controlled Vocabulary Package v1.0.3 were endorsed in June 2026; the ICH Code List is v7.0.
- FDA Regional eCTD v4.0 Module 1 IG v1.9 and Regional CV package v1.2 have support beginning 2026-09-28.
- EU eCTD v4.0 IG v1.3 (December 2026) is identified by EMA as a draft; EU Controlled Vocabularies v4 were published in December 2026. EU validation criteria v1.1 are final.

The harmonized ICH schema and CV packages are not a substitute for authority-specific regional requirements. The current workbench provides executable local schema validation and explicit Genericode code-list loading; it does not yet implement Context of Use graph semantics, complete message-level business validation, FDA Regional M1 rules, EU Regional M1 rules, or full eCTD v4.0 validation criteria. See the versioned reference profiles for their implementation status.

### eCTD v4.0 message parsing, Context of Use intelligence and lifecycle

The next v4.0 layer maps the published HL7 RPS message hierarchy into the v4 domain model. The parser reads the message identifier, application and submission-unit identifiers, sequence number, Context of Use identifiers, code/codeSystem, status, priority, related Context of Use references, application-scoped Keyword Definitions and coded display-name values, Document References, and Document metadata including title, media type, language, file reference and integrity-check metadata. XML parsing is local and hardened against external entities and network access.

The parser is intentionally separate from schema validation. Use validate_and_parse_v4_message(...) to select a local official XSD entry point, enforce an exact declared ICH Implementation Guide release, validate the XML and then map the message. A parsed message is not automatically a schema-valid or regionally valid message. The desktop **Analyze eCTD v4.0 messages and Context of Use** workspace supports selecting multiple submissionunit.xml files, validates each against the selected XSD, orders valid messages by sequence number, and displays document relationships, lifecycle events, reuse links and vocabulary findings.

The relationship analyser checks:
- Missing and duplicate Context of Use identifiers.
- Active Context of Use elements without a Document Reference.
- Suspended Context of Use elements that still carry a Document Reference.
- Unresolved Document Reference identifiers across the ordered message history.
- Duplicate Document identifiers, unreferenced declared Documents, duplicate/self Related Context of Use links.
- Context of Use code/codeSystem metadata gaps.

The lifecycle analyser is v4-specific. It treats lifecycle operations as changes to Context of Use, not to Document entities:
- A Context of Use can be suspended by submitting its existing identifier with statusCode="suspended".
- A replacement Context of Use identifies a previously submitted active Context of Use through relatedContextOfUse. Suspended and obsolete Context of Use identifiers are not valid replacement targets.
- Replacement preserves the Context of Use code/codeSystem and keyword combination.
- One-to-one, one-to-many and many-to-one replacement relationships are represented by explicit related identifiers; the engine also supports many-to-many references.
- Suspended or obsolete Context of Use identifiers cannot be reactivated.
- Document identifiers can be reused by multiple Context of Use elements and across supplied submission-unit history.
- v3.2.2 forward-compatibility Leaf References are recognized as external legacy identifiers and reported for review rather than misclassified as missing v4.0 records. Full verification requires the originating v3.2.2 dossier history.

The vocabulary field mapping profile is profiles/ectd_v4_0_vocabulary_field_mappings.yaml. It pins the ICH Context of Use field to Code List version 6 and the Keyword Definition Type field to version 4, both under CV Package v1.0.3 / workbook v7.0. The package-level manifest and field map are profiles/ectd_v4_0_cv_package_manifest.yaml and profiles/ectd_v4_0_cv_field_mappings.yaml. These per-list versions must not be confused with the workbook's overall version 7.0.

**Regression coverage:** tests exercise the RPS message structure, identifier and document parsing, missing/duplicate/dangling relationships, suspension, replacement, invalid context-group changes, document reuse and exact-release vocabulary validation. The reusable run_v4_regression_suite(...) API reads a YAML fixture manifest pinned to an ICH IG release, validates positive and negative fixtures against a selected local XSD, and checks expected relationship-rule IDs. The selected release must match the manifest. The schema inventory is fingerprinted, but its hash does not authenticate package provenance. The repository does not bundle ICH schema or Genericode packages. To test against a real official release, supply the locally downloaded ICH v1.7 schema package and exact message entry-point XSD. Test fixtures in this repository are implementation regression fixtures, not regulator-issued sample submissions.

**Scope boundary:** the ICH package defines the harmonized message for Modules 2–5 and requires regional Module 1 implementation guides for a complete submission. This layer does not implement FDA/EMA regional business rules, complete ICH Appendix 2 validation criteria, full dossier-wide document-content equivalence, or authority acceptance. The parser records relative file references as supplied; safe package-root resolution and file/checksum verification remain separate validation steps.

Primary references:
- ICH, [eCTD v4.0 Implementation Guide Package v1.7 and Controlled Vocabulary Package v1.0.3](https://ich.org/guidelines-products/estri/ich-electronic-common-technical-document-ectd-v4-0/).
- ICH, [eCTD v4.0 Support Documentation](https://admin.ich.org/sites/default/files/inline-files/eCTDv4_0_SupportDocumentation_v1_6_0.pdf), sections on Context of Use, Document Reference, lifecycle and reuse.
- FDA, [eCTD v4.0 standards and Regional Module 1 resources](https://www.fda.gov/drugs/electronic-regulatory-submission-and-review/ectd-submission-standards-ectd-v40-and-regional-m1).


### ICH eCTD v4.0 Controlled Vocabulary Package v1.0.3

The official ICH CV package v1.0.3 was inspected from the operator-provided ZIP. The package contains the Code List workbook v7.0 and a nested Genericode archive. The importer in open_ectd_validator.v4.ich_cv_package reads the nested archive locally, validates its expected inventory, and registers each Genericode CodeList using its embedded ShortName, Version, CanonicalVersionUri, code values and status metadata. It does not infer a code system from a code value or silently substitute another release.

Package inventory verified from the supplied archive:
- 10 Genericode code lists, including 8 OID-bearing lists and 2 lists without a message code-system OID.
- 381 total code entries: 379 Active and 2 Retired.
- Current list versions: Context of Use 6; Document Type 4; Duration 2; Keyword Definition Type 4; Route of Administration 2; Species 2; Type of Control 2; Study Group Order 2; Context of Use Status 2; XML Types 2.
- SHA-256 fingerprints for the uploaded package, workbook, nested Genericode archive and each code-list XML are recorded in profiles/ectd_v4_0_cv_package_manifest.yaml. The uploaded ZIP fingerprint is an artifact fingerprint, not an ICH-published checksum.

To execute the package-backed checks, select the local CV ZIP using **Choose ICH CV package ZIP** in the eCTD v4.0 Message Intelligence workspace, or pass it to validate_v4_ich_rules(..., cv_package_file="path/to/eCTD_v4.0_CV_Package_v1.0.3_0.zip"). The package path is optional. Without it, vocabulary-dependent checks remain conditional and are not silently treated as passed. With it, the current implementation executes ICH OID-matched vocabulary checks for Context of Use, Keyword Definition Type, ICH-coded Context of Use keywords and coded Keyword Definition values, plus code active/retired status checks. Package version and SHA-256 are attached to the rule-engine result.

**Current boundaries:** eCTD4-032 is limited to ICH code systems identified by OID; regional and sender-defined vocabularies still require their own profile. eCTD4-070 and eCTD4-071 remain unimplemented because the workbook's required/optional Context of Use heading-to-keyword matrix has not yet been converted into an executable evaluator. The Study Group Order code-system exception is represented separately. The package does not supply regional Module 1 vocabularies, and importing it alone does not establish complete v4.0 validation coverage.

### ICH v4.0 Context of Use keyword matrix

When the official ICH CV Package v1.0.3 ZIP is selected, the validator reads the
ICH Context of Use worksheet in Code List v7 and imports the active heading
rows with their required (R) and optional (O) keyword-type assignments.
The matrix is resolved against Context of Use keywords using:

- ICH controlled-vocabulary code-system OIDs for external controlled keywords.
- The keyword code and code-system pair matched to application-level
  keywordDefinition/value/item/code for sender-defined keywords.
- keywordDefinition/code, validated against the ICH Keyword Definition Type list,
  to identify the sender-defined keyword type.

Rules eCTD4-070 (required keyword types) and eCTD4-071 (keyword type permitted
for the heading) now execute for ICH Context of Use headings. Unknown or
regional code systems are deliberately deferred to regional profiles. This
does not provide regional Module 1 matrix coverage or establish full v4.0
conformance. The rules remain partial until those regional mappings are added.
Workbook parsing uses openpyxl and is performed locally; no network lookup is
used.


### ICH eCTD v4.0 Keyword Type uniqueness

The eCTD4-072 evaluator resolves each Context of Use keyword to its Keyword
Type before checking uniqueness. It therefore detects two different sender-defined
keyword values that resolve to the same type, rather than treating a repeated
code/codeSystem pair as the only duplicate. ICH controlled-vocabulary OIDs are
resolved from the selected CV package; sender-defined values are resolved through
application-level Keyword Definitions. A type may appear once in each separate
Context of Use. Unknown or regional code systems are not inferred, so eCTD4-072
remains partial until authority-specific vocabulary mappings are configured.
The rule is skipped when no ICH CV package is supplied.


### Study Id and Study Title format (eCTD4-073)

The Study Id and Study Title keyword definition check enforces the
`studyID_$studyTitle` structure: exactly one `_$` separator, with non-empty
values on both sides. Titles may contain spaces. The submitted display name is
not rewritten or normalized. Missing display names and multiple value items
are handled by their separate rules, eCTD4-058 and eCTD4-057.


### Folder path character validation (eCTD4-074)

The package validator now checks each document `text.reference@value` path
against the allowable character set in ICH eCTD v4.0 Implementation Guide
v1.7, section 5.2.1. It accepts ASCII letters and digits plus
`$ - _ + ! ' ( )`, with forward slash as the path separator. A period is
accepted in the final filename component for the file extension, but not in
folder components. Asterisk and other unlisted characters are rejected.
This check runs only when a local submission package root is selected and
is evaluated even when the referenced file is missing (so character and
existence findings remain distinct); regional Module 1 exceptions are not
inferred.

The check is covered by regression cases for the full listed special-character
set, an invalid folder character, an invalid filename character, and a period
inside a folder name. It is an independent pre-check and does not establish
complete FDA or regional validation.

Reference: ICH, [eCTD v4.0 Implementation Guide Package v1.7](https://ich.org/guidelines-products/estri/ich-electronic-common-technical-document-ectd-v4-0/),
section 5.2.1, Allowable Characters. FDA lists eCTD4-074 as a high-severity
business rule in its [October 2026 eCTD v4.0 Validation Criteria](https://www.fda.gov/media/194434/download).


### Genericode importer regression coverage

The shared eCTD v4.0 Genericode importer has a focused regression suite in
`tests/test_genericode_importer.py`. It covers namespaced and non-namespaced
CodeLists, both supported ColumnRef representations, explicit code-column
selection, label/status preservation, duplicate codes, malformed or incorrect
XML roots, invalid inputs, and a negative external-entity expansion test.

These are importer-behaviour tests using synthetic fixtures. They do not
establish that any regional authority's official Genericode package has been
ingested or validated. Regional vocabulary identifiers, versions, OIDs,
column mappings, and regulatory meaning must still be sourced from the
corresponding official package and recorded with provenance.


### Version-aware OID registry and vocabulary comparison

The v4.0 infrastructure now includes `open_ectd_validator.v4.oid_registry`:

- `OIDRegistry` stores explicit authority, region, vocabulary ID, release, OID and optional source provenance. Resolution requires the exact authority/region/vocabulary/release key.
- `find_oid()` returns all exact registrations for an OID rather than silently choosing one when an identifier is shared.
- `compare_vocabularies()` reports added codes, removed codes, changed labels and changed declared statuses between two releases, and separately flags an explicitly supplied OID change.
- Duplicate registrations, missing identity/version fields and malformed dotted-decimal OIDs are rejected.

The comparison is descriptive, not a regulatory impact decision. A removed code is not automatically equivalent to a retired code, and a changed label does not establish semantic equivalence. The engine does not infer mappings between authority vocabularies, does not assign PMDA OIDs from public-index metadata, and does not yet consume the PMDA OID workbook. Official regional source files and their exact field layouts remain required before registering real PMDA records.


### Version-aware eCTD v4.0 OID registry

The OID registry implementation is in `open_ectd_validator.v4.oid_registry`.
It supports exact authority/region/vocabulary/release registration keys,
dotted-decimal OID validation, source provenance, exact OID lookup without
implicit precedence, and conflict auditing within an authority/region/release
track. YAML registries can be loaded with `load_oid_registry(path)`.

The starter registry at `profiles/ectd_v4_0_oid_registry.yaml` contains only
two ICH registrations whose OIDs and source fingerprints are recorded in the
repository's imported ICH CV package manifest. It is deliberately not presented
as a complete ICH catalogue. PMDA OID registrations remain pending inspection
of the official Japanese OID listing and associated Genericode package.

The vocabulary comparison function reports added and removed codes, label
changes, status changes, and OID changes between two explicitly selected
releases of the same vocabulary. A changed label or status is surfaced as a
difference for review; it is not automatically interpreted as a regulatory
rule change or migration instruction.

### Vocabulary Change Intelligence and review evidence

The v4.0 vocabulary change-intelligence API compares two explicitly selected
releases of the same vocabulary and produces deterministic JSON and CSV reports.
It records added and removed codes, label changes, declared-status changes,
source filenames and SHA-256 fingerprints, release versions, and OID changes
as a separate record. CSV output includes a distinct OID-change row so an OID
change cannot be mistaken for a code addition or removal.

Example:

```python
from open_ectd_validator.v4 import (
    ReviewDecision,
    build_vocabulary_change_report,
    export_change_report_csv,
    export_change_report_json,
)

report = build_vocabulary_change_report(
    previous_release,
    current_release,
    authority="ICH",
    region="GLOBAL",
    decisions=[
        ReviewDecision(
            change_type="removed",
            code="EXAMPLE",
            decision="needs_investigation",
            rationale="Confirm the release note and submission applicability.",
            evidence_reference="release-notes.pdf#page=4",
            reviewer="Regulatory reviewer",
        )
    ],
)
export_change_report_json(report, "vocabulary-changes.json")
export_change_report_csv(report, "vocabulary-changes.csv")
```

Review decisions are limited to pending, accepted, rejected, and
needs-investigation. A non-pending decision requires a rationale; decisions
must refer to a detected change and duplicates are rejected. Evidence
references and reviewer names are retained as supplied, not independently
authenticated. Reviewer decisions are workflow annotations, not regulatory
determinations. The report deliberately does not infer semantic equivalence,
regulatory impact, submission applicability, or migration instructions.


### Historical snapshot source verification and evidence admission

The v4.0 history API now includes a separate source-backed verification layer:

```python
from open_ectd_validator.v4 import (
    verify_history_snapshot_source,
    admit_verified_history_snapshot,
)

verification = verify_history_snapshot_source(
    stored_snapshot,
    dossier_root="/path/to/operator-selected/dossier",
    schema_file="/path/to/official/ich/message-entry.xsd",
    schema_package_root="/path/to/official/ich/package",
)
# A reviewer decision is still required; verification alone does not admit.
admission = admit_verified_history_snapshot(
    stored_snapshot, verification, reviewer_decision
)
```

Resolution treats the stored source filename as untrusted and searches only
within the operator-selected dossier root. The workbench can instead accept an
operator-selected exact XML path, but only when the file is inside that root,
has no symlink path component, and matches the recorded filename. No match,
multiple matches, changed source bytes, schema errors, identity differences,
or normalized-content differences prevent verification. A snapshot can be
admitted only when the review decision selects that exact snapshot and
source/schema verification succeeds. A deferred decision never admits content.

This API does not modify the dossier, snapshot store, reviewer log, or evaluator
input. It is not a signed provenance system. The workbench integration is
documented below; do not treat a verification result alone as automatic
rule-engine history.


### Workbench admission workflow

The v4.0 Message Intelligence workbench now exposes the separate historical
evidence workflow:

1. Load the snapshot JSONL store and the reviewer decision log.
2. Select the discovered-versus-stored comparison row.
3. Select the official ICH schema package and exact message entry-point XSD.
4. Choose the source dossier root and explicitly select the exact original
   XML file. The selected file must remain within the dossier root, must not
   traverse symlinks, and must match the snapshot's recorded source filename.
5. Revalidate source bytes, schema validity, message identity and normalized
   fingerprint. A post-validation source hash check detects changes during
   verification.
6. Record the result in a separate append-only, hash-chained admission evidence
   JSONL ledger.

The comparison table distinguishes **Not verified**, **Verified, not admitted**
and **Admitted**. Failed verification attempts are retained as evidence too.
Only a reviewer-selected snapshot with successful verification can be admitted.
Deferred decisions cannot admit. The ledger is separate from the source dossier,
snapshot store and reviewer decision log. It is tamper-evident bookkeeping, not
a digital signature or concurrency-safe database.

For a **stored-only** comparison row, the operator can select the exact
original XML, record or load a reviewer decision to retain the stored version,
and revalidate/admit that snapshot. A successful admission adds the reparsed
message to a separate, session-scoped explicit-history candidate set. The
Evaluate admitted history action then combines those explicitly admitted
stored-only candidates with the currently loaded schema-validated messages,
rechecks the exact reviewer decision and admission ledger, and revalidates the
same selected XML path again before execution. A new standard analysis run
clears the session-scoped additions. Stored JSONL records are never imported
automatically.

The workflow still requires the regional profile/population gate and a separate
operator completeness attestation. The attestation is not independent proof
that the dossier history is complete. Two-way histories remain blocked pending
verified sender/party mapping. No history-dependent Appendix 2 rule is promoted
by this increment.

CI evidence for the historical admission workflow: [run #916](https://github.com/Veerendra-KM/open-ectd-validator/actions/runs/50014292008), commit `53056fc5ed70f7662a24b4617dfe33187ee865e4`: 508 passed, 3 skipped, 0 failed.


### Explicit admitted-history evaluator boundary

The v4.0 history workbench now has a separate programmatic bridge in `v4/history_context.py`. Callers must provide the exact parsed message, its integrity-checked snapshot, and its successful source-revalidation/admission result. The context builder rechecks snapshot integrity, recomputes the normalized message fingerprint, requires the original source SHA-256, checks the admission and verification identities/fingerprints, rejects unadmitted or unverified records, rejects cross-application evidence and duplicate sequence/message identities, and orders accepted entries numerically.

The explicit `evaluate_v4_admitted_history()` entry point executes no history rules unless the operator also supplies a non-empty application-history completeness attestation. Individual source-file admissions do not prove that all historical submissions have been supplied. The returned evaluation carries the reviewer decision IDs used as evidence references and states that completeness remains an operator assertion. This bridge is opt-in and does not make the standard per-message validator read an admission ledger. No Appendix 2 catalogue status is promoted by this increment.


The admitted-history evaluation result now includes one `V4HistoryFindingEvidence` record for each emitted history finding. Each record links the rule finding to the selected reviewer decision IDs, original-source SHA-256 fingerprints, normalized-message SHA-256 fingerprints, schema-package SHA-256 fingerprints, reviewer identities and the completeness attestation. This is an explicit traceability envelope over the admitted input set; it does not claim that every input record is independently causal for every finding or prove that the dossier is complete.


## Validation error database

A versioned, offline validation error database is included at
`src/open_ectd_validator/data/validation_error_database.json`. It provides
stable diagnostic codes, severity, authority/version scope, detection stage,
remediation guidance and source/implementation references. A separate
regulatory-rule index preserves effective dates and implementation boundaries.
FDA US-eCTD4-562 and -563 remain explicitly not implemented/not evaluable in
the starter catalogue. See [Validation Error Database](docs/VALIDATION_ERROR_DATABASE.md).


The desktop application also includes an **offline Validation Error Knowledge Base** explorer. It supports free-text search and filters by authority, eCTD version, category and severity, and displays diagnostic remediation and source references. Regulatory rule references are shown separately with their implementation status and interpretation boundaries.
