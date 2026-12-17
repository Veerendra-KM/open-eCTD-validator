# ICH eCTD v4.0 Appendix 2 Evaluator Audit

- **Audit baseline:** PR branch `work/pmda-v4-package-foundation`
- **Audited source:** ICH eCTD v4.0 Implementation Guide v1.7 rule catalogue and `src/open_ectd_validator/v4/rule_engine.py`
- **Catalogue size:** 85 rule entries / 85 distinct evaluator identifiers
- **Purpose:** identify evaluator-to-execution gaps before changing coverage status. This is an engineering audit, not a regulatory compliance statement.

## Audit method

1. Enumerate evaluator identifiers from `src/open_ectd_validator/data/v4_ich_appendix2_rules.yaml`.
2. Inspect the message rule dispatcher in `v4/rule_engine.py`.
3. Trace package, schema, and controlled-vocabulary rules to their dedicated modules rather than assuming every evaluator must appear as a local `_rule_check` branch.
4. Compare the catalogue status with executable behavior and tests.
5. Do not promote a rule to `implemented` without criterion-specific positive and negative fixtures.

A text-only search found 53 evaluator identifiers represented as direct branches in `_rule_check`. This is **not** a count of all implemented evaluators: XML parsing, schema validation, package checks, and controlled-vocabulary checks are delegated to dedicated functions/modules. The remaining identifiers require a module-by-module trace before they can be labelled missing.

## Resolved finding: eCTD4-043 through eCTD4-046

The Document identifier checks have now been separated into four non-overlapping responsibilities:

| Rule | Criterion responsibility | Executable behavior | Regression evidence |
|---|---|---|---|
| eCTD4-043 | Document identifier container is present | Detects a missing `document/id` element | Missing-container fixture asserts only eCTD4-043 |
| eCTD4-044 | Document identifier root has a non-empty value | Detects `id` present without `@root`, or with an empty root | Missing-root fixture asserts only eCTD4-044 |
| eCTD4-045 | Document identifier root is a UUID | Checks UUID syntax only when a root value is present | Malformed-root fixture asserts only eCTD4-045 |
| eCTD4-046 | Document identifier is unique | Detects duplicate document root values | Existing duplicate-identifier regression coverage |

### Source reconciliation

ICH eCTD v4.0 Implementation Guide v1.7, section 9.2.15.2.1 (`document.id`), specifies an `id` element with cardinality [1..1] and a `root` attribute with cardinality [1..1], whose allowed value is a valid UUID. The root is described as the global unique identifier of the document. The source package inspected for this branch is recorded in `profiles/ectd_v4_0_package_manifest.yaml` with the archive and PDF fingerprints.

The FDA October 2026 validation criteria provide a useful independent distinction: eCTD4-044 describes a missing `document.id@root` value, while eCTD4-045 explicitly describes a root value that is not a UUID. FDA criteria are used here as corroborating implementation detail; the harmonized requirement remains grounded in the ICH guide.

### Implementation decision

- eCTD4-043 now checks the existence of the `id` element, not the root attribute.
- eCTD4-044 now checks that `id@root` exists and is non-empty.
- eCTD4-045 remains the UUID-format check.
- eCTD4-046 remains the uniqueness check.
- The three new/updated focused tests assert that the missing-container, missing-root and malformed-UUID cases produce distinct rule IDs.

eCTD4-044 is therefore promoted from `not_implemented` to `implemented` within this explicit scope. This does not imply complete message schema validation; the selected local ICH schema remains a separate validation step.

## Audit guardrails

- Keep rule statuses evidence-based. A direct function name or catalogue evaluator string is not proof of executable coverage.
- Keep conditional rules conditional when required history, regional vocabulary, schema package, or submission root is absent.
- For every promoted rule, add a valid fixture, one or more invalid fixtures, and assertions for the exact rule ID.
- Preserve source guide version, package fingerprint, and applicability in findings.
- Do not claim complete ICH or regional validation from a green unit-test run.

## Next implementation checkpoint

Continue the evaluator trace for delegated package, controlled-vocabulary, schema, and history checks. Build a criterion-to-function-to-fixture matrix and select the next partial rule only after confirming source semantics and adding positive/negative fixtures.


## Full evaluator-to-execution-to-test trace (85 catalogue entries)

**Audit method (2026-12-16):** compared all 85 unique rule IDs and evaluator keys in `v4_ich_appendix2_rules.yaml` against the dispatch branches and dedicated execution paths in `v4/rule_engine.py`, then scanned `tests/test_v4_rule_engine.py` for test functions that explicitly contain each rule ID. A test name below means the function body contains the rule ID literal; it does not by itself prove exhaustive positive and negative fixtures. Shared fixture tests can exercise multiple rules.

### Catalogue status counts (source of truth: YAML catalogue)

| Status | Count |
|---|---:|
| implemented | 44 |
| partial | 12 |
| requires_history | 8 |
| requires_regional_data | 9 |
| requires_schema_package | 1 |
| requires_submission_root | 11 |
| not_implemented | 0 |
| **Total** | **85** |

### Rule-level trace

| Rule | Evaluator key | Execution route | Catalogue status | Explicit test-function reference |
|---|---|---|---|---|
| eCTD4-001 | xml_well_formed | XML parser entry gate | implemented | `test_ich_rule_engine_reports_well_formed_xml_failure` |
| eCTD4-002 | selected_ich_schema | selected local ICH schema validator | requires_schema_package | No test function explicitly names this rule ID |
| eCTD4-005 | submission_unit_count | message evaluator (`_rule_check`) | implemented | No test function explicitly names this rule ID |
| eCTD4-003 | submission_unit_id_required | message evaluator (`_rule_check`) | implemented | No test function explicitly names this rule ID |
| eCTD4-004 | submission_unit_id_uuid | message evaluator (`_rule_check`) | implemented | No test function explicitly names this rule ID |
| eCTD4-006 | submission_unit_code_required | message evaluator (`_rule_check`) | implemented | No test function explicitly names this rule ID |
| eCTD4-007 | submission_unit_code_valid | regional vocabulary/profile gate | requires_regional_data | No test function explicitly names this rule ID |
| eCTD4-008 | submission_unit_codesystem_required | message evaluator (`_rule_check`) | implemented | No test function explicitly names this rule ID |
| eCTD4-009 | submission_unit_codesystem_oid | message evaluator (`_rule_check`) | partial | `test_v1_7_partial_oid_checks_are_executed_and_reported_as_partial` |
| eCTD4-010 | submission_unit_status_active | message evaluator (`_rule_check`) | implemented | No test function explicitly names this rule ID |
| eCTD4-011 | submission_unit_context_required | message evaluator (`_rule_check`) | implemented | No test function explicitly names this rule ID |
| eCTD4-012 | sequence_required | message evaluator (`_rule_check`) | implemented | No test function explicitly names this rule ID |
| eCTD4-013 | sequence_range | message evaluator (`_rule_check`) | implemented | No test function explicitly names this rule ID |
| eCTD4-014 | initial_sequence_one | history gate (not executed without history) | requires_history | `test_ich_rule_engine_executes_core_rules_on_valid_message` |
| eCTD4-015 | sequence_unique | history gate (not executed without history) | requires_history | No test function explicitly names this rule ID |
| eCTD4-017 | priority_required | message evaluator (`_rule_check`) | implemented | `test_v1_7_schema_valid_fixture_passes_selected_message_rule_checks` |
| eCTD4-018 | priority_range | message evaluator (`_rule_check`) | implemented | No test function explicitly names this rule ID |
| eCTD4-020 | context_id_required | message evaluator (`_rule_check`) | implemented | No test function explicitly names this rule ID |
| eCTD4-021 | context_id_unique | message evaluator (`_rule_check`) | implemented | No test function explicitly names this rule ID |
| eCTD4-075 | context_code_valid | regional vocabulary/profile gate | requires_regional_data | No test function explicitly names this rule ID |
| eCTD4-022 | context_status_required | message evaluator (`_rule_check`) | implemented | No test function explicitly names this rule ID |
| eCTD4-023 | context_status_value | message evaluator (`_rule_check`) | implemented | No test function explicitly names this rule ID |
| eCTD4-024 | related_id_required | message evaluator (`_rule_check`) | implemented | No test function explicitly names this rule ID |
| eCTD4-025 | related_context_group_match | history gate (not executed without history) | requires_history | No test function explicitly names this rule ID |
| eCTD4-026 | related_context_prior_active | history gate (not executed without history) | requires_history | No test function explicitly names this rule ID |
| eCTD4-027 | active_document_reference | message evaluator (`_rule_check`) | implemented | No test function explicitly names this rule ID |
| eCTD4-028 | suspended_no_document_reference | message evaluator (`_rule_check`) | implemented | No test function explicitly names this rule ID |
| eCTD4-076 | document_reference_resolves | dormant message evaluator branch; not dispatched while status is `requires_history` | requires_history | No test function explicitly names this rule ID |
| eCTD4-029 | keyword_code_required | message evaluator (`_rule_check`) | implemented | No test function explicitly names this rule ID |
| eCTD4-030 | keyword_codesystem_required | message evaluator (`_rule_check`) | implemented | No test function explicitly names this rule ID |
| eCTD4-031 | keyword_codesystem_oid | message evaluator (`_rule_check`) | partial | No test function explicitly names this rule ID |
| eCTD4-032 | keyword_code_valid | ICH controlled-vocabulary package validator | requires_regional_data | No test function explicitly names this rule ID |
| eCTD4-033 | submission_id_required | message evaluator (`_rule_check`) | implemented | No test function explicitly names this rule ID |
| eCTD4-077 | submission_id_uuid | message evaluator (`_rule_check`) | implemented | No test function explicitly names this rule ID |
| eCTD4-034 | submission_code_required | message evaluator (`_rule_check`) | implemented | No test function explicitly names this rule ID |
| eCTD4-035 | submission_code_valid | regional vocabulary/profile gate | requires_regional_data | No test function explicitly names this rule ID |
| eCTD4-036 | submission_codesystem_required | message evaluator (`_rule_check`) | implemented | No test function explicitly names this rule ID |
| eCTD4-037 | submission_codesystem_oid | message evaluator (`_rule_check`) | partial | `test_v1_7_partial_oid_checks_are_executed_and_reported_as_partial` |
| eCTD4-038 | application_id_required | message evaluator (`_rule_check`) | implemented | No test function explicitly names this rule ID |
| eCTD4-039 | application_code_required | message evaluator (`_rule_check`) | implemented | No test function explicitly names this rule ID |
| eCTD4-040 | application_code_valid | regional vocabulary/profile gate | requires_regional_data | No test function explicitly names this rule ID |
| eCTD4-041 | application_codesystem_required | message evaluator (`_rule_check`) | implemented | No test function explicitly names this rule ID |
| eCTD4-042 | application_codesystem_oid | message evaluator (`_rule_check`) | partial | No test function explicitly names this rule ID |
| eCTD4-043 | document_id_required | message evaluator (`_rule_check`) | implemented | `test_v1_7_document_identifier_container_is_required_by_043`, `test_v1_7_document_identifier_root_is_required_by_044`, `test_v1_7_document_identifier_uuid_format_remains_045` |
| eCTD4-044 | document_id_valid | message evaluator (`_rule_check`) | implemented | `test_v1_7_document_identifier_container_is_required_by_043`, `test_v1_7_document_identifier_root_is_required_by_044`, `test_v1_7_document_identifier_uuid_format_remains_045` |
| eCTD4-045 | document_id_uuid | message evaluator (`_rule_check`) | implemented | `test_v1_7_document_identifier_container_is_required_by_043`, `test_v1_7_document_identifier_root_is_required_by_044`, `test_v1_7_document_identifier_uuid_format_remains_045` |
| eCTD4-046 | document_id_unique | message evaluator (`_rule_check`) | implemented | No test function explicitly names this rule ID |
| eCTD4-047 | document_title_required | message evaluator (`_rule_check`) | implemented | No test function explicitly names this rule ID |
| eCTD4-048 | document_checksum_required | message evaluator (`_rule_check`) | implemented | No test function explicitly names this rule ID |
| eCTD4-049 | document_checksum_valid | message evaluator (`_rule_check`) | partial | `test_v1_7_document_checksum_syntax_is_checked_separately_from_package_bytes`, `test_v1_7_checksum_rule_accepts_sha256_hex_and_rejects_malformed_values` |
| eCTD4-050 | document_path_required | message evaluator (`_rule_check`) | implemented | `test_ich_rule_engine_identifies_core_business_rule_failures` |
| eCTD4-051 | package_document_path | submission package validator | requires_submission_root | `test_rule_catalog_records_source_version_and_explicit_release_boundary`, `test_ich_rule_engine_executes_core_rules_on_valid_message`, `test_ich_rule_engine_identifies_core_business_rule_failures`, `test_ich_rule_engine_checks_local_document_path_and_rejects_escape` |
| eCTD4-059 | package_message_file | submission package validator | requires_submission_root | No test function explicitly names this rule ID |
| eCTD4-060 | package_checksum_file | submission package validator | requires_submission_root | No test function explicitly names this rule ID |
| eCTD4-061 | package_single_message | submission package validator | requires_submission_root | No test function explicitly names this rule ID |
| eCTD4-062 | package_message_checksum | submission package validator | requires_submission_root | `test_package_validator_flags_submission_and_document_checksum_mismatches` |
| eCTD4-063 | package_sequence_location | submission package validator | requires_submission_root | No test function explicitly names this rule ID |
| eCTD4-064 | package_document_checksum | submission package validator | requires_submission_root | `test_package_validator_flags_submission_and_document_checksum_mismatches` |
| eCTD4-065 | package_filename_length | submission package validator | requires_submission_root | `test_package_validator_enforces_ich_filename_and_folder_limits` |
| eCTD4-066 | package_folder_length | submission package validator | requires_submission_root | `test_package_validator_enforces_ich_filename_and_folder_limits` |
| eCTD4-067 | package_path_length | submission package validator | partial | No test function explicitly names this rule ID |
| eCTD4-069 | package_unassociated_file | submission package validator | requires_submission_root | `test_v1_7_package_inventory_flags_unassociated_files_and_honours_region_allowlist`, `test_v1_7_package_inventory_allowlist_rejects_parent_paths`, `test_v1_7_package_inventory_accepts_normalized_root_relative_allowlist`, `test_v1_7_package_inventory_handles_nested_references_and_nested_unassociated_files`, `test_v1_7_package_inventory_does_not_follow_or_report_symlinked_files`, `test_v4_rule_engine_uses_regional_profile_inventory_allowlist` |
| eCTD4-074 | package_path_characters | submission package validator | requires_submission_root | `test_package_validator_enforces_ich_folder_path_allowable_characters` |
| eCTD4-016 | sequence_single_value | message evaluator (`_rule_check`) | implemented | `test_v1_7_checks_sequence_cardinality_and_priority_cardinality` |
| eCTD4-019 | priority_single_value | message evaluator (`_rule_check`) | implemented | `test_v1_7_checks_sequence_cardinality_and_priority_cardinality`, `test_v1_7_schema_valid_fixture_passes_selected_message_rule_checks` |
| eCTD4-052 | keyword_definition_code_required | message evaluator (`_rule_check`) | implemented | `test_v1_7_keyword_definition_rules_and_study_id_title_format` |
| eCTD4-053 | keyword_definition_code_valid | ICH controlled-vocabulary package validator | requires_regional_data | No test function explicitly names this rule ID |
| eCTD4-054 | keyword_definition_value_code_required | message evaluator (`_rule_check`) | implemented | `test_v1_7_keyword_definition_rules_and_study_id_title_format` |
| eCTD4-055 | keyword_definition_value_code_valid | ICH controlled-vocabulary package validator | requires_regional_data | No test function explicitly names this rule ID |
| eCTD4-056 | keyword_definition_value_required | message evaluator (`_rule_check`) | implemented | `test_v1_7_keyword_definition_rules_and_study_id_title_format` |
| eCTD4-057 | keyword_definition_single_item | message evaluator (`_rule_check`) | implemented | `test_v1_7_keyword_definition_rules_and_study_id_title_format` |
| eCTD4-058 | keyword_definition_display_name_required | message evaluator (`_rule_check`) | implemented | `test_v1_7_keyword_definition_rules_and_study_id_title_format` |
| eCTD4-068 | keyword_definition_display_name_history | history-dependent; not dispatched | requires_history | No test function explicitly names this rule ID |
| eCTD4-070 | context_required_keywords | ICH controlled-vocabulary package validator | partial | No test function explicitly names this rule ID |
| eCTD4-071 | context_keyword_type_valid | ICH controlled-vocabulary package validator | partial | No test function explicitly names this rule ID |
| eCTD4-072 | context_keyword_type_unique | message evaluator (`_rule_check`) | partial | `test_v1_7_detects_duplicate_keyword_types_and_document_update_conflict` |
| eCTD4-073 | study_id_title_format | message evaluator (`_rule_check`) | implemented | `test_v1_7_keyword_definition_rules_and_study_id_title_format`, `test_v1_7_keyword_definition_invalid_study_format_and_oid_are_reported`, `test_v1_7_study_id_title_requires_exactly_one_separator_and_two_values`, `test_v1_7_study_id_title_allows_spaces_inside_title` |
| eCTD4-078 | keyword_definition_v3_match | v3.2.2 transition-history gate | requires_history | No test function explicitly names this rule ID |
| eCTD4-079 | controlled_vocabulary_code_active | ICH controlled-vocabulary package validator | requires_regional_data | No test function explicitly names this rule ID |
| eCTD4-080 | suspended_context_history | history-dependent; not dispatched | requires_history | No test function explicitly names this rule ID |
| eCTD4-081 | context_codesystem_oid | message evaluator (`_rule_check`) | partial | No test function explicitly names this rule ID |
| eCTD4-082 | document_referenced_by_context | message evaluator (`_rule_check`) | partial | `test_v1_7_detects_document_not_referenced_by_context` |
| eCTD4-083 | keyword_definition_codesystem_oid | message evaluator (`_rule_check`) | partial | `test_v1_7_keyword_definition_rules_and_study_id_title_format`, `test_v1_7_keyword_definition_invalid_study_format_and_oid_are_reported` |
| eCTD4-084 | message_header_ig_oids | regional profile configuration gate | requires_regional_data | No test function explicitly names this rule ID |
| eCTD4-085 | document_replace_update_exclusive | message evaluator (`_rule_check`) | implemented | `test_v1_7_detects_duplicate_keyword_types_and_document_update_conflict` |

### Audit findings

1. **Evaluator dispatch is not one-to-one with `_rule_check`.** The 85 catalogue entries use dedicated paths: XML parse gate, local schema validator, message evaluator, CV package validator, package validator, or deliberately conditional history/regional gates. An evaluator key absent from the `_rule_check` chain is not automatically missing; its route must be traced to the dispatch in `validate_v4_ich_rules`.
2. **History-dependent criteria remain intentionally unexecuted without history.** These include initial/unique sequence checks, related-context history, historical keyword display-name and v3.2.2 transition checks, and suspended-context history.
3. **Regional vocabulary criteria are conditional.** CV-related checks execute only when the matching CV package is supplied. A package's presence does not mean every regional vocabulary or profile requirement is satisfied.
4. **Package criteria are conditional on `submission_root`.** The dedicated package validator is invoked only when a package root is supplied. Its checks are not equivalent to message-only validation.
5. **Schema criterion eCTD4-002 is delegated.** It is executed only when both a selected schema file and schema package root are supplied.
6. **Test trace is uneven.** Some criteria have direct rule-ID references in focused tests; many are only exercised through shared valid-message fixtures or are not individually named in the test file. This is a regression-evidence gap, not proof that their evaluator is absent.
7. **Catalogue and coverage-document status drift was found.** The YAML catalogue is the runtime source of truth. The Markdown coverage matrix had stale status values for eCTD4-070, eCTD4-071 and eCTD4-072, and stale aggregate totals. The next edit synchronizes the published matrix to the runtime catalogue.

### Next test-engineering work

- Add a catalogue contract test that validates every rule ID has a known execution route or an explicit conditional gate.
- Add a per-rule test evidence register distinguishing direct rule-ID assertions, shared fixture coverage and not-yet-covered behavior.
- Add missing focused negative fixtures for implemented rules without direct rule-ID assertions, prioritizing identifier uniqueness, sequence/status/priority constraints, code-system OIDs and document metadata.
- Add parameterized package tests for each package-level rule, including absent files, malformed checksum manifests, duplicate message files, sequence-folder placement and boundary lengths.
- Add CV package tests for each of the CV-dispatched criteria using the official ICH CV release, not synthetic-only evidence.
- Keep history and regional criteria conditional until source-backed history stores and authority-specific CV/profile packages are connected.


## v4.0 application-history boundary audit (updated 2026-12-17)

This audit separates **message-local validation** from **application-history validation**. The v3.2.2 lifecycle reconstruction module is not a v4.0 history provider: its module contract explicitly limits it to v3.2.2 and `build_sequence_history(..., ectd_version="4.0")` raises `ValueError`. It reconstructs document lifecycle from four-digit `index.xml` sequence folders; it does not model v4.0 Context of Use identity, relationships, keyword definitions, or message-level sequence history.

### Catalogue rules gated on history

The runtime YAML catalogue continues to classify eight rules as history-dependent. The desktop multi-message workbench parses and schema-validates the selected submission-unit messages, then invokes the separate application-history evaluator over the accepted messages. The per-message validate_v4_ich_rules() engine remains independent and does not itself receive cross-message history. The catalogue therefore remains the authoritative conditional gate, and no rule is promoted solely because a history-aware workbench path exists.

| Rule | Requirement represented by catalogue | Current engineering state | Remaining boundary |
|---|---|---|---|
| eCTD4-014 | Initial sequence number is one | Implemented in the public validate_v4_history_rules() API using the shared application-history contract; numeric ordering is tested | Still requires_history in the standard message/package dispatcher; the workbench accepts operator-selected messages and offers explicit snapshot export, but automatic dossier discovery and store-backed evaluation are not implemented |
| eCTD4-015 | Sequence number unique in application | Implemented in the public history API; duplicate sequence regression tested | Same standard-dispatcher and automatic-discovery boundary as eCTD4-014 |
| eCTD4-025 | Related Context of Use context group matches | Lifecycle signature comparison maps to this rule; positive and mismatch fixtures added | Full normative context-group semantics and regional forward-compatibility mapping require source-specific verification |
| eCTD4-026 | Related Context of Use references prior active context | Prior-ID resolution, active-state checks and legacy forward-compatibility warning map to this rule; positive/negative fixtures added | Regional forward-compatibility mapping and package-history integration remain outstanding |
| eCTD4-068 | Keyword Definition display name matches previously submitted value | Basic application-scoped comparison exists in the public history API | Needs criterion-specific coverage, complete-history behavior and package-history integration |
| eCTD4-076 | Context of Use Document Reference resolves | Relationship analysis can resolve identifiers across supplied messages | Complete v4 document and v3.2.2 forward-compatibility semantics remain outstanding; not dispatched by the ordinary validator |
| eCTD4-078 | Keyword Definition exists and matches v3.2.2 value | Not implemented as a verified transition-history check | Requires explicit v3.2.2-to-v4.0 mapping and provenance |
| eCTD4-080 | Suspended Context of Use previously existed and was active | Suspension lifecycle checks map to this rule; prior-active, unknown and incomplete-history fixtures added | Regional forward-compatibility mapping and package-history integration remain outstanding |

The shared history contract sorts messages numerically and marks missing, duplicate, non-positive or gapped sequence inventories incomplete. The public history evaluator now orders supplied messages before lifecycle analysis. If the supplied sequence inventory is incomplete or ambiguous, Context of Use history checks for eCTD4-025, -026 and -080 emit warnings that the criteria could not be evaluated; they do not treat the partial history as proof of a pass or invent missing events.

The desktop multi-message workbench invokes validate_v4_history_rules() after parsing and schema validation. Its application-history review table summarizes each application, supplied sequence numbers, snapshot counts and issues; selecting a row displays sequence gaps and duplicate identities. The JSON report includes message snapshots, source and normalized SHA-256 fingerprints, IG version, contract version and explicit history issues. The operator can explicitly save snapshots to a separately selected JSONL store. Batch persistence skips identical snapshots and rejects conflicting identities before writing; the destination is blocked if it is inside selected source submission folders.

The workbench now also offers read-only dossier discovery. It recursively scans XML files under a selected root, identifies candidates containing exactly one Submission Unit, excludes symlinked files/directories, reports malformed XML and ambiguous multi-unit files, and enforces a 25,000-XML scan ceiling. Candidate files are then parsed and validated against the selected local ICH schema before they enter semantic analysis. A separate action loads an existing JSONL store. Loading verifies the history contract version, normalized-content fingerprint and snapshot envelope identity. The workbench compares discovered validated snapshots with the store and reports matches, discovered-only records, stored-only records and changed-content conflicts. Stored-only records are review evidence only and are not added to evaluator input. This comparison does not yet prove that every historical sequence has been discovered, and store-backed evaluation is not implemented. The per-message rule engine remains separate. The YAML catalogue remains unchanged: all eight history-dependent entries remain requires_history.

### Related partial rule

- **eCTD4-082, document_referenced_by_context:** catalogue status is `partial`. Its current-message linkage check can identify current-message document identifiers not referenced by a Context of Use, but its stated applicability also includes prior-document state. Do not promote it until the implementation can distinguish genuinely new documents from previously submitted documents using reliable history.

### Existing capability that must not be conflated with v4.0

The existing `src/open_ectd_validator/sequence_history.py` adapter:
- accepts only `ectd_version="3.2.2"`;
- reconstructs New, Replace, Append and Delete events from v3.2.2 sequence `index.xml` files;
- resolves modified-file references conservatively and records unresolved/ambiguous operations;
- does not create v4.0 Context of Use state or resolve v4.0 message identifiers.

This is useful source material for shared concepts such as sequence ordering, immutable event records, provenance, and safe unresolved-reference handling. It must not be called directly as the implementation for any v4.0 history rule.

### Recommended implementation sequence

1. Verify discovery completeness against representative real-world v4.0 dossier layouts, including nested sequence folders, nonstandard filenames, permission errors and large trees. The current scanner finds XML by content, but the 25,000-file ceiling and ignored non-message XML need operational validation.
2. Add an explicit operator workflow for resolving discovered-versus-stored conflicts and documenting why a persisted record is retained or superseded. Never auto-select a winner based only on timestamps.
3. Define the evidence needed to establish that a dossier history is complete, including authority-specific archive conventions and missing-sequence explanations. Discovery of all local XML files alone is not proof of submission history completeness.
4. Only after these safeguards, add a separate opt-in path to revalidate stored snapshots or their original source XML before using them as historical evaluator input. Do not use normalized JSON payloads as a substitute for official schema validation.
5. Complete criterion-specific coverage for eCTD4-014 and eCTD4-015, including authoritative applicability and forward-compatibility review, before considering catalogue status changes.
6. Implement Context of Use rules eCTD4-025, eCTD4-026 and eCTD4-080 against verified prior snapshots, with positive, negative, missing-history and out-of-order fixtures.
7. Implement Document Reference history resolution for eCTD4-076 and complete the prior-document portion of eCTD4-082; then implement Keyword Definition history for eCTD4-068 and -078.
8. Only update catalogue statuses after rule-specific tests demonstrate the full criterion. Missing history must remain a reported skip/conditional state, never a silent pass.

**Decision:** no v4.0 history rule is promoted in this audit. Read-only discovery and integrity-checked store comparison are now available, but conflict resolution, operational completeness evidence and store-backed evaluator input remain separate, gated milestones. This is not an adapter around the v3.2.2 lifecycle engine.


## v4.0 application history contract and explicit persistence (updated 2026-12-17)

Added `v4/application_history.py` as a separate v4.0 history boundary. It consumes normalized `V4Message` records and does not parse v3.2.2 `index.xml` or reuse New/Replace/Append/Delete semantics.

The initial contract provides:
- Application-scoped snapshots with sequence number, Submission Unit ID and message ID.
- Contract and Implementation Guide version fields.
- Source XML SHA-256 when the source file is available, plus a deterministic normalized-message SHA-256.
- Numeric sequence ordering, with duplicate sequence/message identity, missing sequence, non-positive sequence, initial-sequence and sequence-gap issues represented explicitly.
- An explicit `complete` flag. Missing sequence numbers or gaps do not silently become an empty or complete history.
- An append-only local JSONL store that rejects duplicate and conflicting snapshot identities and supports round-trip reading.

Regression coverage is in `tests/test_v4_application_history.py`.

**Scope limitation:** discovery is a bounded read-only XML content scan, not proof of dossier completeness. Every candidate still requires the selected schema validation. The JSONL store verifies its own contract version, normalized payload hash and envelope identity, but it is not a signed provenance system, transactional database or multi-process concurrency-safe store. Stored-only records are compared for review and are not evaluator input. No history-dependent rule status is promoted by this change.


## v4.0 sequence identity evaluator integration (2026-12-16)

The versioned application-history contract is now used by the public
`validate_v4_history_rules()` execution path for sequence identity:

- **eCTD4-014:** the numerically earliest sequence in the supplied application
  history must be sequence 1. Input message order does not determine the result.
- **eCTD4-015:** sequence numbers must be unique within the application.
- Sequence gaps and other history-quality issues remain represented by the
  history contract; they are not incorrectly relabelled as either rule.

The adapter is implemented in `v4/sequence_identity.py` and is exported by the
v4 package. Regression tests exercise both the adapter and the public history
evaluator, including out-of-order input and duplicate sequence numbers.

**Verification boundary:** the sequence rules are now wired into the history
evaluator, but this does not promote the catalogue entries or establish complete
application-history ingestion. The latest integration CI run must pass before
this change is treated as verified. Missing sequence data, incomplete source
history, and unresolved history remain explicit limitations. Other history
rules (Context of Use relationships, Document Reference history and Keyword
Definition history) remain gated.


## v4.0 reviewer-controlled history conflict decisions (2026-12-17)

Added `v4/history_review.py` and a separate workbench panel for snapshot-level review.

- The comparison table shows discovered-only, stored-only and conflicting snapshots; identical records are omitted from the difference table.
- Selecting a row displays both normalized payloads and their source and normalized SHA-256 fingerprints, plus application, sequence, Submission Unit, message identity and Implementation Guide version.
- The reviewer must supply an identity and written rationale and choose one of three annotations: `prefer_discovered`, `retain_stored`, or `defer_unresolved`. A choice requiring a missing side is rejected.
- Each decision records the two compared normalized/source fingerprints, target identity, UTC timestamp, reviewer, rationale, decision type, schema version, prior decision hash and its own SHA-256 digest.
- Decisions are appended to a separate JSONL log. The reader verifies the record digest, decision IDs and previous-record hash chain before a log is loaded or extended.
- The decision log is kept separate from the snapshot store and is blocked from source dossier folders.

**Critical boundary:** these decisions are audit annotations only. They do not edit or replace either snapshot, select an evaluator input, alter the application-history contract, or promote a history-dependent Appendix 2 rule. The hash chain detects accidental or unsophisticated edits/reordering; it is not a digital signature, trusted timestamp, transactional database or multi-process concurrency control. A user who can rewrite the entire log can recompute its hashes. Preserve the log and its storage controls as operational evidence, not as cryptographically authenticated regulatory evidence.

Regression tests cover decision identity/rationale requirements, snapshot identity matching, immutable source snapshots, hash-chain append/read, tampering and stale log heads. Workbench tests cover side-by-side conflict display and recording a reviewer decision without mutating either snapshot.


## v4.0 historical snapshot source verification and admission (2026-12-17)

Added `v4/history_admission.py` as a separate evidence gate for previously
stored snapshots.

- Treats the stored source filename as untrusted and resolves it only under an
  operator-selected dossier root. Missing and ambiguous matches are rejected.
- Rejects snapshots without an original source filename and source SHA-256.
- Recomputes the original XML SHA-256 before parsing.
- Validates the original XML against the operator-selected local ICH XSD from
  the selected schema package.
- Reparses the XML and checks application, sequence, message and Submission
  Unit identity, plus the normalized-message SHA-256.
- Produces a structured verification result with status, source path,
  fingerprints, schema package inventory fingerprint and errors.
- Separates verification from admission. Admission requires a valid reviewer
  decision selecting the exact discovered or stored snapshot, matching
  identity/fingerprints and a successful verification. Deferred decisions
  cannot admit content.

**Current boundary:** the API is implemented independently of the workbench;
the UI action and durable admission-ledger persistence are not yet integrated.
Verification does not mutate source files or snapshots and does not add records
to evaluator input. It does not prove that the selected dossier contains every
historical submission, and it does not promote any of the eight
history-dependent Appendix 2 catalogue entries. The result is evidence of
revalidation of one located source file against one selected schema package,
not a digital signature or regulatory acceptance.

Regression coverage is being added for valid verification/admission, changed
source bytes, missing/ambiguous source resolution and deferred decisions.


### Workbench integration and admission evidence ledger (2026-12-17)

The v4.0 Message Intelligence workbench now offers a source revalidation and
admission action for the selected comparison row. It requires a loaded reviewer
decision log and the exact official schema package/entry-point XSD. The operator
selects the dossier root; source resolution is confined to that root and
ambiguous basename matches are rejected. Verification checks the original
source SHA-256, local ICH XSD, reparsed application/sequence/message/Submission
Unit identity and normalized SHA-256, including a second source hash after
validation/parsing.

Results are recorded in a separate append-only hash-chained JSONL evidence
ledger. The UI distinguishes not verified, verified-but-not-admitted and
admitted states. Failed attempts are retained. The ledger is not a digital
signature or concurrency-safe transactional store.

**Evaluator boundary:** admission remains a reviewer-linked evidence state.
No historical message is automatically injected into evaluator input and no
history-dependent Appendix 2 rule is promoted by this feature.


## Explicit admitted-history evaluator context (2026-12-17)

Added `v4/history_context.py` as an opt-in boundary between verified admission evidence and the v4.0 history evaluator.

- The caller must supply the exact parsed `V4Message`, its `V4ApplicationSnapshot`, and the corresponding successful `V4HistoryAdmission` result. The evaluator does not read the JSONL ledger directly.
- Context construction rechecks snapshot payload integrity, requires the original source SHA-256, recomputes the normalized message snapshot, verifies admission and source-verification status, matches application/sequence/message/Submission Unit identity and both fingerprints, rejects cross-application records, rejects duplicate sequence/message identities, and sorts numerically.
- `evaluate_v4_admitted_history()` is a separate explicit execution entry point. It refuses to execute history rules until the caller supplies a non-empty completeness attestation. Unattested admitted snapshots produce a withheld result with no findings, not a pass.
- The result carries reviewer decision IDs as evidence references. The attestation is an operator assertion; the software does not independently prove dossier completeness.
- The ordinary per-message `validate_v4_ich_rules()` path does not read admission records. No YAML catalogue status changes, and all eight history-dependent rules remain `requires_history`.

Focused tests cover successful attested execution, withholding without attestation, unadmitted/unverified evidence rejection, cross-application and changed-message rejection, numeric ordering and duplicate identity rejection. This is an explicit evidence bridge, not a claim that the admission ledger is a signed or concurrency-safe provenance system.


The admitted-history evaluation result now includes one `V4HistoryFindingEvidence` record for each emitted history finding. Each record links the rule finding to the selected reviewer decision IDs, original-source SHA-256 fingerprints, normalized-message SHA-256 fingerprints, schema-package SHA-256 fingerprints, reviewer identities and the completeness attestation. This is an explicit traceability envelope over the admitted input set; it does not claim that every input record is independently causal for every finding or prove that the dossier is complete.



## eCTD4-014 / eCTD4-015 source review and applicability guard (2026-12-17)

The official ICH eCTD v4.0 Step 4 page identifies Implementation Guide v1.7 and the associated schema package as the current harmonized implementation package, endorsed in June 2026: https://admin.ich.org/page/ich-electronic-common-technical-document-ectd-v40

The rule criteria are stated as:
- **eCTD4-014:** the sequence number for the initial Submission Unit in the application starts with value `1`.
- **eCTD4-015:** sequence number is unique in the application for the applicant.

The FDA's published v4.0 validation criteria independently list these two requirements under their corresponding rule IDs and classify them as high-severity errors: https://www.fda.gov/media/179723/download (Appendix validation criteria, sequence-number section). The TGA-hosted ICH v1.5 document also contains the corresponding Appendix 2 wording, but it is not used as a substitute for the current v1.7 source.

### Current evaluator scope

The current implementation:
- sorts supplied messages by numeric sequence before checking the minimum/initial sequence;
- reports eCTD4-014 when the earliest supplied positive sequence is not 1;
- reports eCTD4-015 when a sequence value occurs more than once in the supplied application history;
- does not mislabel missing sequence values or gaps as either rule; those remain separate history-quality issues.

### Applicability gap that blocks promotion

ICH section 9.2.12 describes sequence numbers as unique within an Application, while noting that two-way communications can have independent sequence series differentiated by the sending party. The current normalized `V4Message` history contract does not yet expose a verified sender/party dimension to the sequence identity evaluator. Therefore, the current uniqueness check is only safe for a history set known to contain one sender's applicant-issued Submission Units. A mixed applicant/authority communication history could otherwise create a false duplicate.

**Decision:** keep eCTD4-014 and eCTD4-015 at `requires_history` in the standard catalogue. Before promotion, add explicit sender/party identity from the source XML, verify its mapping against ICH v1.7 and applicable regional guidance, and add fixtures proving that same-party duplicates fail while independent two-way series do not collide. The operator completeness attestation must also be scoped to the intended application and sender series. This is a source-review finding and an implementation boundary, not a claim of completed normative coverage.

## Sequence-series party identity boundary review (2026-12-17)

### Source findings

- ICH eCTD v4.0 Implementation Guide section 9.2.12 describes the sequence number as unique within an Application and says the applicant's sequence-number practices remain the same in v4.0.
- The same section explicitly delegates two-way communication sequence handling to the Regional/Module 1 Implementation Guide. It states that the two parties have independent sequence series, differentiated by the party sending the message; values are not consecutive between parties.
- The ICH message-header guidance excludes `sender.device.id` from the harmonized business payload and instructs implementers to include it empty. It is therefore not a valid source for inferring applicant-versus-authority origin.
- The current `V4Message` model and `parse_v4_message` adapter retain message/application/Submission Unit identity but do not expose a validated regional party-origin field. The parser does not currently establish a sender identity suitable for sequence partitioning.

### Implementation decision

Do **not** infer a party from `sender.device.id`, message IDs, XML filenames, or sequence values. Do not yet promote eCTD4-014 or eCTD4-015 beyond `requires_history`.

The current history evaluator is safe only for an explicitly applicant-only history set. If a caller supplies mixed applicant and authority-originated messages, the present application-wide uniqueness calculation can incorrectly collide independent series. The current API does not have enough validated origin information to separate them.

### Required evidence before implementation

1. Obtain the applicable Regional/Module 1 two-way communication guidance for each enabled profile (FDA, EU, Japan/PMDA, Australia, and others as applicable).
2. Identify the exact normative XML element(s), controlled values, and direction semantics that distinguish applicant-originated from authority-originated communications. Do not assume a generic HL7 header field is populated.
3. Add a normalized, provenance-bearing party/series discriminator only after the regional source and schema fixtures confirm its extraction.
4. Add fixtures proving: same-party duplicate sequence fails; applicant and authority independent series may reuse a number; initial-sequence logic applies to the applicant series only; unknown origin does not silently pass.
5. Keep mixed or incomplete histories gated until the party dimension is known for every message in scope.

### Source references reviewed

- ICH eCTD v4.0 Step 4 page, which identifies Implementation Guide v1.7 as the latest ICH-endorsed guide (June 2026): https://admin.ich.org/page/ich-electronic-common-technical-document-ectd-v40
- ICH Implementation Guide section 9.2.12, sequence-number semantics and two-way communication note (the publicly indexed TGA-hosted copy is v1.5 and is used here only to corroborate the stable section wording): https://www.tga.gov.au/sites/default/files/2024-07/International-Scientific-Guideline-ICH-Electronic-Common-Technical-Document-eCTD-v4.0-adopted.PDF
- ICH Implementation Guide section 4.7.2, excluded `sender.device.id` element: same TGA-hosted guide link above.

This is a deliberate safety boundary, not a claim that the party-identity problem is solved. The official ICH page confirms v1.7 is current; the exact v1.7 regional two-way communication mapping remains to be inspected before changing executable sequence logic.

### Regional scope evidence added after the initial review

- **FDA:** the current FDA Regional eCTD v4.0 Module 1 Implementation Guide v1.9 (August 2026) records that two-way communications and their associated data elements were removed in v1.3 (2021). Its current submission-folder instructions describe applicant-submitted Submission Units. This means FDA's current applicant submission profile does not, by itself, provide a reason to mix authority response messages into the applicant sequence-history evaluator.
- **PMDA/Japan:** PMDA's currently listed domestic guide is JP IG v1.6.0 (March 2025), included in the domestic package v1.6.0.4 updated 12 November 2026. Its stated purpose and scope describe electronic submission of approval-application information from applicant to review authority. It is not evidence that PMDA applicant submission histories should be mixed with authority-originated communications.
- **EU and other profiles:** no current regional two-way communication mapping has yet been verified in this audit. Keep the generic model conservative until those applicable guides are inspected.

These findings narrow the risk by region but do not justify a universal party discriminator or a global promotion of eCTD4-014/-015. A profile-specific rule may be considered only after its own source, message population and fixture set are verified.

Additional official sources:
- FDA Regional eCTD v4.0 Module 1 Implementation Guide v1.9 (August 2026): https://www.fda.gov/media/194432/download
- PMDA JP IG v1.6.0 (March 2025): https://www.pmda.go.jp/files/000274378.pdf
- PMDA domestic package page, current package v1.6.0.4 updated 12 November 2026: https://www.pmda.go.jp/int-activities/int-harmony/ich/0092.html


## EU regional sequence-series applicability review (2026-12-17)

### Official regional documents inspected

The EMA's eCTD v4.0 resource page, updated 28 October 2026, lists:
- EU eCTD v4.0 Practical Guidance v1 (December 2025);
- EU eCTD v4.0 Implementation Guide draft v1.2 (October 2024);
- EU eCTD v4.0 Validation Criteria v1.1 (December 2026).

The Practical Guidance v1.0 explicitly says it is to be used with the EU Implementation Guide v1.2 and current ICH guidance. Its stated scope is the initial optional use for Centralised Procedures and practical information for an applicant submitting a Marketing Authorisation Application. The regional business processes it addresses are Application Management/Submission Life Cycle. It describes a Submission Unit as a collection of documents provided to the Regulatory Authority and says a Submission Unit may be in response to one or more lists of questions from the authority. It also states that the first eCTD v4.0 submission has sequence number 1.

### Party-origin conclusion

Within the reviewed EU Centralised Procedure applicant-submission workflow, the Practical Guidance describes applicant-originated Submission Units, including applicant responses to authority questions. It does not define an authority-originated response message series or identify an XML sender/party field for partitioning such a series.

This is a bounded conclusion about the reviewed Centralised Procedure Practical Guidance, not proof that no EU procedure or future EU implementation supports two-way eCTD v4.0 messages. The EMA page identifies the EU Implementation Guide v1.2 as a draft, and the Practical Guidance says it will be updated as pilots and procedure types roll out. The reviewed document therefore cannot be used to establish universal EU two-way communication semantics.

### Engineering decision

- Do not add an inferred sender/party field to the shared ICH message model.
- Do not partition EU histories using contactParty, applicant contact details, territorialAuthority, message ID, filename, or sequence number. The reviewed guide does not define any of these as the sender discriminator for sequence-series identity.
- For the narrowly defined EU Centralised Procedure applicant-submission profile, applicant-only sequence evaluation is consistent with the Practical Guidance's stated scope. However, the current validator has no explicit profile-scoped history completeness contract, so this source review alone does not authorize rule promotion or change to shared evaluator behavior.
- Keep eCTD4-014 and eCTD4-015 at `requires_history` until the implementation can bind the history context to a verified regional profile and prove that every included message belongs to the applicant-issued Submission Unit series.
- Before supporting EU MRP/DCP/NP, forward-compatibility exchanges, or authority-originated messages, obtain the applicable procedure-specific EU guidance and fixtures. Do not extrapolate Centralised Procedure guidance to those populations.

### Sources

- EMA eSubmissions resource page, dated 28 October 2026, listing the EU Practical Guidance v1, draft EU Implementation Guide v1.2 and Validation Criteria v1.1: https://ec.europa.eu/newsroom/ema/items/963254/en
- EU eCTD v4.0 Practical Guidance v1.0, December 2025, especially Purpose and Scope and sections 1, 3 and 4.1: https://esubmission.ema.europa.eu/eCTD%20NMV/docs/EU%20eCTD%20v4.0%20Practical%20Guidance%20v1.pdf

This review narrows the supported EU applicant-submission scope but does not solve the general sender identity problem. No executable sequence rule or catalogue status was changed.


## Regional history scope contract (2026-12-17)

- Added a standalone, explicit regional history-scope declaration and decision API in `v4/regional_history_scope.py`.
- The contract requires profile ID, authority, procedure scope, verified profile-scope status, source references, and an operator attestation that the selected messages match the declared population.
- Applicant-only history can pass this scope gate only when those declarations are present. This is not independent proof of message origin or dossier completeness.
- Unknown populations are withheld. Two-way populations are always withheld at this stage, even if a caller supplies a proposed sender field and source citation: the XML mapping and sender semantics are not yet independently verified.
- The API is intentionally separate from `evaluate_v4_admitted_history()`; existing sequence evaluator behavior is unchanged. No catalogue status is promoted and no history rule is newly claimed as implemented.
- Added focused tests for applicant-only permission, missing/unverified scope, unknown populations, and two-way sender mapping safeguards.


### Scoped admitted-history execution gate

- Added `evaluate_v4_scoped_admitted_history(context, scope)` as the recommended regional entry point.
- The scoped evaluator composes two independent gates: regional profile/population scope and the existing admitted-history completeness attestation.
- If regional scope is unknown, unverified, lacks source references, or declares two-way communication without a verified sender mapping, execution is withheld and no history findings or pass are inferred.
- Applicant-only scope may pass only as an operator declaration tied to a verified profile and cited regional source. The API explicitly does not prove message origin or dossier completeness.
- Existing `evaluate_v4_admitted_history()` and shared sequence evaluator behavior remain backward-compatible and unchanged. Consumers that need regional guarantees must use the new scoped entry point.
- Regression tests cover withheld two-way populations, the independent completeness gate, and execution after both gates pass. CI verification for the new code is pending.


## Versioned regional history profile registry (2026-12-17)

A registry-backed path now replaces caller-supplied `profile_scope_verified=True`
for consumers using `evaluate_v4_registered_scoped_admitted_history()`.
The exact profile ID resolves to an immutable built-in record; unknown IDs fail
closed. Each record binds the allowed history population to a narrowly bounded
authority/procedure scope, source title, version, URL, review date and review
state. Only reviewed and explicitly approved applicant-only profiles can open
the regional scope gate.

Initial bounded records:

| Profile ID | Scope admitted by the registry | Source basis | Boundary |
|---|---|---|---|
| `FDA-ECTD-4.0-REGIONAL-IG-1.9` | FDA applicant submissions | FDA Regional eCTD v4.0 Module 1 IG v1.9 (August 2026) | Two-way elements were removed in v1.3; re-review on source changes |
| `PMDA-JP-ECTD-4.0-IG-1.6.0` | Japan applicant-to-authority submissions | PMDA JP IG v1.6.0 (March 2025) | Does not verify domestic package criteria or package extraction |
| `EU-ECTD-4.0-CP-PRACTICAL-GUIDANCE-1.0` | EU Centralised Procedure applicant submissions | EU Practical Guidance v1.0 (December 2025) | Not valid for MRP, DCP, NP, authority-originated messages or future procedure scope |

The registry is a versioned source-review record, **not** a cryptographic
verification service. It does not download or hash the source documents, detect
withdrawn guidance automatically, prove that an operator selected the correct
profile, or inspect message origin. Profile review dates and source versions
must be maintained as guidance changes. The operator must still attest that
the selected messages belong to the exact profile population, and the separate
application-history completeness attestation remains mandatory.

Two-way profiles cannot be marked approved by this registry until a verified
sender/party XML mapping and criterion-specific fixtures exist. EU non-Centralised
Procedure profiles are deliberately absent. Unknown, draft, unapproved and
out-of-scope profile IDs are withheld. The earlier low-level scope API remains
available for compatibility, but the registry-backed evaluator is the preferred
entry point for production-facing regional history use.

No Appendix 2 catalogue status was changed. eCTD4-014, -015, -025, -026, -068,
-076, -078 and -080 remain `requires_history`. No rule promotion or regulatory
completeness claim is made.


## Regional profile selector in Message Intelligence workbench (2026-12-17)

The desktop v4.0 Message Intelligence dialog now exposes the built-in regional history profile registry:

- The profile picker lists the three exact reviewed profile IDs and their authorities.
- Selecting a profile displays its bounded procedure scope, governing source title/version, review date and current scope-gate status.
- An operator population attestation is required before an applicant-only profile's scope gate can pass.
- The selected profile, source metadata and scope decision are included in the JSON analysis report.
- With no selection, an unknown profile or missing attestation, the UI displays a blocked status and the reason.

This is deliberately a **profile applicability panel**, not a completed admitted-history execution workflow. Its report states `history_evaluation: not_executed`; selecting a profile does not itself construct admitted evidence, prove message origin, prove dossier completeness, or run the eight history-dependent Appendix 2 rules. The separate admitted-history evidence and completeness gates remain mandatory. No catalogue status was changed.

CI evidence for the registry and workbench integration: run [#947](https://github.com/Veerendra-KM/open-ectd-validator/actions/runs/50032363820), tested code commit `7ef4a603eff83754420f6e01780fb56c3c2e7935`: **541 passed, 3 skipped, 0 failed** (`pytest -q`, Python 3.11). This verifies automated repository tests only, not official regional package integration or regulatory completeness.

## Admitted-history execution workflow in Message Intelligence (2026-12-17)

The Message Intelligence workbench now has a separate **Evaluate admitted history** action. The standard schema-validated message analysis no longer invokes `validate_v4_history_rules()` directly against the current selection. It records history evaluation as `not_executed` until the operator explicitly starts the gated workflow.

Before the scoped evaluator can execute, the workbench requires:

1. A selected exact-ID regional profile whose scope gate is permitted.
2. An operator population attestation for that profile.
3. A loaded admission ledger that has passed its hash-chain and record-digest checks.
4. A separately loaded reviewer decision log that has passed its hash-chain and decision-fingerprint checks.
5. An exact ledger admission match for every currently selected message, including normalized/source SHA-256 and application, sequence, message and Submission Unit identity.
6. The admission decision ID must resolve to the exact reviewer decision, including matching identity, decision type, reviewer, rationale and selected snapshot fingerprints.
7. The latest matching ledger admission must be admitted.
8. Fresh source resolution and schema validation under an operator-selected dossier root, followed by reparsing and comparison to the selected snapshot.
9. A separate operator history-completeness attestation.

If any selected message lacks exact admitted evidence, has a non-admitted latest record, or fails fresh revalidation, the entire evaluation is withheld and no history rules execute. A successful evaluation reports findings alongside reviewer decision IDs, source fingerprints, normalized fingerprints, schema-package fingerprints and the completeness attestation.

The execution population is intentionally limited to the messages currently loaded and schema-validated in the workbench. Stored-only JSONL snapshots remain comparison evidence and are not automatically imported into evaluator input. To include a prior message, the operator must select its original XML in the current message set and complete the same review/admission workflow. The completeness attestation is an operator assertion, not independent evidence that no omitted submission exists. Fresh source revalidation establishes the identity and schema validity of selected files, not the completeness or origin of omitted messages.

The UI now retains identical discovered/stored snapshots in the comparison table as `Matched` rows, allowing an explicit reviewer decision and admission record to be created for those snapshots as well as conflicts and one-sided records.

Two-way histories remain blocked because sender/party XML mapping and its authoritative semantics have not been independently verified. No rule catalogue status changed: eCTD4-014, -015, -025, -026, -068, -076, -078 and -080 remain `requires_history`. This UI integration is not evidence of regulatory compliance or complete history coverage.

CI evidence: run [#961](https://github.com/Veerendra-KM/open-ectd-validator/actions/runs/50036085567), tested executable-code commit `8efb98b631f7e863aa2d11b83023ab077b1a959c`: **544 passed, 3 skipped, 0 failed** (`pytest -q`, Python 3.11). Subsequent branch commits update documentation only. This is automated test evidence only; it does not verify official regional source packages or establish regulatory completeness.

## Explicit stored-only snapshot inclusion (2026-12-17)

The Message Intelligence workbench now supports an explicit path for snapshots that exist in the integrity-checked JSONL history store but were not present in the current dossier discovery set.

- The operator selects the stored-only comparison row and a reviewer decision of `retain_stored` must exist for the exact application, sequence, message and Submission Unit identity.
- The operator selects the exact original XML file. The verifier requires it to be inside the selected dossier root, rejects symlink path components, and checks that its basename matches the stored provenance.
- Verification checks original source SHA-256, selected ICH schema validity, reparsed identity and normalized-message SHA-256. A source hash is checked again after parsing to detect a change during verification.
- Only a successful `admit_verified_history_snapshot` result is written to the separate admission ledger. The reparsed message is then added to a session-scoped explicit-history candidate set.
- During evaluation, the same selected file path is revalidated again. The admission ledger and reviewer decision log must both match the exact snapshot and decision. The explicit candidates are combined with the current standard-analysis messages only for the history evaluator.
- A new standard analysis run clears the session-scoped explicit-history additions. Stored JSONL records are never automatically loaded into evaluator input. Conflicting session and current messages with the same identity are withheld.

This closes the previous stored-only inclusion gap at the workbench workflow level. It does not prove that every historical sequence has been found. The completeness attestation remains an operator assertion, and two-way history remains blocked pending independently verified sender/party mapping. No history-dependent Appendix 2 catalogue status has changed: eCTD4-014, -015, -025, -026, -068, -076, -078 and -080 remain `requires_history`. No regulatory completeness or compliance claim is made.

CI verification for this increment is pending.
