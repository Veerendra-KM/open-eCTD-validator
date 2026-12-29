# Industry Reliability Gap Assessment

**Assessment date:** 2026-12-29  
**Repository:** open-eCTD-validator  
**Purpose:** Define the evidence and engineering work required before this project can be represented as an industry-reliable eCTD validation product.

## 1. Executive assessment

The repository has a substantial working foundation: an offline-first Python/PySide6 application, CLI, profile-driven validation, eCTD v3.2.2 and v4.0 work, regional rule catalogues, selected FDA and PMDA pre-checks, PDF analysis, reporting, review workflows, analytics and regulatory-change workspaces.

This is not yet evidence of parity with a commercial validator or of regulatory acceptance. Current coverage ledgers explicitly contain partial, conditional and not-implemented criteria. The capability-register code-presence measure is 44/76 (57.9%) as of this assessment; it is not a verified-completion or compliance percentage. The ICH Appendix 2 ledger separately records 58/85 implemented (68.2%), 10 partial and 17 conditional. The FDA v4.0 ledger records 49/63 scoped independent pre-checks, 11 partial and 3 not implemented. These counts describe different denominators and must never be combined into one regulatory-compliance score.

## 2. Definition of industry reliability

For this project, an industry-reliable release should mean all of the following are evidenced for a named release and a clearly declared authority/version scope:

1. Every in-scope regulatory requirement is traceable to an authoritative source, exact version, effective date, applicability rule, executable implementation and positive/negative regression evidence.
2. Official schemas, DTDs, controlled vocabularies, file-format specifications and regional packages are complete, integrity-checked, versioned and selected deterministically.
3. The same input and configuration produce deterministic findings and reproducible reports.
4. The validator safely handles hostile, malformed, oversized and ambiguous input without modifying source dossiers or silently suppressing errors.
5. End-to-end tests use representative, legally usable real-world and synthetic submissions, including multi-sequence and forward-compatibility histories.
6. Release artifacts are reproducible, dependency-controlled, security-scanned, versioned and installable on clean supported machines without network access when offline mode is claimed.
7. Operators can see the exact scope, rules executed, rules skipped, rules not evaluable, source package versions, limitations and evidence behind each finding.
8. A formal quality process controls requirements, changes, defects, release approvals, rollback and support.

A green test suite is necessary but is not sufficient for any of these claims.

## 3. Prioritized engineering backlog

### P0: Regulatory correctness and source authority

- Build a single source-of-truth registry for every authority/version package. Store official URL, issuing authority, document/package ID, version, publication date, support start/end dates, retrieval timestamp, SHA-256 for every artifact, license/redistribution note, scope and supersession relationship.
- Inventory every member of each official ZIP, not just the PDF or workbook. Verify schema imports/includes, DTD entities, Genericode files, spreadsheets, XML samples, manifests and companion assets.
- Make source updates explicit and reviewable. A changed official package must create a source-diff report and identify affected profiles, rules, fixtures and expected outputs.
- Maintain criterion-level traceability: source section/page → exact criterion ID → applicability predicate → implementation function → diagnostic code → positive fixture → negative fixture → boundary/conditional fixture → expected output.
- Separate **implemented**, **partial**, **conditional**, **not applicable**, **not evaluable**, **not implemented** and **blocked by missing authoritative input**. Never silently turn a missing source package into a pass.
- Complete the in-scope FDA v3.2.2 and v4.0 requirements, ICH v1.7 Appendix 2, EU, Health Canada, TGA and PMDA scopes in an explicitly prioritized order. Do not advertise a region as supported merely because a YAML profile exists.
- Implement complete version and forward-compatibility semantics, including cross-version history mapping and application identity. A filename/root-shape recognition check is not sufficient to prove a dossier is valid.

### P0: Validation engine correctness

- Require every rule to declare its scope, prerequisites, severity, effective dates, authority/version, evidence extraction method and failure mode.
- Add a rule execution ledger to every run: executed, passed, failed, skipped, not applicable, not evaluable, blocked and reason. Make totals reconcile with the selected profile.
- Ensure rules cannot accidentally pass when input is missing, history is incomplete, a controlled vocabulary is unavailable or schema validation was not performed.
- Implement safe and deterministic XML processing. Keep network entity resolution disabled; enforce parser depth, file-size, node-count and processing-time limits; test namespace variants and malformed documents.
- Harden archive and filesystem handling against path traversal, symlink escape, ZIP bombs, duplicate paths, case-folding collisions, Unicode path ambiguity and time-of-check/time-of-use changes.
- Validate file extensions, MIME/content signatures, PDF structure, encryption, metadata, embedded fonts, bookmarks, links and annotations with criterion-specific tests. Clearly distinguish text-layer extraction from OCR and visual inspection.
- Add package-level checks for all sequence folders, cross-sequence file references, lifecycle operations, document reuse, checksums and history completeness.

### P0: Golden submissions and differential verification

- Create a curated corpus of known-good, known-bad and edge-case dossiers for each supported authority/version. Use synthetic fixtures for deterministic unit tests and permissioned/de-identified dossiers for realistic integration tests.
- For each criterion, include at least one positive, one negative, one boundary and one not-evaluable/conditional case where applicable.
- Include multi-sequence histories, replacements, append operations, deletes, reused documents, missing prior sequences, v3.2.2-to-v4.0 forward compatibility and malformed history.
- Preserve source hashes and expected outputs for every golden dossier. Changes to expected outputs require reviewer approval and a rationale.
- Use the FDA's optional eCTD v4.0 sample-submission feedback process as an external reality check for eligible sponsor/applicant testing. FDA feedback is useful evidence, but it is not a general certification of this open-source tool.
- Where licensed tools are available, compare findings on the same fixtures as a secondary differential check. Document disagreements; do not assume another vendor's output is authoritative merely because it is commercial.

### P1: Quality management and validation evidence

- Establish a lightweight software quality plan: intended use, excluded use, user requirements, functional requirements, risk classification, verification strategy, release criteria and change control.
- Maintain a requirements-to-test traceability matrix and a release evidence pack for every tagged version.
- Add risk-based test design for high-severity FDA High Errors and rules that could incorrectly indicate a submission is ready.
- Add mutation testing for critical rule predicates and parser boundaries. Measure branch/decision coverage on high-risk logic rather than relying on a single overall line-coverage percentage.
- Require peer review for regulatory rule changes, two-person approval for changes to official source baselines and signed release approval.
- Track defects by severity, affected rule/source version, detection method, root cause, corrective action and regression test.
- Maintain a known-limitations register and a public support matrix that distinguishes verified, partial, conditional and unsupported features.

### P1: Security and software supply chain

- Add automated static analysis, dependency vulnerability scanning, secret scanning, license policy checks and container image scanning to CI.
- Generate an SBOM for Python distributions and container images; retain build provenance and immutable artifact digests.
- Pin release dependencies and build tools, verify hashes, publish signed release artifacts and protect release tags.
- Define a vulnerability disclosure and patch process, supported dependency window and end-of-life policy.
- Test offline behavior on a clean Windows machine with networking disabled. Verify that runtime does not silently download schemas, vocabularies, fonts or other assets.
- Apply NIST SSDF practices proportionately to the project. Security scanning alone is not a secure development lifecycle.

### P1: Product and operational reliability

- Complete the Windows installer, upgrade/uninstall tests, clean-machine installation and offline dependency bundle.
- Add crash recovery, cancellation, progress reporting, bounded concurrency, large-dossier performance tests and actionable failure diagnostics.
- Ensure reports are deterministic, machine-readable, versioned and include source package hashes, rule execution states, tool version and configuration.
- Add safe project/workspace backup and restore, export integrity checks and data migration tests.
- Test accessibility, keyboard-only navigation, localization-ready messages and usability with regulatory publishing specialists.
- Document supported dossier sizes, operating systems, CPU/RAM expectations and performance limits.

### P1: Audit trail and electronic records

- Decide whether the product is only a local technical pre-check utility or will be used as a controlled system for regulated records, approvals or electronic signatures.
- If the intended use creates, modifies, maintains or relies on regulated electronic records, perform a documented applicability assessment for 21 CFR Part 11 and relevant predicate rules. Do not claim Part 11 compliance from the presence of an audit-log screen.
- If in scope, implement and validate identity management, access controls, authority checks, secure time source, audit-trail retention/retrieval, record copies, backup/restore, signature meaning and signature-to-record linkage as applicable.
- Clearly distinguish tamper-evident local logs from authenticated digital signatures, trusted timestamps and validated electronic records.

### P2: Interoperability and lifecycle maturity

- Stabilize a documented CLI contract and versioned JSON output schema.
- Provide batch validation, exit-code semantics, machine-readable run manifests and automation examples.
- Add plugin/adapter boundaries for new authority profiles without allowing profile code to bypass common safety controls.
- Publish migration guides, release notes, reproducible issue templates and a support lifecycle.
- Establish a controlled regulatory change-monitoring process with human approval before new source packages or rules become active.

## 4. Release gates

A release must not be described as industry-reliable until these gates are satisfied for the advertised scope:

| Gate | Minimum release evidence |
|---|---|
| Source authority | 100% of in-scope rules mapped to current official source versions and package hashes |
| Rule coverage | No unknown status for an in-scope mandatory criterion; all exclusions documented |
| Rule verification | Positive, negative, boundary and conditional tests for every high-risk rule |
| End-to-end | Golden submissions pass expected outcomes; multi-sequence and forward-compatibility paths covered |
| Safety | Hostile-input, path traversal, XML entity, archive bomb and resource exhaustion tests pass |
| Reproducibility | Same input/configuration produces identical normalized results and report manifests |
| Security | No unresolved critical/high release-blocking findings; SBOM and provenance retained |
| Installation | Clean-machine installation, upgrade, rollback and offline tests pass on supported Windows versions |
| Auditability | Every finding and skipped rule explains its source, execution state and evidence |
| Release governance | Approved requirements, test evidence, known limitations, change log and release sign-off |

These are proposed project acceptance gates, not a claim that any regulator has prescribed this exact checklist.

## 5. Immediate execution sequence

1. Finish post-merge CI for PR #201 and preserve its main-branch evidence.
2. Re-audit the 76-capability register and produce a row-level evidence matrix; do not infer strict completion from code presence.
3. Reconcile the FDA v4.0 criterion ledger against FDA Validation Criteria v1.7 and Regional IG v1.9, then prioritize remaining High Error criteria.
4. Complete ICH v1.7 conditional prerequisites: official schema package, regional vocabulary inputs, admitted history and submission-root gates.
5. Build the golden submission corpus and automated differential test harness.
6. Close XML/archive/PDF security and resource-limit gaps.
7. Complete clean Windows offline packaging, SBOM, provenance and release governance.
8. Run controlled sample submissions through FDA's optional feedback process where the sponsor/applicant eligibility requirements are met.

## 6. Official reference baseline

- FDA eCTD v4.0 submission standards: https://www.fda.gov/drugs/electronic-regulatory-submission-and-review/ectd-submission-standards-ectd-v40-and-regional-m1
- FDA eCTD v3.2.2 submission standards: https://www.fda.gov/drugs/electronic-regulatory-submission-and-review/ectd-submission-standards-ectd-v322-and-regional-m1
- FDA eCTD v4.0 Validation Criteria v1.7: https://www.fda.gov/media/194434/download
- FDA Data Standards Catalog (December 2026): https://www.fda.gov/regulatory-information/search-fda-guidance-documents/data-standards-catalog
- ICH eCTD v4.0 Implementation Guide v1.7 and CV package v1.0.3: https://ich.org/guidelines-products/estri/ich-electronic-common-technical-document-ectd-v4-0/
- FDA eCTD v4.0 sample submission feedback process: https://www.fda.gov/drugs/electronic-regulatory-submission-and-review/submit-ectd-v40-or-standardized-data-sample-fda
- FDA Part 11 Scope and Application guidance: https://www.fda.gov/regulatory-information/search-fda-guidance-documents/part-11-electronic-records-electronic-signatures-scope-and-application
- NIST Secure Software Development Framework (SP 800-218): https://csrc.nist.gov/pubs/sp/800/218/final

## 7. Claims and limitations

The project is an engineering tool intended to assist technical inspection and pre-submission quality review. Unless and until a scope-specific verification programme and external evidence are completed, it must not be marketed as FDA-approved, FDA-certified, PMDA-approved, regulator-equivalent, fully compliant or guaranteed to prevent submission rejection. A successful local validation run is not proof of regulatory acceptance.
