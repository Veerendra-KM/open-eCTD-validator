# ICH eCTD v4.0 Appendix 2 Rule Coverage

- **Source:** ICH eCTD v4.0 Implementation Guide v1.7, Appendix 2 (printed pages 112–124)
- **Release verification:** verified against the official ICH-linked v1.7 package inspected on 2026-12-12
- **Total catalogue entries:** 85

## Coverage by implementation status

| Status | Rules |
|---|---:|
| `implemented` | 47 |
| `not_implemented` | 0 |
| `partial` | 12 |
| `requires_history` | 8 |
| `requires_regional_data` | 7 |
| `requires_schema_package` | 1 |
| `requires_submission_root` | 10 |

## Rule-by-rule inventory

| Rule ID | Category | Criterion | Guide page | Status | Applicability |
|---|---|---|---:|---|---|
| `eCTD4-001` | Schema | Message is well-formed XML 1.0 | 112 | `implemented` | all messages |
| `eCTD4-002` | Schema | Message validates against selected ICH RPS schema | 112 | `requires_schema_package` | selected official local ICH schema package |
| `eCTD4-003` | Schema | Submission Unit identifier required | 112 | `implemented` | all messages |
| `eCTD4-004` | Business Rule | Submission Unit root is UUID | 112 | `implemented` | all messages |
| `eCTD4-005` | Business Rule | One submissionUnit per message | 112 | `implemented` | all messages |
| `eCTD4-006` | Schema | Submission Unit code required | 113 | `implemented` | all messages |
| `eCTD4-007` | Business Rule | Submission Unit code valid for region | 113 | `requires_regional_data` | regional vocabulary |
| `eCTD4-008` | Business Rule | Submission Unit code system required | 113 | `implemented` | all messages |
| `eCTD4-009` | Schema | Submission Unit code system OID valid | 113 | `partial` | OID registry and regional configuration |
| `eCTD4-010` | Business Rule | Submission Unit status active | 113 | `implemented` | all messages |
| `eCTD4-011` | Business Rule | Submission Unit contains Context of Use | 113 | `implemented` | all messages |
| `eCTD4-012` | Business Rule | Sequence Number required | 113 | `implemented` | all messages |
| `eCTD4-013` | Business Rule | Sequence Number range | 113 | `implemented` | all messages |
| `eCTD4-014` | Business Rule | Initial Sequence Number is one | 113 | `requires_history` | application history |
| `eCTD4-015` | Business Rule | Sequence Number unique in application | 114 | `requires_history` | application history |
| `eCTD4-016` | Business Rule | Sequence Number has one value for the Submission element | 114 | `implemented` | all messages |
| `eCTD4-017` | Schema | Context of Use priority required | 114 | `implemented` | all messages |
| `eCTD4-018` | Business Rule | Context of Use priority range | 114 | `implemented` | all messages |
| `eCTD4-019` | Schema | Context of Use priority has one value | 114 | `implemented` | all messages |
| `eCTD4-020` | Schema | Context of Use identifier required | 114 | `implemented` | all messages |
| `eCTD4-021` | Schema | Context of Use identifier unique format | 114 | `implemented` | all messages |
| `eCTD4-022` | Schema | Context of Use status required | 115 | `implemented` | all messages |
| `eCTD4-023` | Schema | Context of Use status value | 115 | `implemented` | all messages |
| `eCTD4-024` | Schema | Related Context of Use identifier required | 115 | `implemented` | all messages |
| `eCTD4-025` | Business Rule | Related Context of Use context group matches | 116 | `requires_history` | application history and forward compatibility mapping |
| `eCTD4-026` | Business Rule | Related Context of Use references prior active context | 116 | `requires_history` | application history and regional forward compatibility |
| `eCTD4-027` | Business Rule | Active Context of Use has Document Reference | 116 | `implemented` | all messages |
| `eCTD4-028` | Schema | Suspended Context of Use has no Document Reference | 116 | `implemented` | all messages |
| `eCTD4-029` | Schema | Keyword code required | 117 | `implemented` | all messages |
| `eCTD4-030` | Schema | Keyword code system required | 117 | `implemented` | all messages |
| `eCTD4-031` | Business Rule | Keyword code system valid OID | 117 | `partial` | all messages |
| `eCTD4-032` | Business Rule | Keyword code valid in vocabulary or definition | 117 | `requires_regional_data` | exact external vocabulary or application keyword definitions |
| `eCTD4-033` | Schema | Submission identifier required | 118 | `implemented` | all messages |
| `eCTD4-034` | Schema | Submission code required | 118 | `implemented` | all messages |
| `eCTD4-035` | Business Rule | Submission code valid for region | 118 | `requires_regional_data` | regional vocabulary |
| `eCTD4-036` | Schema | Submission code system required | 118 | `implemented` | all messages |
| `eCTD4-037` | Business Rule | Submission code system valid regional OID | 118 | `partial` | regional OID registry |
| `eCTD4-038` | Schema | Application identifier required | 118 | `implemented` | all messages |
| `eCTD4-039` | Schema | Application code required | 118 | `implemented` | all messages |
| `eCTD4-040` | Business Rule | Application code valid | 118 | `requires_regional_data` | regional vocabulary |
| `eCTD4-041` | Schema | Application code system required | 118 | `implemented` | all messages |
| `eCTD4-042` | Business Rule | Application code system valid OID | 119 | `partial` | OID registry |
| `eCTD4-043` | Schema | Document identifier required | 119 | `implemented` | all messages |
| `eCTD4-044` | Business Rule | Document identifier root value required | 119 | `implemented` | all messages |
| `eCTD4-045` | Business Rule | Document identifier root UUID | 119 | `implemented` | all messages |
| `eCTD4-046` | Business Rule | Document identifier unique | 119 | `implemented` | all messages |
| `eCTD4-047` | Business Rule | Document title required | 119 | `implemented` | all messages |
| `eCTD4-048` | Business Rule | Document checksum required | 119 | `implemented` | all document additions except title-only update |
| `eCTD4-049` | Business Rule | Document checksum valid | 120 | `implemented` | SHA256 syntax validation only; byte comparison is independently evaluated by eCTD4-064 |
| `eCTD4-050` | Business Rule | Document path required | 120 | `implemented` | all document additions except title-only update |
| `eCTD4-051` | Business Rule | Document path exists | 120 | `implemented` | selected submission package root; regular local file, no symbolic-link traversal or root escape |
| `eCTD4-052` | Business Rule | Keyword Definition code is required | 121 | `implemented` | all messages |
| `eCTD4-053` | Business Rule | Keyword Definition code has a valid value | 121 | `implemented` | exact ICH CV package v1.0.3 and matching ICH Keyword Definition Type OID |
| `eCTD4-054` | Business Rule | Keyword Definition value code is required | 121 | `implemented` | all messages |
| `eCTD4-055` | Business Rule | Keyword Definition value code has a valid value | 121 | `requires_regional_data` | exact ICH or regional vocabulary release |
| `eCTD4-056` | Business Rule | Keyword Definition value is required | 121 | `implemented` | all messages |
| `eCTD4-057` | Business Rule | Keyword Definition value has exactly one item | 121 | `implemented` | all messages |
| `eCTD4-058` | Business Rule | Keyword Definition display name is required | 121 | `implemented` | all messages |
| `eCTD4-059` | Business Rule | Submission Unit file named submissionunit.xml exists | 122 | `requires_submission_root` | selected submission package root |
| `eCTD4-060` | Business Rule | sha256.txt checksum file exists | 122 | `requires_submission_root` | selected submission package root |
| `eCTD4-061` | Business Rule | Only one Submission Unit file is allowed | 123 | `requires_submission_root` | selected submission package root |
| `eCTD4-062` | Business Rule | Submission Unit checksum file value is valid | 123 | `implemented` | selected package root; exactly one valid SHA-256 digest for submissionunit.xml |
| `eCTD4-063` | Business Rule | Submission Unit file is in the sequence number folder | 123 | `requires_submission_root` | selected submission package root |
| `eCTD4-064` | Business Rule | Document checksum value is valid | 123 | `implemented` | selected submission package root; referenced local document bytes; SHA256 |
| `eCTD4-065` | Business Rule | File name length is met | 123 | `requires_submission_root` | selected submission package root |
| `eCTD4-066` | Business Rule | Folder name length is met | 123 | `requires_submission_root` | selected submission package root |
| `eCTD4-067` | Business Rule | Folder path length is met | 124 | `implemented` | selected submission package root; text.reference@value path including its first-level folder is limited to 180 characters |
| `eCTD4-068` | Business Rule | Keyword Definition display name matches previously submitted value | 121 | `requires_history` | application history |
| `eCTD4-069` | Business Rule | Unassociated file found | 124 | `requires_submission_root` | selected package root plus explicit regional allow-list; unlisted files are reported provisionally |
| `eCTD4-070` | Business Rule | Required keywords for a Context of Use code are included | 117 | `partial` | exact ICH and regional heading-to-keyword mapping |
| `eCTD4-071` | Business Rule | Keyword Type is valid for the Context of Use heading | 117 | `partial` | exact ICH and regional heading-to-keyword mapping |
| `eCTD4-072` | Business Rule | Each Keyword Type is used only once per Context of Use | 117 | `partial` | all messages |
| `eCTD4-073` | Business Rule | Study Id and Study Title keyword definition follows the required format | 122 | `implemented` | ich_keyword_type_8 |
| `eCTD4-074` | Business Rule | Folder path contains only allowable special characters | 124 | `requires_submission_root` | selected submission package root; ICH IG 1.7 section 5.2.1 character set |
| `eCTD4-075` | Business Rule | Context of Use code valid for code system | 115 | `requires_regional_data` | exact controlled vocabulary release |
| `eCTD4-076` | Business Rule | Context of Use Document Reference resolves | 116 | `requires_history` | complete v4 document and v3.2.2 forward compatibility history |
| `eCTD4-077` | Business Rule | Submission identifier is UUID | 118 | `implemented` | all messages |
| `eCTD4-078` | Business Rule | Keyword Definition exists and matches v3.2.2 value | 122 | `requires_history` | v3.2.2 transition mapping history |
| `eCTD4-079` | Business Rule | Controlled vocabulary code value is active | 112 | `requires_regional_data` | exact ICH or regional controlled vocabulary release |
| `eCTD4-080` | Business Rule | Suspended Context of Use previously existed and was active | 115 | `requires_history` | prior sequence and forward compatibility history |
| `eCTD4-081` | Business Rule | Context of Use code system is a valid OID | 115 | `partial` | OID syntax only; registered-code-system membership requires a source inventory |
| `eCTD4-082` | Business Rule | Every new Document identifier is referenced by a Context of Use | 120 | `partial` | current-message linkage pre-check; prior-document state requires history |
| `eCTD4-083` | Business Rule | Keyword Definition code system is a valid OID | 122 | `partial` | OID syntax and registered code-system inventory |
| `eCTD4-084` | Business Rule | Message Header contains valid ICH and Regional IG OID values | 124 | `requires_regional_data` | selected ICH and regional implementation guide configuration |
| `eCTD4-085` | Business Rule | Document updateMode R is not combined with document content attribute updates | 120 | `implemented` | document update messages |

### eCTD4-051: Document path exists

When a submission package root is supplied, the package validator resolves each
Document text reference relative to the sequence folder and verifies that the
target is a regular local file inside the selected package root. References
that escape the root, resolve to missing files, or traverse symbolic links
produce an eCTD4-051 finding. Without a selected package root, the rule is
reported as skipped rather than passed. This check does not establish that the
PDF or other document content is readable or semantically valid.

### eCTD4-053: Keyword Definition code validity

When the operator supplies the official ICH eCTD v4.0 CV package v1.0.3, the
validator resolves each `keywordDefinition/code` against the
`ich-keyword-definition-type` Genericode list and requires the message's
`codeSystem` OID to match that list. Unknown code values under the matching
ICH OID produce an eCTD4-053 finding. The package loader records the selected
package version and SHA-256 provenance.

This is a conditional implementation: the exact ICH CV package must be
selected at runtime. Unknown code-system OIDs are not guessed to be ICH
vocabularies, because regional or sender-defined vocabularies require their
own explicit profile. eCTD4-055 (Keyword Definition value code validity)
remains separate and is not included in this implementation.

- Handler: `validate_ich_cv_message` in
  `src/open_ectd_validator/v4/ich_cv_package.py`.
- Regression coverage: valid active ICH keyword type, unknown ICH keyword
  type, and rule-engine execution with the selected CV package.
- Coverage status: `implemented` within the package-and-OID scope above.

### eCTD4-055: Keyword Definition value code validity

When the operator supplies the official ICH eCTD v4.0 CV package v1.0.3, the
validator resolves each `keywordDefinition/value/item/code` by its explicit
`codeSystem` OID against the matching ICH Genericode vocabulary. A code absent
from that vocabulary produces an eCTD4-055 finding. A code from a recognised
ICH vocabulary is not validated against a different list merely because its
literal value happens to match.

This is a conditional ICH-only implementation. Unknown OIDs are left unresolved
for a separately selected regional or sender-defined vocabulary profile; they
are not silently treated as invalid. The selected package and vocabulary
versions are retained as execution provenance. This does not implement
regional vocabulary coverage or the broader eCTD4-079 active-status rule.

- Handler: `validate_ich_cv_message` in
  `src/open_ectd_validator/v4/ich_cv_package.py`.
- Regression coverage: valid ICH value code, unknown value under a recognised
  ICH OID, and an unrecognised OID remaining outside the ICH-only check.
- Coverage status: `implemented` within the package-and-OID scope above.

## Interpretation

A status of `implemented` means the repository has an executable check for the stated criterion within its documented scope. `partial` means a pre-check is executable but a full normative, history or package-context component remains outstanding. `requires_history`, `requires_regional_data`, `requires_schema_package` and `requires_submission_root` indicate conditional checks. `not_implemented` indicates no executable check yet. These labels do not represent regulator approval or complete validation coverage. Regional Module 1 requirements remain separate.


### Folder path character validation (eCTD4-074)

When a submission package root is supplied, the package validator checks each
document `text.reference@value` path against the ICH Implementation Guide
v1.7 section 5.2.1 character set. ASCII letters and digits are accepted, as
are the listed special characters `$ - _ + ! ' ( )`. Forward slash is used
as the path separator. A period is retained in the final filename component
for the file extension; it is not accepted in folder components. Asterisk,
spaces, percent signs, backslashes, non-ASCII characters and other unlisted
characters are reported by eCTD4-074. The check is conditional on selecting
the local submission package root and is evaluated independently of whether
the referenced file exists. It does not infer regional exceptions.



### Regional package inventory configuration (eCTD4-069)

The profile loader exposes a validated `package_inventory` configuration
for the FDA, EU, Australia and Japan eCTD v4.0 profiles. Each inventory now
records `source_ids` that must resolve to declared profile sources. Configured allow-lists accept explicit package-root-relative paths and bare
sequence-folder companion filenames. Bare filenames match only files placed
beside `submissionunit.xml`, not files in nested folders. Absolute paths,
parent traversal, backslashes, duplicates and empty entries are rejected.

#### Source review snapshot (2026-12-16)

| Region | Source evidence reviewed | Inventory decision |
|---|---|---|
| FDA | FDA Regional eCTD v4.0 IG 1.9 (support begins 2026-09-28) and FDA submission standards page. | No additional unreferenced root-level file exception established. Inventory remains `not_configured`. |
| EU | EMA draft Implementation Guide v1.3 (published 2026-12-08), Controlled Vocabularies v4, and Practical Guidance v1 (December 2025). The practical guidance describes `submissionunit.xml`, `sha256.txt`, folders m1-m5, and states working documents are outside the eCTD package. | No additional unreferenced root-level file exception established. Inventory remains `not_configured`. The v1.3 guide is a draft. |
| Australia | TGA AU Module 1 v4.0 draft specification, last updated 2025-07-28. It depicts `warnings.xml` alongside `submissionunit.xml` and `sha256.txt` in the sequence folder and describes its use to justify priority warnings. | `warnings.xml` is configured as an explicit exception. The source is a draft, so this is a draft-evidence allowance, not a final TGA requirement claim. |
| Japan | PMDA domestic implementation package v1.6.0.4, updated 2026-11-12. The official package index lists the JP IG, CV, Genericode, OID list and checklist. | The package index does not establish an extra submission-root file exception. Inventory remains `not_configured`. |

The ICH v4.0 rule engine now accepts a regional profile directly through
`validate_v4_ich_rules(..., profile=profile)`. It derives the package
allow-list from `profile.package_inventory.allowed_files`; callers no longer
need to manually copy the paths. A bare filename such as `warnings.xml` is
allowed only beside `submissionunit.xml` in the sequence folder; a nested
`support/warnings.xml` remains an eCTD4-069 finding. The profile must be an eCTD v4.0 profile.
Do not reuse the Australian `warnings.xml` exception for FDA, EU or Japan
packages. An explicit `allowed_package_files` override remains available for
standalone package-validation use when no profile is supplied.

For FDA, the profile source baseline includes Regional IG 1.9, Regional CV
1.2 and validation criteria 1.7. The ICH baseline is Implementation Guide
1.7 and Controlled Vocabulary package 1.0.3. For EU, v1.3 is explicitly
marked draft and v4 controlled vocabularies are dated December 2026. For
Japan, the package sub-version is now identified as v1.6.0.4, with JP IG
v1.6.0 and the November 2026 CV/OID files.

Health Canada currently has a v3.2.2 profile in this repository, not a v4.0
regional package inventory. No Health Canada v4.0 allow-list is inferred.

This source review is limited to package inventory evidence. It does not
complete regional Module 1 validation, certify the draft TGA exception, or
claim complete FDA, EU, Australia or PMDA validation coverage. eCTD4-069
findings for profiles without verified exceptions remain provisional and
should be reviewed against the applicable authority package specification.


### Document identifier rule separation (eCTD4-043 to eCTD4-046)

The document identifier checks have separate executable responsibilities:

- **eCTD4-043:** the `document/id` container element is present.
- **eCTD4-044:** the `document/id@root` attribute is present and non-empty.
- **eCTD4-045:** a supplied `document/id@root` value is a UUID.
- **eCTD4-046:** document root identifiers are unique within the message.

The focused regression tests independently cover a missing `id` element, an `id` element without `@root`, and a malformed UUID root. The selected ICH v1.7 schema validation remains a separate check (eCTD4-002); these message-level checks do not replace schema validation.


### Status synchronization note (2026-12-16)

The Markdown matrix is synchronized to the runtime YAML catalogue. Current counts are 51 implemented, 10 partial, 8 requiring history, 7 requiring regional data, 1 requiring the schema package and 8 requiring the submission root (85 total). eCTD4-070 and eCTD4-071 are partial because their CV-dependent checks are conditional on supplying the ICH CV package; eCTD4-072 is partial because the message-level duplicate-type check does not alone establish full vocabulary applicability. See [the evaluator-to-execution-to-test audit](ICH_V4_APPENDIX2_EVALUATOR_AUDIT.md).


### eCTD4-064: Document checksum value validity

When a submission package root is selected, the validator resolves each Document
reference inside that package and computes SHA-256 over the referenced file's
actual bytes. The message must declare `integrityCheckAlgorithm="SHA256"` and
provide an `integrityCheck` value that matches the computed digest. A missing
checksum, unsupported algorithm, malformed value, or byte mismatch produces an
eCTD4-064 finding. References that are missing, escape the package root, or
traverse a symbolic link are handled by eCTD4-051 and are not checksum-tested.
Without a selected package root, eCTD4-064 is skipped rather than passed.

- Handler: `validate_v4_submission_package` in
  `src/open_ectd_validator/v4/package_validation.py`.
- Regression coverage: matching document bytes, mismatched bytes isolated from
'the submissionunit.xml checksum, uppercase hexadecimal digest, unsupported
algorithm, missing or malformed values, and no-root skip behaviour.
- Coverage status: `implemented` when a selected package root and local
referenced document are available.


### eCTD4-067: Folder path length

The 180-character limit is applied to the path supplied in `text.reference@value`, which includes the first-level folder (for example, `m2/...`). The sequence-number directory containing `submissionunit.xml` is not part of that reference value and is not counted again. Regression tests cover an exactly 180-character reference path and a 181-character path. The check requires a selected local submission package root and a resolvable referenced document; regional limits, if any, remain separate profile-specific requirements.


### eCTD4-049: Document checksum syntax validity

The message-level evaluator checks a supplied Document `integrityCheck` value
against the SHA-256 hexadecimal syntax: exactly 64 hexadecimal characters.
The algorithm identifier must be SHA256 (case-insensitive). A malformed digest
or unsupported/missing algorithm produces an eCTD4-049 finding. A missing
checksum value remains the responsibility of eCTD4-048. Title-only replacement
updates are excluded from this syntax check.

This is deliberately separate from eCTD4-064, which compares the declared
digest with the bytes of the referenced local document when a submission
package root is selected. eCTD4-049 does not establish byte integrity.

- Handler: `document_checksum_valid` in
  `src/open_ectd_validator/v4/rule_engine.py`.
- Regression coverage: valid 64-character hexadecimal values, malformed
  lengths and characters, unsupported algorithms, and title-only replacement
  exclusion.
- Coverage status: `implemented` for the stated SHA-256 syntax check.
