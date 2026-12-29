# FDA eCTD v4.0 Validation Coverage Programme

## Source baseline verified on 2026-12-29

This programme uses the FDA-published versions in force on the verification date:

| Source | Version | Support begins | Role |
|---|---:|---:|---|
| FDA Specifications for eCTD v4.0 Validation Criteria | 1.7 | 2026-10-16 | FDA validation criterion IDs, descriptions, severities and effective dates |
| FDA Regional eCTD v4.0 Module 1 Implementation Guide | 1.9 | 2026-09-28 | Regional XML message, Module 1 and submission-package requirements |
| FDA Regional Controlled Vocabulary eCTD v4.0 Package | 1.2 | 2026-09-28 | Regional controlled vocabularies |
| FDA eCTD v4.0 Technical Conformance Guide | 1.5 | 2026-07-09 | Technical conformance guidance |
| ICH eCTD v4.0 Implementation Guide | 1.7 | 2026-06 (endorsed) | Harmonized Modules 2–5 and message requirements |
| ICH eCTD v4.0 Controlled Vocabulary Package | ReadMe 1.0.3; Code List 7.0 | 2026-06 (endorsed) | Harmonized controlled vocabularies |

The FDA standards page identifies the above versions and the 2026 support dates. The FDA validation criteria PDF is the October 2026 release, version 1.7. The regional guide is the August 2026 release, version 1.9.

## Coverage boundaries

The FDA validation-criteria document contains both harmonized ICH criteria and FDA-specific criteria. The harmonized ICH criteria eCTD4-001 through eCTD4-085 are tracked separately in [ICH_V4_0_V1_7_APPENDIX_2_COVERAGE.md](ICH_V4_0_V1_7_APPENDIX_2_COVERAGE.md). That ICH coverage report is not, by itself, proof of FDA regional coverage.

The FDA-specific rule IDs below are taken from Section 3, Summary of eCTD v4.0 Validation Errors, of FDA criteria v1.7. Criterion-level independent pre-checks now include US-eCTD4-501 through selected message, Submission Unit and history checks; US-eCTD4-527 through -541 for selected file and PDF checks; and the separately listed FDA regional checks. US-eCTD4-536 remains **partial** because the implementation must respect FDA's Module 1 sections 1.14 and 1.15 and Annotated Case Report Form exceptions. The table below is the authoritative criterion-by-criterion status inventory. Existing generic XML/schema utilities and ICH checks must not be counted as implementation of an FDA-specific criterion without an explicit handler and criterion-specific regression fixtures.

## Current status (2026-12-24)

The table below is current. 39 criteria have scoped independent pre-checks; US-eCTD4-516, US-eCTD4-517, US-eCTD4-518, US-eCTD4-519, US-eCTD4-536 and US-eCTD4-556 are partial. US-eCTD4-563 is a declaration-level check only. US-eCTD4-560, -561 and -563 require a history admission manifest (desktop picker or `--history-manifest`). US-eCTD4-534 checks PDF navigation mode and explicit internal-destination zoom; US-eCTD4-538 and -539 check package-local remote bookmark targets. These are scoped pre-checks, not full PDF or FDA regional validation.

## FDA-specific criteria inventory

| FDA criterion | Official summary description | FDA severity | Repository status |
|---|---|---|---|
| US-eCTD4-501 | Descriptions should adhere to character limits | Warning | implemented_independent_precheck |
| US-eCTD4-558 | Message Header contains US Regional IG OID (effective 2025-02-18) | High Error | implemented_independent_precheck |
| US-eCTD4-502 | Submission Unit Type is valid for the submission/regulatory activity | High Error | implemented_independent_precheck |
| US-eCTD4-560 | Submission Unit Type is unique in the application for the regulatory activity | Warning | implemented_independent_precheck |
| US-eCTD4-503 | Sequence number matches the sequence number folder | High Error | implemented_independent_precheck |
| US-eCTD4-504 | More than one sequence number value is referenced for the same application number | High Error | implemented_independent_precheck |
| US-eCTD4-505 | Context of Use Priority Number is a duplicate for the context group | Warning | implemented_independent_precheck |
| US-eCTD4-506 | The submission identifier referenced is valid | High Error | not_implemented |
| US-eCTD4-507 | All grouped submission submission-type values are the same | High Error | implemented_independent_precheck |
| US-eCTD4-508 | Submission-type is valid for application-type | High Error | implemented_independent_precheck |
| US-eCTD4-561 | All submission-type values are the same for all sequences within a regulatory activity | High Error | implemented_independent_precheck |
| US-eCTD4-562 | The submission identifier that starts a new regulatory activity must be unique in the application | High Error | not_implemented |
| US-eCTD4-563 | All sequences within a regulatory activity should reference the same unique submission identifier | High Error | implemented_independent_precheck |
| US-eCTD4-509 | All grouped application type values must be the same | High Error | implemented_independent_precheck |
| US-eCTD4-510 | Application number must contain 6 digits only | High Error | implemented_independent_precheck |
| US-eCTD4-511 | Application number in the FDA form matches the application number in submissionunit.xml | High Error | not_implemented |
| US-eCTD4-512 | Correct application form is submitted | High Error | not_implemented |
| US-eCTD4-513 | Company Name is missing | Warning | implemented_independent_precheck |
| US-eCTD4-514 | Application number referenced should include the application prefix and 6-digit value | Warning | implemented_independent_precheck |
| US-eCTD4-515 | Email address is greater than 64 characters | Warning | implemented_independent_precheck |
| US-eCTD4-524 | A regulatory contact should be provided for new regulatory activities | Warning | implemented_independent_precheck |
| US-eCTD4-559 | Contact Party type is unique for each Contact Person | Warning | implemented_independent_precheck |
| US-eCTD4-516 | A dataset named ts.xpt with information on study start date must be present for each study in specified Module 4 and Module 5 headings | High Error | partial |
| US-eCTD4-517 | Correct document type must be used for standardized datasets and corresponding define.xml files in specified headings | High Error | partial |
| US-eCTD4-518 | Required DM or ADSL datasets and define.xml must be submitted for SEND, SDTM or ADaM data in specified headings | High Error | partial |
| US-eCTD4-519 | For each study, no more than one dataset of the same file name and document title should be active | Warning | partial |
| US-eCTD4-554 | Study Id in the Study Id and Study Title Keyword Definition should match STUDYID or SPREFID in the referenced Trial Summary (ts.xpt) file | Warning | implemented_independent_precheck |
| US-eCTD4-555 | Only one Study Id and Study Title Keyword code under the same eCTD heading should have the same Study Id | Warning | implemented_independent_precheck |
| US-eCTD4-520 | A 2253 submission includes the most current Product Labeling in section 1.14.6 | High Error | partial |
| US-eCTD4-521 | The only valid FDA Form to include in a Promotional Labeling Submission is a 2253 | High Error | partial |
| US-eCTD4-522 | The Keyword code for issue-date is missing | Warning | partial |
| US-eCTD4-523 | Promotional Material Issue Date Format is incorrect | Warning | partial |
| US-eCTD4-525 | Submission is not an eCTD | High Error | implemented_independent_precheck |
| US-eCTD4-526 | Fillable form not included | High Error | partial |
| US-eCTD4-527 | File does not contain a valid file extension | Warning | implemented_independent_precheck |
| US-eCTD4-528 | Folder contains no files or sub folders | Warning | implemented_independent_precheck |
| US-eCTD4-556 | Grouped submission contains at least one file to identify the primary application | High Error | partial |
| US-eCTD4-529 | Failed to process PDF contents | Warning | implemented_independent_precheck |
| US-eCTD4-530 | Non-standard font (not embedded) | Warning | implemented_independent_precheck |
| US-eCTD4-531 | PDF security used | Warning | implemented_independent_precheck |
| US-eCTD4-532 | PDF version of document is incorrect | Warning | implemented_independent_precheck |
| US-eCTD4-533 | PDF does not have Fast Web View enabled | Warning | implemented_independent_precheck |
| US-eCTD4-534 | PDF opening settings not optimal | Warning | implemented_independent_precheck |
| US-eCTD4-535 | Document has password protection | Warning | implemented_independent_precheck |
| US-eCTD4-536 | Document has annotations | Warning | partial |
| US-eCTD4-537 | Document is an image and contains no text | Warning | implemented_independent_precheck |
| US-eCTD4-538 | Broken bookmark | Warning | implemented_independent_precheck |
| US-eCTD4-539 | Corrupt bookmark | Warning | implemented_independent_precheck |
| US-eCTD4-540 | Bookmark has non-existent named destination or page | Warning | implemented_independent_precheck |
| US-eCTD4-541 | Multiple action bookmark | Warning | implemented_independent_precheck |
| US-eCTD4-542 | External bookmark | Warning | implemented_independent_precheck |
| US-eCTD4-543 | Inactive bookmark | Warning | implemented_independent_precheck |
| US-eCTD4-544 | Non-relative bookmark | Warning | implemented_independent_precheck |
| US-eCTD4-545 | Bookmark does not inherit zoom | Warning | implemented_independent_precheck |
| US-eCTD4-546 | Broken hyperlink | Warning | implemented_independent_precheck |
| US-eCTD4-547 | Corrupt link | Warning | implemented_independent_precheck |
| US-eCTD4-548 | Link has non-existent named destination or page | Warning | implemented_independent_precheck |
| US-eCTD4-549 | Multiple action hyperlink | Warning | implemented_independent_precheck |
| US-eCTD4-550 | External hyperlink | Warning | implemented_independent_precheck |
| US-eCTD4-551 | Inactive hyperlink | Warning | implemented_independent_precheck |
| US-eCTD4-552 | Non-relative hyperlink | Warning | implemented_independent_precheck |
| US-eCTD4-553 | Link does not inherit zoom | Warning | implemented_independent_precheck |
| US-eCTD4-554 | Study Id matches STUDYID or SPREFID in referenced Trial Summary | Warning | implemented_independent_precheck |

## US-eCTD4-543 implementation and evidence

US-eCTD4-543 is a Warning-level FDA criterion (effective 2024-09-16).
The pre-check traverses PDF outline entries and reports a leaf bookmark only
when it has neither a destination nor an action. Outline parents with child
entries are allowed to function as section headings and are not flagged solely
for lacking their own destination. Password-protected or malformed bookmark
trees remain not evaluable. This structural pre-check does not claim to assess
whether a valid destination is useful to a human reviewer.

## US-eCTD4-527 implementation and evidence

US-eCTD4-527 is a Warning-level FDA criterion with an effective date of
2024-09-16. The handler checks the final file-name suffix against the FDA
**Specification for File Format Types Using eCTD Specifications v9.3**,
supported from 2025-08-20. The published list includes document, image,
audio/video, coding-language, data, modeling/simulation, reporting and
chemical formats. The extension comparison is case-insensitive.

Implementation:
- Handler: `validate_fda_v4_criterion_527` in `src/open_ectd_validator/validator.py`.
- Runtime dispatch: FDA eCTD v4.0 profile only.
- Severity: Warning.
- Source: FDA Specification for File Format Types Using eCTD Specifications v9.3.
- Regression fixtures cover listed extensions, case-insensitive matching,
  missing extensions, unlisted extensions, directory names, symlink exclusion,
  empty packages and selected-profile execution.

Boundary: this is an extension allow-list pre-check only. It does not inspect
file signatures or content, validate accepted Module/location, enforce
application-specific permissible uses, or determine whether an archival PDF
copy is required. An empty package is not evaluable; it is not silently passed.
This does not establish complete FDA regional validation.

## US-eCTD4-528 implementation and evidence

US-eCTD4-528 is a Warning-level FDA criterion with an effective date of
2024-09-16. The handler inspects the selected package root and its real
subdirectories. It reports folders containing no regular files and no
non-symlink subdirectories. Parent folders that contain a child directory
are not flagged merely because the child itself is empty; the empty child is
reported separately.

Implementation:
- Handler: `validate_fda_v4_criterion_528` in `src/open_ectd_validator/validator.py`.
- Runtime dispatch: FDA eCTD v4.0 profile only.
- Severity: Warning.
- Source: FDA Specifications for eCTD v4.0 Validation Criteria v1.7, US-eCTD4-528.
- Regression fixtures cover an empty leaf folder, populated folders, an empty
  selected package root and selected-profile execution.

Boundary: symlinks are neither followed nor counted as package content.
This is an empty-folder pre-check only. It does not validate folder names,
path characters, file associations or package completeness, and it does not
establish complete FDA regional validation.

## US-eCTD4-529 implementation and evidence

US-eCTD4-529 is a Warning-level FDA criterion with an effective date of
2024-09-16. FDA describes this criterion as a PDF whose contents cannot be
processed, such as a corrupted or invalid PDF document.

Implementation:
- Handler: `validate_fda_v4_criterion_529` in `src/open_ectd_validator/validator.py`.
- Runtime dispatch: FDA eCTD v4.0 profile only.
- PDF engine: `pypdf`, promoted to a core dependency so the check is available
  in the standard installation.
- For each regular, non-symlink PDF, opens the document, enumerates pages,
  accesses content streams and attempts text extraction.
- Corrupt or invalid PDFs produce Warning findings. Password-protected PDFs
  that cannot be opened with an empty password are marked not evaluable here
  rather than being mislabeled as corrupt; password protection is a separate
  FDA criterion (US-eCTD4-535).
- Regression fixtures cover a valid PDF, a corrupt PDF, a package without
  PDFs, an encrypted PDF and selected-profile execution.

Boundary: this checks basic PDF processability only. It does not evaluate
embedded fonts, PDF version, annotations, links, bookmarks, security settings
or image-only content. Those are separate FDA PDF criteria. It does not
establish complete FDA regional validation.

## US-eCTD4-530 implementation and evidence

US-eCTD4-530 is a Warning-level FDA criterion with an effective date of
2024-09-16. FDA Portable Document Format (PDF) Specifications v4.1 require
non-standard fonts to be fully embedded and identify Times New Roman, Arial,
Courier New, Symbol and Zapf Dingbats as standard font families.

Implementation:
- Handler: `validate_fda_v4_criterion_530` in `src/open_ectd_validator/validator.py`.
- Runtime dispatch: FDA eCTD v4.0 profile only.
- PDF engine: `pypdf` (core dependency).
- Inspects font resources actually referenced by page text operators and
  recursively inspects Form XObject content streams.
- Accepts the FDA standard font families without requiring embedding.
- Warns when a used non-standard font has no non-empty FontFile, FontFile2
  or FontFile3 stream in a FontDescriptor. Type 3 fonts are treated as
  self-contained because their glyph programs are carried in CharProcs.
- Regression fixtures cover standard fonts, non-standard unembedded fonts,
  embedded font programs, unreferenced font resources and profile execution.

Boundary: this is a font-resource embedding pre-check. It does not prove that
all glyphs are embedded, validate subset completeness or font licensing, or
render the PDF to check visual fidelity. Password-protected and ambiguous
font resources are marked not evaluable. It does not establish complete FDA
PDF or regional validation.

## US-eCTD4-502 implementation and evidence

US-eCTD4-502 is a High Error with an effective date of 2024-09-16. The official FDA Regional Controlled Vocabulary package v1.2 ZIP was supplied and inspected. Its package history identifies the workbook as v1.7 (August 2026), and the CL13 Genericode as version 2.

The implementation imports the FDA CL13 Submission Unit Type value set and checks the FDA Submission Type against the allowed Submission Unit Type values in the workbook's **US Submission Type** worksheet. It verifies the official code-system OIDs before evaluating values. The seven active Submission Unit Type values are Original, Presubmission, Application, Amendment, Resubmission, Report and Correspondence. The workbook contains 11 active Submission Type entries with their allowed SubmissionUnit combinations.

The application-type to submission-type compatibility table is **not** included in US-eCTD4-502. That relationship belongs to the separately catalogued US-eCTD4-508 criterion and is not evaluated by this handler. The current 502 handler also does not infer regulatory-activity relationships across multiple sequences; it checks each Submission relationship present in the selected message. It is an independent pre-check, not full FDA regulatory validation.

Implementation:
- Handler: `validate_us_ectd4_502` in `src/open_ectd_validator/v4/fda_cv_validation.py`.
- Requires the operator-supplied official FDA Regional CV v1.2 ZIP.
- Confirms CL13 version 2 and OID `2.16.840.1.113883.3.989.5.1.2.2.1.13.2`.
- Uses Submission Type OID `2.16.840.1.113883.3.989.5.1.2.2.1.12.5`.
- Regression fixtures cover an allowed Annual Report/Report combination, a rejected Annual Report/Application combination, and non-FDA OIDs.
- FDA CV ZIP SHA-256 inspected for this implementation: `ac2d32e3275baa939f34f11a1b7527df9f149d0212cd723208ec83d17f5d3472`.
- CL13 Genericode SHA-256: `8b68764d538f483b0c1997901103800cec5ca8c75dd67c8e0c9293a6b2844755`.
- Workbook SHA-256: `a5aaf5a43b1269ee2899f8e4f2e696d83d495053cac25e6f5ac08d34690d6624`.

The CV ZIP is supplied at runtime and is not bundled into the application or downloaded by the validator. Missing or non-FDA message OIDs are left to separate message/schema checks rather than being guessed by this rule.

## US-eCTD4-503 implementation and evidence

US-eCTD4-503 is a High Error with an effective date of 2024-09-16. The
criterion requires the sequence number in `submissionunit.xml` to match the
physical sequence folder name. FDA Regional IG v1.9, section 4.1, specifies
that the folder is named with the actual sequence number (for example, `1`),
not a zero-padded v3.2.2-style name.

For a non-grouped Submission Unit, the handler compares its single
`componentOf1.sequenceNumber@value` with the immediate parent folder name.
For a grouped Submission Unit, the FDA guide states that all submitted
documents must be referenced under one application element and that this
primary application's sequence number names the folder. The handler therefore
identifies the unique application element containing documents and compares
its associated sequence number. If the grouped message does not identify
exactly one such application, the rule is reported as `not_evaluable`, not
passed. Malformed XML produces a failed execution, not a pass.

Implementation:
- Handler: `validate_fda_v4_criterion_503` in `src/open_ectd_validator/validator.py`.
- Runtime dispatch: FDA eCTD v4.0 profile only.
- Severity: `ERROR` (FDA High Error).
- Effective date retained in the profile manifest: `2024-09-16`.
- Regression fixtures cover a matching folder, mismatched sequence, zero-padded folder, grouped primary-application selection, ambiguous grouped message, missing message, malformed XML, nested sequence-number rejection, and full profile-pipeline dispatch.

This is an independent criterion pre-check. It does not implement ICH
application-history uniqueness, grouped-submission sequence consistency
across applications, or other FDA grouped-submission criteria.

Sources:
- [FDA Specifications for eCTD v4.0 Validation Criteria v1.7](https://www.fda.gov/media/194434/download), US-eCTD4-503.
- [FDA Regional eCTD v4.0 Module 1 Implementation Guide v1.9](https://www.fda.gov/media/194432/download), section 4.1 and section 8.3.

## Implementation sequence

1. **Source and rule inventory:** pin the FDA criteria v1.7, Regional IG v1.9 and regional CV v1.2 baselines; keep ICH rules separate from FDA-specific rules.
2. **Message-level FDA checks:** implement simple, deterministic XML checks first, with authority severity and effective-date handling.
3. **Regional vocabulary and message semantics:** import and map the exact FDA regional CV release, then implement message-header, Submission Unit, submission, application, contact and keyword rules.
4. **Package and file checks:** validate FDA folder structure, file placement, forms, file extensions and unassociated files against the regional guide.
5. **Study data checks:** add XPT metadata and study/document cross-checks only with suitable local parsers and positive/negative fixtures.
6. **PDF checks:** implement each PDF criterion separately, with parser capability and unsupported/corrupt-file behavior explicitly tested.
7. **Grouped submissions and history:** implement application/regulatory-activity relationships only when the necessary multi-sequence context is supplied.

Every criterion must have a source pointer, exact effective date, applicability, severity, an executable handler, positive and negative fixtures, and a coverage state. US-eCTD4-501 is covered by boundary tests for values exactly at and above the published limits. US-eCTD4-558 checks the FDA regional OID root in receiver.device.id.item, rejects an ICH-only OID, and records the rule as not evaluable when no submissionunit.xml is present. The FDA Regional IG v1.9 sample itself retains an identifierName label for IG v1.5; this check intentionally validates only the documented OID root, not the label or the separate ICH OID. A criterion is not marked implemented merely because an adjacent generic check exists.

## Effective-date control

FDA criteria v1.7 assigns **2027-01-16** as the effective date for ICH criteria eCTD4-084 and eCTD4-085. The current date of this baseline is 2026-12-17. Those criteria must be represented with their published future effective dates and must not be described as currently effective before that date. The same document assigns **2027-01-16** as the effective date for FDA criterion **US-eCTD4-560** (Submission Unit Type uniqueness). It is therefore also future-effective on this baseline date. Effective dates must be retained per criterion, not inferred from the PDF publication date.

## Official sources

- [FDA eCTD v4.0 and Regional Module 1 submission standards](https://www.fda.gov/drugs/electronic-regulatory-submission-and-review/ectd-submission-standards-ectd-v40-and-regional-m1)
- [FDA Specifications for eCTD v4.0 Validation Criteria, version 1.7 (October 2026)](https://www.fda.gov/media/194434/download?attachment=)
- [FDA Regional eCTD v4.0 Module 1 Implementation Guide, version 1.9 (August 2026)](https://www.fda.gov/media/194432/download?attachment=)
- [ICH eCTD v4.0 implementation package and controlled vocabularies](https://admin.ich.org/page/ich-electronic-common-technical-document-ectd-v40)


## US-eCTD4-504 implementation and evidence

US-eCTD4-504 is a High Error with an effective date of 2024-09-16. FDA
Regional IG v1.9 section 8.3 defines a grouped submission as one Submission
Unit applied to multiple Submissions. It requires all regulatory activities
within the same application in that group to use the same sequence number.
The same sequence number is expected when multiple regulatory activities
within one application are submitted together; different applications in the
group may have different sequence numbers.

The handler evaluates each local `submissionunit.xml` independently. For
each direct `componentOf1` Submission entry, it reads the single
`sequenceNumber@value` and the FDA application identifier under
`submission/componentOf/application/id/item`. Application identity is the
pair `id.item@root` (FDA Center namespace) and `id.item@extension`
(application number). It reports a High Error only when one such application
identity is associated with more than one distinct sequence number in the
same Submission Unit.

Missing or ambiguous sequence/application identifiers are reported as
`not_evaluable`; malformed XML fails execution rather than passing. The
handler does not compare history across separate Submission Units and does
not implement ICH sequence uniqueness, grouped submission-type consistency,
application-type consistency, or primary-application file placement.

Implementation:
- Handler: `validate_fda_v4_criterion_504` in `src/open_ectd_validator/validator.py`.
- Runtime dispatch: FDA eCTD v4.0 profile only.
- Severity: `ERROR` (FDA High Error).
- Effective date: `2024-09-16`.
- Regression fixtures cover same-application conflict, same-application same-sequence pass, different applications with different sequences, Center namespace separation, missing application number, and full profile-pipeline dispatch.

Sources:
- [FDA Specifications for eCTD v4.0 Validation Criteria v1.7](https://www.fda.gov/media/194434/download), US-eCTD4-504.
- [FDA Regional eCTD v4.0 Module 1 Implementation Guide v1.9](https://www.fda.gov/media/194432/download), sections 8.2.10 and 8.3.


## US-eCTD4-505 implementation and evidence

US-eCTD4-505 is a Warning with an effective date of 2024-09-16. The FDA
criteria v1.7 description identifies a duplicate Context of Use priority
number within a context group. FDA's corrective action notes that display
ordering falls back to the most recent sequence values first, then document
title alphabetically.

The ICH eCTD v4.0 Implementation Guide defines the priority number as the
ordering value for Context of Use elements. A context group is defined by the
Context of Use code and code system together with the Keyword code and code
system combination(s). The implementation therefore does not compare
priority values across unrelated headings or keyword combinations. Suspended
Contexts of Use are excluded from this ordering check. A suspension uses the
same identifier and priority number as the prior active CoU; when that prior
record is present in supplied local history, the handler retires it from the
active duplicate-priority calculation. Missing prior history, an application/sequence that cannot be resolved from the prior CoU
identifier and the current Submission Unit, or a changed priority is reported as not
evaluable. Grouped Submission Units are supported when the prior CoU identifies one
application and that application has one sequence in the suspending unit.
The same identifier cannot be reactivated after suspension. This local pre-check
does not replace ICH history criteria eCTD4-080 or eCTD4-026.

The handler:
- Reads every local `submissionunit.xml` under the selected package root.
- Resolves each Context of Use Document Reference to exactly one application.
- Groups records by application identity, Context of Use code/codeSystem,
  and the complete sorted set of Keyword code/codeSystem pairs.
- Warns when distinct active Context of Use identifiers in one group
  share a priority number.
- Treats each submitted Context of Use as a uniquely identified record. A
  repeated identifier in the supplied history is not silently treated as an
  update; the 505 evaluation becomes not evaluable for that history.
- Applies explicit lifecycle replacement only when the referenced prior
  Context of Use is from the same application, an earlier sequence, and the
  same Context of Use code/Keyword code combination. A replacement cannot
  change the context group.
- Rejects an attempted replacement of a Context of Use that has already been
  made obsolete by an earlier replacement; ICH does not permit an obsolete
  Context of Use to be replaced again.
- Does not infer replacement from a matching document, title, priority, or
  context-group value. The explicit related Context of Use identifier is
  required to establish the replacement relationship.
- Records the FDA ordering fallback (most recent sequence, then document
  title) in diagnostic details.
- Requires exactly one explicit Context of Use statusCode with a value of
  `active` or `suspended`; missing or unsupported values are not evaluable
  rather than being assumed active.
- Returns `not_evaluable` if a Context of Use cannot be reliably associated
  with its application or its context-group identity cannot be resolved.

Scope boundary: this is a local-package-history pre-check. It cannot establish
that the selected package contains the complete application history, so a
zero-finding result must not be interpreted as proof that no duplicate exists
in omitted prior sequences. It does not replace full FDA or ICH message/schema
validation.

Implementation:
- Handler: `validate_fda_v4_criterion_505` in `src/open_ectd_validator/validator.py`.
- Runtime dispatch: FDA eCTD v4.0 profile only.
- Severity: `WARNING` (FDA Warning).
- Effective date: `2024-09-16`.
- Regression fixtures cover duplicate priorities, different Context of Use
  codes, different Keyword combinations, order-independent keyword grouping,
  cross-sequence replacement lifecycle, same-context-group enforcement,
  obsolete-context replacement rejection, repeated identifiers, invalid
  same-sequence/cross-application replacement links, application separation,
  unresolved Document References, and profile-pipeline dispatch.

Sources:
- [FDA Specifications for eCTD v4.0 Validation Criteria v1.7](https://www.fda.gov/media/194434/download), US-eCTD4-505.
- [ICH eCTD v4.0 Implementation Guide v1.7](https://admin.ich.org/page/ich-electronic-common-technical-document-ectd-v40), sections 9.2.5, 9.2.6.2.1, and 9.2.11.3.4 (unique CoU identifiers and explicit replacement lifecycle).
- [FDA eCTD v4.0 Technical Conformance Guide v1.5](https://www.fda.gov/media/179700/download), section 1.5.2.


## US-eCTD4-510 implementation and evidence

US-eCTD4-510 is implemented as a scoped independent pre-check. For each `submissionunit.xml`, it inspects each direct `componentOf1/submission/componentOf/application/id/item` and requires `item@extension` to match exactly six ASCII digits. Invalid non-empty values produce a High Error finding. Missing or structurally ambiguous identifiers are reported as not evaluable rather than silently passed; required-identifier cardinality remains the responsibility of the separate ICH identifier criteria. This check does not validate application type, FDA form selection, or application references.

The implementation is based on FDA Specifications for eCTD v4.0 Validation Criteria v1.7, US-eCTD4-510 (effective 2024-09-16), which explicitly identifies `application.id.item@extension` as the value to contain six digits. FDA Regional IG v1.9 remains the selected regional message baseline. Criterion-specific positive, negative, grouped-application, missing-field, malformed-message, and profile-dispatch tests are included. This is one criterion only and does not imply complete FDA regional validation.


## US-eCTD4-513 applicant company-name pre-check

US-eCTD4-513 is implemented as an independently executable FDA Warning-level pre-check. For every Submission application's applicant, it inspects sponsoringOrganization/name/part@value. A missing applicant/company-name path or a blank value produces a Warning. Multiple or ambiguous applicant/name structures are returned as not evaluable; malformed XML fails execution. The check does not verify the legal identity of the company or compare the name with an FDA form.

The criterion is based on FDA Specifications for eCTD v4.0 Validation Criteria v1.7, US-eCTD4-513 (effective 2024-09-16), and the FDA Regional eCTD v4.0 Module 1 Implementation Guide v1.9. FDA's criterion states that no corrective action is necessary unless FDA notifies the applicant that it cannot process the submission. Criterion-specific positive, negative, missing-applicant, malformed-message and profile-dispatch tests are included.

Sources:
- [FDA Specifications for eCTD v4.0 Validation Criteria v1.7](https://www.fda.gov/media/194434/download), US-eCTD4-513.
- [FDA Regional eCTD v4.0 Module 1 Implementation Guide v1.9](https://www.fda.gov/media/194432/download), section 8.2.11.



## US-eCTD4-514 application-reference prefix pre-check

US-eCTD4-514 is implemented as an independently executable FDA Warning-level pre-check. It inspects each direct Submission application's `reference/applicationReference/id@extension`. The FDA Regional eCTD v4.0 Module 1 IG v1.9 section 8.2.12 permits zero to many application references and requires the referenced application identifier extension to contain a case-sensitive uppercase application prefix plus the assigned six-digit number.

The implementation uses the finite prefix list in IG v1.9 section 10, Table 8: `NDA`, `ANDA`, `BLA`, `IND`, `MF`, `EUA`, `IDE`, `PMA`, and `510K`. It requires exactly six ASCII digits after the prefix. A missing or malformed extension produces a Warning. An application with no application references is valid for this check. Ambiguous application-reference identifier structure is reported as not evaluable; malformed XML fails execution.

Scope boundary: this check does not establish that the referenced application exists, validate that the referenced application Center OID matches its prefix, or validate the current application's type. It does not inspect application prefixes in document reuse paths or forward-compatibility leaf references; those are distinct contexts.

Implementation:
- Handler: `validate_fda_v4_criterion_514` in `src/open_ectd_validator/validator.py`.
- Runtime dispatch: FDA eCTD v4.0 profile only.
- Severity: `WARNING` (FDA Warning).
- Effective date: `2024-09-16`.
- Tests cover all nine prefixes in the IG list, lowercase/malformed values, multiple references, zero-reference applications, missing messages, malformed XML and profile dispatch.

Sources:
- [FDA Specifications for eCTD v4.0 Validation Criteria v1.7](https://www.fda.gov/media/194434/download), US-eCTD4-514.
- [FDA Regional eCTD v4.0 Module 1 Implementation Guide v1.9](https://www.fda.gov/media/194432/download), sections 8.2.12 and 10, Table 8.



## US-eCTD4-515 Contact Party email-length pre-check

US-eCTD4-515 is implemented as an independently executable FDA Warning-level pre-check. The FDA criterion states that an email address longer than 64 characters produces a Warning (effective 2024-09-16). FDA Regional eCTD v4.0 Module 1 IG v1.9 section 8.2.9.1 places Contact Party under `submissionUnit/componentOf1/submission/callBackContact/contactParty`; section 8.2.9.2.2.2 defines the Contact Person telecom structure and its example represents email values as `mailto:` URIs.

The implementation checks each `mailto:` value in `contactParty/contactPerson/telecom/item@value`. It measures the address text after the `mailto:` scheme, excluding the scheme itself, and warns only when that address text is longer than 64 characters. Exactly 64 characters is accepted. Phone and fax telecom items are ignored.

Scope boundary: this check does not validate email syntax, deliverability, domain validity, or whether the contact's role is appropriate. It does not implement the separate US-eCTD4-524 regulatory-contact requirement or US-eCTD4-559 contact-type uniqueness rule. Missing contact information is not treated as a US-eCTD4-515 finding.

Implementation:
- Handler: `validate_fda_v4_criterion_515` in `src/open_ectd_validator/validator.py`.
- Runtime dispatch: FDA eCTD v4.0 profile only.
- Severity: `WARNING` (FDA Warning).
- Effective date: `2024-09-16`.
- Tests cover 64/65-character boundaries, exclusion of the `mailto:` scheme from the count, phone/fax exclusion, multiple email items, case-insensitive scheme handling, no-email contacts, malformed XML and profile dispatch.

Sources:
- [FDA Specifications for eCTD v4.0 Validation Criteria v1.7](https://www.fda.gov/media/194434/download), US-eCTD4-515.
- [FDA Regional eCTD v4.0 Module 1 IG v1.9](https://www.fda.gov/media/194432/download), sections 8.2.9.1 and 8.2.9.2.2.2.


## US-eCTD4-559 Contact Party type immutability pre-check

US-eCTD4-559 is implemented as an independently executable FDA Warning-level
history pre-check. It compares each Contact Party's `code@code` and
`code@codeSystem` across the sequence messages supplied under the selected
package root, scoped by the FDA application identifier and stable
`contactParty.id@root`. A type change while retaining the same Contact Party
identifier produces a Warning.

The implementation follows FDA Regional eCTD v4.0 Module 1 IG v1.9:
`contactParty.id@root` and `contactParty.code` are immutable. A Contact
Person may be assigned more than one role by submitting multiple Contact
Party elements; a role change is represented by suspending the old Contact
Party and submitting a new Contact Party with a new identifier. Updates to
the person's name or telecom details do not change the Contact Party type.

Scope boundaries: this check only sees the local sequence history supplied
to the validator. It cannot prove that earlier application history is
complete, authenticate the real-world identity of a Contact Person, or infer
a missing prior Contact Party record. It does not replace schema or
controlled-vocabulary validation.

Regression fixtures cover unchanged type with changed person details,
changed type for a stable ID, a new ID for a new role, application scoping,
same-message type conflict, missing identifiers, malformed XML, and profile
dispatch.

Sources:
- [FDA Specifications for eCTD v4.0 Validation Criteria v1.7](https://www.fda.gov/media/194434/download), US-eCTD4-559.
- [FDA Regional eCTD v4.0 Module 1 Implementation Guide v1.9](https://www.fda.gov/media/194432/download), sections 8.2.9.2.1.1, 8.2.9.2.1.2 and 8.2.9.6.


## US-eCTD4-561 implementation and evidence

US-eCTD4-561 is implemented as an independent High Error pre-check, effective 2027-01-16. It compares the FDA Submission Type code and code-system OID across supplied sequence history, keyed by the FDA application identity and the unique Submission UUID for the regulatory activity. The FDA Regional IG v1.9 identifies the Submission element as the regulatory activity and requires subsequent sequences to reference the UUID established for that activity. For the first v4.0 message to an activity opened in v3.2.2, the handler uses the unique UUID item while preserving the additional FDA namespace/legacy sequence item as a separate identifier; it does not mistake that OID item for a second activity.

Implementation:
- Handler: validate_fda_v4_criterion_561 in src/open_ectd_validator/validator.py.
- Registered in profiles/fda_ectd_4_0.yaml.
- Requires a unique Submission UUID, one linked FDA Application identity, one FDA Submission Type code, and the official FDA Submission Type OID.
- Emits a High Error finding when a later sequence in the same application/regulatory activity changes the Submission Type.
- Criterion tests cover consistent history, changed type, application scoping, distinct regulatory activities, the v3.2.2-to-v4.0 open-activity identifier pattern, missing/invalid identifiers, malformed XML and profile execution.
- The evaluator only sees the local sequence history supplied by the operator. It cannot prove that omitted earlier sequences are absent or that the supplied dossier is complete.
- Same-sequence grouped-submission consistency remains the separate scope of US-eCTD4-507. This handler does not claim to implement US-eCTD4-507.

Source basis: FDA Specifications for eCTD v4.0 Validation Criteria v1.7, US-eCTD4-561; FDA Regional eCTD v4.0 Module 1 Implementation Guide v1.9, sections 7.4 and 8.2.8. FDA lists this High Error as effective 2027-01-16.


## US-eCTD4-507 grouped Submission Type consistency

US-eCTD4-507 is implemented as a High Error independent pre-check. For each
local `submissionunit.xml`, it examines the Submission entries under the
Submission Unit's `componentOf1` elements. When more than one Submission is
present, every entry must use the same FDA Submission Type code and code
system. The comparison is confined to one message, matching FDA's grouped
submission definition. Separate messages are not grouped together by this
rule.

The handler reports missing or structurally ambiguous Submission Type data as
not evaluable, rejects malformed XML as a failed execution, and does not
claim US-eCTD4-508 application-type compatibility or US-eCTD4-561 history
consistency. FDA's Technical Conformance Guide describes grouped submissions
as one submissionunit.xml containing multiple submissions and states that
only one submission type may be used across all regulatory activities in the
group.

Criterion-specific fixtures cover matching and conflicting grouped values,
single submissions, independent messages, invalid OID, malformed XML and
profile dispatch.

## US-eCTD4-560 implementation and evidence

US-eCTD4-560 is implemented as an independent Warning-level history pre-check, effective 2027-01-16. It flags a repeat of an FDA one-time Submission Unit Type (Application, Original, Report or Correspondence) in a later sequence for the same application identity and Submission UUID. The handler uses the FDA CL13 code values and the FDA Submission Type code-system OID; Amendment, Presubmission and Resubmission are not treated as one-time types by this check.

Scope boundary: the evaluator sees only the local sequence history supplied by the operator. It cannot establish that omitted application history is complete. Same-sequence grouped-submission consistency is separate and is not claimed by this handler.

Implementation:
- Handler: `validate_fda_v4_criterion_560` in `src/open_ectd_validator/validator.py`.
- Runtime dispatch: FDA eCTD v4.0 profile only.
- Severity: Warning; effective 2027-01-16.
- Regression tests cover all four restricted unit types, repeatable Amendment/Resubmission types, activity UUID and application scoping, same-sequence behavior, missing activity identity, malformed XML and profile dispatch.

Source: [FDA Specifications for eCTD v4.0 Validation Criteria v1.7](https://www.fda.gov/media/194434/download), US-eCTD4-560.


## US-eCTD4-509 grouped Application Type consistency

US-eCTD4-509 is implemented as a High Error independent pre-check. For each
local `submissionunit.xml` containing multiple `componentOf1` entries, the
handler resolves exactly one linked Application per Submission and compares
the `application.code@code` and `codeSystem` pair. A mismatch produces a
finding. Single-Application messages are not compared, and separate messages
are not treated as a grouped submission.

The handler requires the FDA Application Type code-system OID
`2.16.840.1.113883.3.989.5.1.2.2.1.1.2`. Missing, ambiguous or unexpected
code-system data is reported as not evaluable rather than guessed. This
criterion-specific check does not validate each code against the complete FDA
Application Type controlled vocabulary, nor does it establish full FDA
regional validation.

Sources: FDA Specifications for eCTD v4.0 Validation Criteria v1.7,
US-eCTD4-509; FDA Regional eCTD v4.0 Module 1 Implementation Guide v1.9,
section 8.2.10.2.2.


## US-eCTD4-508 Application Type and Submission Type compatibility

The US-eCTD4-508 pre-check reads the FDA Application Type code list from the
active Regional CV v1.2 Genericode package and compares each linked
Submission/Application pair with FDA eCTD v4.0 Technical Conformance Guide
v1.5, Appendix A, Table 2. The compatibility matrix covers all 11 FDA
Submission Types and the allowed application categories (NDA, ANDA, BLA,
IND, MF and EUA). A prohibited pair produces a High Error.

Missing or ambiguous Application Type vocabulary, unsupported code values,
and structurally ambiguous relationships are reported as not evaluable.
The rule does not independently validate every application code under
eCTD4-040 or replace the remaining FDA validation criteria.

Sources: FDA Specifications for eCTD v4.0 Validation Criteria v1.7,
US-eCTD4-508; FDA eCTD v4.0 Technical Conformance Guide v1.5,
Appendix A, Table 2; FDA Regional eCTD v4.0 Module 1 IG v1.9,
section 8.2.10.2.2.

## US-eCTD4-531 PDF security restriction pre-check

US-eCTD4-531 is a Warning-level criterion effective 2024-09-16. FDA states
that PDFs must not use security settings or password protection that prevent
reviewers from printing, selecting text or graphics, or making changes to
text, notes and form fields. FDA Forms downloaded from the FDA Forms website
are an explicit exception and should be submitted as provided.

Implementation:
- Handler: `validate_fda_v4_criterion_531` in
  `src/open_ectd_validator/v4/fda_pdf_security.py`.
- Runtime dispatch: FDA eCTD v4.0 profile only.
- Inspects the PDF Standard Security Handler permission flags for printing,
  document modification, text/graphics extraction, annotation modification
  and form filling.
- Recognizes FDA Forms only when an explicit form identifier is present in
  the filename or PDF metadata. This recognition is intentionally narrow and
  is not an exhaustive FDA Forms catalogue.
- Password-protected files that cannot be opened with an empty password and
  ambiguous permission dictionaries are marked not evaluable. Password
  protection is separately covered by US-eCTD4-535.
- Regression fixtures cover restricted permissions, permitted encrypted
  PDFs, password-protected PDFs, a recognized FDA Form, no-PDF packages and
  selected-profile execution.

Boundary: this is a permission-restriction pre-check. It does not remove or
change security settings, does not infer FDA Form status from a folder path,
and does not establish complete FDA PDF or regional validation.



## US-eCTD4-536 PDF annotation pre-check

US-eCTD4-536 has a partial annotation detector for FDA eCTD v4.0. It
inspects each regular, non-symlink PDF for page annotation-array entries.
However, FDA permits annotations in Module 1 sections 1.14 and 1.15 and in
Annotated Case Report Forms. Because the current pipeline does not resolve
those package-placement exceptions, an annotated PDF is reported as
not_evaluable rather than as a Warning finding. Password-protected files that
cannot be opened with an empty password are also not evaluable and remain
separately covered by US-eCTD4-535.

Implementation:
- Handler: `validate_fda_v4_criterion_536` in
  `src/open_ectd_validator/v4/fda_pdf_checks.py`.
- Runtime dispatch: FDA eCTD v4.0 profile only.
- Regulatory severity: Warning; evaluator status remains partial until
  permitted placement exceptions can be resolved from package context.
  Source baseline: FDA Specifications for eCTD v4.0 Validation Criteria v1.7.
- Regression tests cover a plain PDF, a PDF containing a text annotation,
  password-protected not-evaluable handling and selected-profile execution.

Scope boundary: this detector does not classify annotation subtypes or
infer document placement from filenames. The exception text is explicit in
FDA criterion US-eCTD4-536 (FDA Validation Criteria v1.7, page 63):
annotations are permitted only for Module 1 sections 1.14 and 1.15 and
Annotated Case Report Forms. Until the submission pipeline can resolve those
placements, detected annotations remain not_evaluable. This is not complete
FDA PDF or regional validation.

Source: [FDA Specifications for eCTD v4.0 Validation Criteria v1.7,
US-eCTD4-536](https://www.fda.gov/media/194434/download#page=63).



## US-eCTD4-534 PDF opening-settings pre-check

US-eCTD4-534 is implemented as a Warning-level independent pre-check.
The FDA v1.7 criterion calls for a Bookmarks and Pages navigation panel when
bookmarks exist, Pages-only navigation otherwise, and inherited zoom for
bookmarks and links.

The implementation inspects the PDF catalog PageMode against bookmark
presence and checks explicit internal bookmark, link and document-open
destinations for an XYZ destination with a null zoom operand. A missing
document OpenAction is treated as the reader's default initial view. An
unresolved named destination, malformed bookmark tree, unsupported open
action, or password-protected PDF is reported as not evaluable, not passed.

Implementation:
- Handler: `validate_fda_v4_criterion_534` in
  `src/open_ectd_validator/v4/fda_pdf_checks.py`.
- Runtime dispatch: FDA eCTD v4.0 profile only.
- Severity: Warning; effective 2024-09-16.
- Regression tests cover Pages-only mode, bookmark navigation, inherited
  zoom, fixed-zoom internal links, password-protected PDFs and profile
  execution.

Scope boundary: this is a structural PDF dictionary pre-check. It does not
render PDFs in Adobe Acrobat or prove identical behavior across PDF viewers.
It does not modify submitted files or claim complete FDA PDF validation.

Source: FDA Specifications for eCTD v4.0 Validation Criteria v1.7,
US-eCTD4-534; FDA Portable Document Format Specifications.



## US-eCTD4-538 broken remote-bookmark file pre-check

US-eCTD4-538 is implemented as a Warning-level independent pre-check for
PDF bookmarks whose remote GoToR file target does not exist in the selected
submission package. Relative targets are resolved from the PDF's containing
directory and constrained to the package root. An absent target produces a
finding.

Absolute paths, URI targets, package-escaping paths, missing file
specifications and password-protected PDFs are not evaluable rather than
being treated as broken or valid. Existing targets are accepted by this
specific check; whether a bookmark is external or otherwise permitted is
outside its scope and belongs to separate FDA criteria.

Implementation:
- Handler: `validate_fda_v4_criterion_538` in
  `src/open_ectd_validator/v4/fda_pdf_checks.py`.
- Runtime dispatch: FDA eCTD v4.0 profile only.
- Severity: Warning; effective 2024-09-16.
- Regression tests cover missing and existing package-local targets,
  package-escaping references, and selected-profile execution.

Scope boundary: this checks remote bookmark file existence only. It does not
validate named destinations, page references, bookmark corruption or
hyperlinks, and it does not render PDF navigation in a viewer.

Source: FDA Specifications for eCTD v4.0 Validation Criteria v1.7,
US-eCTD4-538 (broken bookmark).



## US-eCTD4-539 corrupt remote-bookmark PDF pre-check

US-eCTD4-539 is implemented as a Warning-level independent pre-check for
package-local remote GoToR bookmarks whose target exists as a PDF but cannot
be parsed with strict PDF parsing or has no accessible page tree. Missing
targets are left to US-eCTD4-538.

Encrypted remote targets and non-PDF targets are not evaluable rather than
being labelled corrupt. Absolute/URI targets and paths outside the package
root are also not evaluable. This check does not follow remote bookmarks
outside the selected package.

Implementation:
- Handler: `validate_fda_v4_criterion_539` in
  `src/open_ectd_validator/v4/fda_pdf_checks.py`.
- Runtime dispatch: FDA eCTD v4.0 profile only.
- Severity: Warning; effective 2024-09-16.
- Regression tests cover corrupt and readable PDF targets, encrypted-target
  not-evaluable handling, and selected-profile execution.

Scope boundary: this is a parser-level check for package-local remote PDF
targets. It does not verify every PDF viewer's ability to open the file,
validate bookmark destinations or replace US-eCTD4-538/540.

Source: FDA Specifications for eCTD v4.0 Validation Criteria v1.7,
US-eCTD4-539 (corrupt bookmark).


## US-eCTD4-540 missing bookmark destination or page pre-check

US-eCTD4-540 is implemented as a Warning-level independent pre-check for
local PDF outline entries. It resolves named destinations through the PDF
name tree and verifies that direct page references belong to the document's
page tree. Missing named destinations or page references produce a finding.
Malformed or ambiguous destination structures and password-protected PDFs
are marked not evaluable rather than passed. Remote GoToR bookmarks remain
separately scoped to US-eCTD4-538 (missing target file) and -539 (unreadable
remote PDF target).

Implementation:
- Handler: `validate_fda_v4_criterion_540` in
  `src/open_ectd_validator/v4/fda_pdf_checks.py`.
- Runtime dispatch: FDA eCTD v4.0 profile only.
- Severity: Warning; effective 2024-09-16.
- Regression tests cover valid page targets, missing named destinations,
  password-protected PDFs and the no-PDF not-applicable case.

Source: FDA Specifications for eCTD v4.0 Validation Criteria v1.7,
US-eCTD4-540 (bookmark has non-existent named destination or page).

## US-eCTD4-541 multiple-action bookmark pre-check

US-eCTD4-541 is implemented as a Warning-level independent pre-check for
local PDF outline entries. It inspects each bookmark action dictionary and
flags a non-null /Next action chain, which represents more than one action.
Bookmarks with no action or a single action are accepted. Password-protected
PDFs and malformed bookmark/action structures are marked not evaluable.
This check does not assess link annotations or additional actions elsewhere
in the PDF; those require their own criterion-specific handlers.

Implementation:
- Handler: `validate_fda_v4_criterion_541` in
  `src/open_ectd_validator/v4/fda_pdf_checks.py`.
- Runtime dispatch: FDA eCTD v4.0 profile only.
- Severity: Warning; effective 2024-09-16.
- Regression tests cover single-action and chained-action bookmarks and
  password-protected PDFs.

Source: FDA Specifications for eCTD v4.0 Validation Criteria v1.7,
US-eCTD4-541 (multiple action bookmark).

## US-eCTD4-542 implementation and evidence

US-eCTD4-542 is a Warning-level criterion for bookmarks that reference
content external to the submitted application. The pre-check inspects PDF
outline actions and flags URI and Launch actions, plus GoToR targets that
are absolute, URI-based or resolve outside the selected package.

Relative GoToR references that resolve inside the package are treated as
application-local and are not flagged. Missing relative targets remain
covered by US-eCTD4-538, avoiding duplicate external-bookmark findings.
Password-protected and malformed bookmark structures are not evaluable.

Implementation:
- Handler: `validate_fda_v4_criterion_542` in
  `src/open_ectd_validator/v4/fda_pdf_checks.py`.
- Runtime dispatch: FDA eCTD v4.0 profile only.
- Severity: Warning; effective date: 2024-09-16.
- Regression fixtures cover URI actions, out-of-package remote targets,
  package-local remote targets, missing-target separation and encryption.

Boundary: this is a structural PDF bookmark pre-check. It does not dereference
web resources or launch external applications, and it does not claim that
all possible PDF action extensions are safe or fully interpreted.

Source: [FDA Specifications for eCTD v4.0 Validation Criteria v1.7,
US-eCTD4-542](https://www.fda.gov/media/194434/download).


## US-eCTD4-544 implementation and evidence

US-eCTD4-544 is a Warning-level FDA criterion (effective 2024-09-16).
The independent pre-check inspects PDF outline GoToR file specifications and
flags rooted POSIX paths, drive-qualified Windows paths, and UNC paths. Relative
file paths are accepted. URI and Launch actions remain in the US-eCTD4-542
scope; missing relative targets remain in US-eCTD4-538. This is a structural
pre-check and does not claim full PDF conformance.


## US-eCTD4-545 implementation and evidence

US-eCTD4-545 is a Warning-level FDA criterion (effective 2024-09-16).
The pre-check traverses PDF outline entries and inspects explicit bookmark
destinations. It accepts XYZ destinations only when the zoom operand is null
or zero, which preserves the current viewer magnification. Fit, FitH, FitV,
FitR and other destination modes are reported because they select a view
instead of inheriting the current zoom. Named destinations are resolved
through the PDF reader's name tree. Password-protected or malformed bookmark
structures remain not evaluable. This is a scoped structural pre-check, not
a complete assessment of PDF viewer behavior.


## US-eCTD4-546 implementation and evidence

US-eCTD4-546 is a Warning-level FDA criterion (effective 2024-09-16).
The pre-check inspects PDF Link annotations with GoToR file actions and
resolves relative file targets against the containing PDF directory. Targets
are constrained to the selected package root; missing files produce a
Warning. Internal page/name destinations and URI/email links are not treated
as package files. Absolute targets and paths escaping the package are
reported as not evaluable by this check, rather than mislabeled as missing.
Password-protected or malformed link structures remain not evaluable. This
is a scoped structural pre-check and does not claim full PDF hyperlink
conformance or operating-system launch behavior.


## US-eCTD4-547 implementation and evidence

US-eCTD4-547 is a Warning-level FDA criterion (effective 2024-09-16).
The pre-check inspects package-relative GoToR file actions. When a referenced
file exists, it attempts to open the target; PDF targets are parsed and their
page trees resolved to expose malformed or truncated documents. Missing
targets remain exclusively in US-eCTD4-546. Internal destinations and URI
links are excluded. Absolute paths and package-escaping paths are not
evaluated by this relative-file check. This is a scoped openability pre-check,
not a guarantee that every operating system or PDF viewer can open the file.


## US-eCTD4-548 implementation and evidence

US-eCTD4-548 is a Warning-level FDA criterion (effective 2024-09-16).
The independent pre-check inspects PDF Link annotations with direct local
Destinations or GoTo actions. Named destinations are resolved against the
PDF's named-destination map, and page destinations are checked against the
source PDF page tree. Missing named destinations or page references produce
a Warning. URI and GoToR actions are excluded from this local-destination
check. Password-protected and malformed structures are reported as not
evaluable where their destination cannot be inspected. This is a scoped
structural check, not a guarantee of identical behavior across PDF viewers.


## US-eCTD4-550 external hyperlink pre-check

US-eCTD4-550 is a Warning-level FDA criterion (effective 2024-09-16).
The independent pre-check inspects PDF Link annotation action dictionaries
for URI actions that reference external web or email destinations. It also
checks URI actions nested in chained /Next actions. Internal /GoTo actions,
package-relative /GoToR file actions and direct destinations are not
classified as external web/email hyperlinks. Password-protected or malformed
structures may be not evaluable. This scoped structural check does not claim
full PDF viewer interoperability.

## US-eCTD4-549 multiple-action hyperlink pre-check

US-eCTD4-549 is a Warning-level FDA criterion (effective 2024-09-16).
The independent pre-check inspects PDF Link annotations for an action
dictionary containing a chained `/Next` action. Direct destinations without
an action dictionary are not treated as multiple actions. Password-protected
or malformed structures may be not evaluable. This check is distinct from
US-eCTD4-541, which inspects PDF outline bookmarks.


## US-eCTD4-552 implementation and evidence

US-eCTD4-552 is a Warning-level criterion effective 2024-09-16. The scoped
pre-check inspects PDF Link annotation GoToR action dictionaries and flags
absolute POSIX paths, absolute Windows paths and file:// targets, including
those nested in /Next action chains. Relative package file targets are not
flagged. Web and email URI actions remain within US-eCTD4-550.

Boundary: this structural check does not test every PDF viewer's navigation
behavior, resolve operating-system-specific paths on the reviewer's workstation,
or establish complete FDA-equivalent PDF validation. Password-protected and
malformed link structures may be not evaluable.


## US-eCTD4-553 implementation and evidence

US-eCTD4-553 is a Warning-level criterion effective 2024-09-16. The scoped
pre-check inspects PDF Link annotations with direct destinations and GoTo or
GoToR action destinations. It reuses the destination evaluator used for the
bookmark zoom rule: an XYZ destination with a null or zero zoom operand
inherits the current magnification; explicit non-zero zoom and Fit-style
destination modes select a different view and are flagged. URI actions without
PDF destinations are outside this rule.

Boundary: this is a structural PDF dictionary check, not a rendering test or
proof of identical behavior across PDF viewers. Password-protected or malformed
structures may be not evaluable. It does not establish complete FDA PDF or
regional validation.


## US-eCTD4-554 Study Id and Trial Summary pre-check

US-eCTD4-554 is implemented as a scoped Warning-level independent
pre-check. The evaluator resolves the ICH Study Id and Study Title keyword
type using the operator-supplied ICH CV package, follows the Context of Use
Document Reference to the referenced package-local `ts.xpt`, and reads the
SAS transport file with the XPT reader. It compares the keyword's study ID
exactly and case-sensitively against the dataset's `STUDYID` values or the
`TSVAL` values for rows whose `TSPARMCD` is `SPREFID`.

Missing or ambiguous Study Id keywords, missing or unsafe document paths,
unreadable XPT data, and absent identifier variables are reported as
not-evaluable rather than passed. The ICH CV package is required to resolve
keyword types; the standard CLI option is `--ich-cv`.

Boundary: this is a focused cross-reference pre-check. It does not validate
the complete SDTM Trial Summary structure, study start-date content, all
study-data technical conformance requirements, or complete FDA regional
validation.

Source: FDA Specifications for eCTD v4.0 Validation Criteria v1.7,
US-eCTD4-554; FDA Study Data Technical Conformance Guide v6.3,
Appendix F.


## US-eCTD4-555 Study Id uniqueness within an eCTD heading

US-eCTD4-555 is implemented as a scoped Warning-level independent
pre-check. The evaluator resolves sender-defined Study Id and Study Title
keyword values through the selected ICH CV package, then groups active
Context of Use records by the CTD heading identity (Context of Use code plus
code-system OID). A repeated Study Id under the same heading produces a
Warning; the same Study Id under a different heading is not flagged.

Missing keyword-type resolution or missing heading identity is reported as
not evaluable. Suspended or obsolete contexts are not treated as active
duplicates. This is a scoped uniqueness pre-check, not complete FDA study-data
validation.

Source: FDA Specifications for eCTD v4.0 Validation Criteria v1.7,
US-eCTD4-555; ICH eCTD v4.0 Support Documentation, Context of Use.


## US-eCTD4-556 grouped-submission primary-application file pre-check

US-eCTD4-556 is partially implemented. The evaluator detects messages with
more than one Submission element, identifies the unique Application element
containing document records, follows Context of Use references to those
documents, and looks for a package-local file whose title or filename
identifies a cover letter or FDA form (including common FDA form numbers).

A grouped message with no referenced documents under its primary Application
produces a High Error. Ambiguous application structure, missing identifiers,
opaque document metadata, or an unsafe/missing file path is not evaluable.
The implementation deliberately does not infer document purpose from
unverified file contents or filenames. This remains partial until it can
reliably classify all FDA-accepted identifying forms and cover-letter
placements using the official regional vocabulary and sample package.

Source: FDA Specifications for eCTD v4.0 Validation Criteria v1.7,
US-eCTD4-556; FDA Module 1 Implementation Guide v1.9, Sections 4.1 and 8.3.


## US-eCTD4-519 active duplicate study dataset pre-check

US-eCTD4-519 is partially implemented as a Warning-level pre-check
(effective 2024-09-16). It requires an operator-attested FDA history manifest,
verifies the manifest inventory and SHA-256 values against all local
`submissionunit.xml` files, parses the admitted application messages, and
projects the current active Context of Use state across sequences. It then
resolves Study Id keywords through the operator-supplied ICH CV package and
reports multiple distinct package-local XPT paths for the same study,
filename and document title. A Context of Use suspended or replaced in a
later sequence is excluded from the current active set.

Boundary: the manifest does not independently authenticate its attester or
prove that the declared inventory contains every message transmitted to FDA.
The check is limited to XPT files and does not constitute complete study-data
validation. Missing, inconsistent or ambiguous history fails closed as
not-evaluable rather than passed.

Source: FDA Specifications for eCTD v4.0 Validation Criteria v1.7,
US-eCTD4-519, effective 2024-09-16.


## US-eCTD4-520 current Product Labeling presence pre-check

US-eCTD4-520 has a partial High Error pre-check (effective 2024-09-16).
It requires an admitted FDA application-history manifest and the official
FDA Regional CV v1.2 ZIP. The evaluator identifies the latest promotional
2253 Submission Unit and resolves the FDA Module 1.14.6 Product Labeling
Context of Use code from the regional CV. It then checks that the latest
promotional submission contains an active Product Labeling Context with a
Document Reference that resolves to a safe, package-local file.

An optional approved-label baseline JSON can be supplied through
`fda_approved_label_baseline_path`. Schema version 1 requires the admitted
application ID, approved label version, approval date, controlled source
reference, operator attestation identity and timestamp, plus document base
names and SHA-256 digests. The evaluator checks application identity and
compares each referenced Product Labeling file's digest with the baseline.
Missing entries, mismatched digests, or baseline identity conflicts are
surfaced rather than silently accepted.

A starter file is provided at
`docs/templates/fda_approved_label_baseline.example.json`. The CLI accepts
`--fda-approved-label-baseline PATH`; the desktop application has a matching
JSON file selector. Replace every example value with controlled evidence and
calculate each document digest from the approved source file before use.


Boundary: the baseline is operator-attested evidence. The validator verifies
its structure, application identity and file hashes, but does not independently
authenticate the approval authority or source record. The rule therefore
remains partial. Missing or inconsistent history and ambiguous CV evidence are
not-evaluable.

Source: FDA Specifications for eCTD v4.0 Validation Criteria v1.7,
US-eCTD4-520, and FDA eCTD v4.0 Technical Conformance Guide v1.5.

## US-eCTD4-521 promotional labeling FDA form pre-check

US-eCTD4-521 has a partial High Error pre-check (effective 2024-09-16).
When the official FDA Regional CV v1.2 ZIP is supplied, the evaluator resolves
the FDA Promotional Labeling Advertising Submission Type, the active
promotional-material-doc-type=promotional 2253 marker, the Form Type keyword
type and the official Form FDA 2253 code. It reports any active Form Type
keyword whose code or code system does not match the official Form FDA 2253
entry.

Boundary: this is a message-local pre-check. It does not assert that a
required fillable form is present when no Form Type keyword is supplied; that
is handled separately by the applicable fillable-form criterion. Ambiguous
or missing CV evidence is not-evaluable rather than a pass.

Source: FDA Specifications for eCTD v4.0 Validation Criteria v1.7,
US-eCTD4-521, and FDA eCTD v4.0 Technical Conformance Guide v1.5.

## US-eCTD4-522 promotional material issue-date keyword pre-check

US-eCTD4-522 has a partial Warning-level pre-check (effective 2024-09-16).
When the official FDA Regional CV v1.2 ZIP is supplied, the evaluator resolves
the active FDA Submission Type, the promotional-material-doc-type keyword
type and promotional 2253 value, the Material Context of Use code, and the
sender-defined issue-date keyword type from Genericode. For applicable
promotional submissions, it reports active Material Contexts without an
issue-date keyword.

Boundary: this is a message-local pre-check. It does not establish that the
supplied message inventory is the complete FDA application history, and it
does not independently validate the accuracy of the issue date. Ambiguous or
missing vocabulary evidence is not-evaluable, not a pass.

Source: FDA Specifications for eCTD v4.0 Validation Criteria v1.7,
US-eCTD4-522, and FDA eCTD v4.0 Technical Conformance Guide v1.5.

## US-eCTD4-523 promotional material issue-date format pre-check

US-eCTD4-523 has a partial Warning-level pre-check (effective 2024-09-16).
When the official FDA Regional CV v1.2 ZIP is supplied, the evaluator resolves
promotional Submission Type, promotional-material-doc-type=promotional 2253,
the Material Context of Use and the issue-date keyword type. For each active
Material Context carrying an issue-date value, it checks that the Keyword
Definition display name is an eight-digit YYYYMMDD value and a valid calendar
date. Missing issue-date keywords remain the separate US-eCTD4-522 finding.

Boundary: this is a message-local pre-check. It does not establish complete
FDA application history or verify the underlying real-world issue date.
Ambiguous or missing vocabulary evidence is not-evaluable, not a pass.

Source: FDA Specifications for eCTD v4.0 Validation Criteria v1.7,
US-eCTD4-523, and FDA eCTD v4.0 Technical Conformance Guide v1.5.

## US-eCTD4-516 study start-date Trial Summary pre-check

US-eCTD4-516 is partially implemented as a High Error pre-check
(effective 2024-09-16). Using the official ICH Context of Use vocabulary and
the sender-defined Study Id keyword, it identifies active studies in the
specified CTD headings:

- Module 4: 4.2.3.1, 4.2.3.2 and 4.2.3.4, requiring `STSTDTC`.
- Module 5: 5.3.1.1, 5.3.1.2, 5.3.3.1, 5.3.3.2, 5.3.3.3, 5.3.3.4, 5.3.4,
  5.3.5.1 and 5.3.5.2, requiring `SSTDTC`.

The FDA Technical Conformance Guide applicability trigger is applied
when a non-`ts.xpt` XPT dataset is referenced, or one of the recognized study
report document types is used in Module 4. For each triggered study, the
pre-check looks for an active package-local `ts.xpt` and reads the relevant
Trial Summary row. An ISO 8601 `TSVAL` with year, month and day, or an explicit
`TSVALNF=NA`, is treated as start-date information. Missing datasets or missing parameter values
produce a High Error finding. Unreadable XPT, ambiguous references, and
unresolved vocabulary evidence are not evaluable.

For Module 5, the pre-check evaluates only when an explicit NDA, BLA or ANDA
application type is supplied. Commercial IND is excluded; an unknown
application type is not-evaluable. This prevents the clinical commercial-IND
exception from being treated as a High Error.

Boundary: the check evaluates only the supplied submission-unit messages. It
does not reconstruct active study Context of Use state across prior sequences
or infer all study-date conditions in FDA Technical Conformance Guide Table 6.
In particular, it does not claim complete study-data technical conformance or
full FDA regional validation.

Source: FDA Specifications for eCTD v4.0 Validation Criteria v1.7,
US-eCTD4-516; FDA Study Data Technical Conformance Guide v6.3.


## US-eCTD4-517 standardized dataset document type pre-check

US-eCTD4-517 is partially implemented as a High Error pre-check
(effective 2024-09-16). It resolves ICH Context of Use and Document Type
vocabularies from the operator-supplied ICH CV package and checks active
standardized files in recognized SEND, SDTM and ADaM folder layouts:

- SEND XPT: `data-tabulation-dataset-send`
- SDTM XPT: `data-tabulation-dataset-sdtm`
- ADaM XPT: `analysis-dataset-adam`
- SEND/SDTM define.xml: `data-tabulation-data-definition`
- ADaM define.xml: `analysis-data-definition`

A root-level define.xml is associated with a dataset family only when that
study has one unambiguous family. Mixed-family root definitions, unrecognized
folder layouts, missing/unsafe paths and unresolved CV evidence are
not-evaluable. Legacy dataset folders are not treated as standardized data.

Boundary: this pre-check evaluates only supplied submission-unit messages and
recognized folder layouts. It does not reconstruct active Context of Use state
across prior sequences, inspect the contents of XPT datasets, or claim complete
FDA study-data validation.

Source: FDA Specifications for eCTD v4.0 Validation Criteria v1.7,
US-eCTD4-517; FDA Study Data Technical Conformance Guide v6.3.


## US-eCTD4-518 required standardized study-data files pre-check

US-eCTD4-518 is partially implemented as a High Error pre-check
(effective 2024-09-16). It identifies active standardized data families from
Study Id Context of Use records and recognized folder layouts, then checks
the required files:

- SEND in Module 4: `dm.xpt` and `define.xml`.
- SDTM in Module 5: `dm.xpt` and `define.xml`.
- ADaM in Module 5: `adsl.xpt` and `define.xml`.

A root-level `define.xml` is associated only when the study has one
unambiguous standardized family. Mixed-family root definitions, unresolved
Study Id/heading evidence, missing or unsafe paths, and unrecognized folder
layouts are not-evaluable.

Boundary: this check evaluates the supplied submission-unit messages and
recognized standardized folder layouts only. It does not reconstruct active
Context of Use state across prior sequences, inspect dataset contents, or
claim complete FDA study-data validation.

Source: FDA Specifications for eCTD v4.0 Validation Criteria v1.7,
US-eCTD4-518; FDA Study Data Technical Conformance Guide v6.3.


## US-eCTD4-526 implementation and evidence

US-eCTD4-526 now has an executable, context-gated PDF form-presence pre-check.
The handler selects Form FDA 356h for non-annual NDA/ANDA/BLA submissions,
Form FDA 2252 for NDA/ANDA/BLA annual reports, Form FDA 1571 for IND
submissions, and Form FDA 2253 only when a CBER BLA promotional context is
explicitly supplied. It scans PDF text and filenames and checks for interactive
PDF fields. Unknown application/form applicability is not guessed and returns
not-evaluable. A static or flattened matching form is reported as missing the
fillable form.

This is a partial implementation, not a complete FDA form validation engine.
It does not validate required field values, application-number agreement,
signatures, form revision/expiration dates, or form provenance. PDF text
extraction and AcroForm field inspection are used as structural evidence only.


## US-eCTD4-525 eCTD package-format recognition

US-eCTD4-525 is a High Error effective 2024-09-16. The criterion states that
the submission must be in eCTD format and directs sponsors to resubmit using
eCTD when the package is not in that format.

The independent pre-check recognizes:
- eCTD v3.2.2 sequence folders containing `index.xml` with an `ectd` document root.
- eCTD v4.0 sequence folders containing `submissionunit.xml` with a
  `controlActProcess` root and a descendant `submissionUnit` element.

A package with no candidate backbone receives a High Error. A malformed,
unreadable, symlinked or structurally unrecognized candidate is reported as
not evaluable rather than being mislabeled as a non-eCTD submission. This
check does not validate DTD/XSD conformance, FDA regional semantics, package
completeness, supported-version eligibility, or authority acceptance. FDA's
published guidance currently identifies v3.2.2 and v4.0 as supported formats;
the separate version and regional checks remain responsible for those
requirements.


## 2026-12-29 implementation refresh

The FDA v4.0 criterion ledger now records **49 of 63** FDA-specific criterion entries as scoped independent pre-checks, **11 partial**, and **3 not implemented**. These labels are not equivalent to full FDA validation coverage or regulator acceptance. A criterion marked implemented_independent_precheck has only the specific behavior and boundary documented for that criterion.

PR #201 added US-eCTD4-525 format recognition. Its PR-head Python tests and container build passed before merge. The main-branch Python CI, container publication and pinned FDA reference sync were running after merge at the time of this refresh. The implementation recognizes package backbone shape only and does not replace schema, regional, version eligibility, lifecycle or package completeness validation.

Current FDA baseline checked against FDA Validation Criteria v1.7 (support begins 2026-10-16), Regional eCTD v4.0 Module 1 IG v1.9 and Regional CV package v1.2 (support begins 2026-09-28), Technical Conformance Guide v1.5 and File Format Specification v9.3. Recheck the official FDA standards page before each release because source versions and support dates can change.
