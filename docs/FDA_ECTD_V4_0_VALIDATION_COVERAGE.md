# FDA eCTD v4.0 Validation Coverage Programme

## Source baseline verified on 2026-12-14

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

The FDA-specific rule IDs below are taken from Section 3, Summary of eCTD v4.0 Validation Errors, of FDA criteria v1.7. At this baseline, US-eCTD4-501 is implemented as a warning-only message-level pre-check and US-eCTD4-558 is implemented as a High Error message-header OID pre-check. All other FDA-specific criteria in the register remain **not implemented** in the repository. Existing generic XML/schema utilities and ICH checks must not be counted as implementation of an FDA-specific criterion without an explicit handler and criterion-specific regression fixtures.

## FDA-specific criteria inventory

| FDA criterion | Official summary description | FDA severity | Repository status |
|---|---|---|---|
| US-eCTD4-501 | Descriptions should adhere to character limits | Warning | implemented_independent_precheck |
| US-eCTD4-558 | Message Header contains US Regional IG OID (effective 2025-02-18) | High Error | implemented_independent_precheck |
| US-eCTD4-502 | Submission Unit Type is valid for the submission/regulatory activity | High Error | not_implemented |
| US-eCTD4-560 | Submission Unit Type is unique in the application for the regulatory activity | Warning | not_implemented |
| US-eCTD4-503 | Sequence number matches the sequence number folder | High Error | not_implemented |
| US-eCTD4-504 | More than one sequence number value is referenced for the same application number | High Error | not_implemented |
| US-eCTD4-505 | Context of Use Priority Number is a duplicate for the context group | Warning | not_implemented |
| US-eCTD4-506 | The submission identifier referenced is valid | High Error | not_implemented |
| US-eCTD4-507 | All grouped submission submission-type values are the same | High Error | not_implemented |
| US-eCTD4-508 | Submission-type is valid for application-type | High Error | not_implemented |
| US-eCTD4-561 | All submission-type values are the same for all sequences within a regulatory activity | High Error | not_implemented |
| US-eCTD4-562 | The submission identifier that starts a new regulatory activity must be unique in the application | High Error | not_implemented |
| US-eCTD4-563 | All sequences within a regulatory activity should reference the same unique submission identifier | High Error | not_implemented |
| US-eCTD4-509 | All grouped application type values must be the same | High Error | not_implemented |
| US-eCTD4-510 | Application number must contain 6 digits only | High Error | not_implemented |
| US-eCTD4-511 | Application number in the FDA form matches the application number in submissionunit.xml | High Error | not_implemented |
| US-eCTD4-512 | Correct application form is submitted | High Error | not_implemented |
| US-eCTD4-513 | Company Name is missing | Warning | not_implemented |
| US-eCTD4-514 | Application number referenced should include the application prefix and 6-digit value | Warning | not_implemented |
| US-eCTD4-515 | Email address is greater than 64 characters | Warning | not_implemented |
| US-eCTD4-524 | A regulatory contact should be provided for new regulatory activities | Warning | not_implemented |
| US-eCTD4-559 | Contact Party type is unique for each Contact Person | Warning | not_implemented |
| US-eCTD4-516 | A dataset named ts.xpt with information on study start date must be present for each study in specified Module 4 and Module 5 headings | High Error | not_implemented |
| US-eCTD4-517 | Correct document type must be used for standardized datasets and corresponding define.xml files in specified headings | High Error | not_implemented |
| US-eCTD4-518 | Required DM or ADSL datasets and define.xml must be submitted for SEND, SDTM or ADaM data in specified headings | High Error | not_implemented |
| US-eCTD4-519 | For each study, no more than one dataset of the same file name and document title should be active | Warning | not_implemented |
| US-eCTD4-554 | Study Id in the Study Id and Study Title Keyword Definition should match STUDYID or SPREFID in the referenced Trial Summary (ts.xpt) file | Warning | not_implemented |
| US-eCTD4-555 | Only one Study Id and Study Title Keyword code under the same eCTD heading should have the same Study Id | Warning | not_implemented |
| US-eCTD4-520 | A 2253 submission includes the most current Product Labeling in section 1.14.6 | High Error | not_implemented |
| US-eCTD4-521 | The only valid FDA Form to include in a Promotional Labeling Submission is a 2253 | High Error | not_implemented |
| US-eCTD4-522 | The Keyword code for issue-date is missing | Warning | not_implemented |
| US-eCTD4-523 | Promotional Material Issue Date Format is incorrect | Warning | not_implemented |
| US-eCTD4-525 | Submission is not an eCTD | High Error | not_implemented |
| US-eCTD4-526 | Fillable form not included | High Error | not_implemented |
| US-eCTD4-527 | File does not contain a valid file extension | Warning | not_implemented |
| US-eCTD4-528 | Folder contains no files or sub folders | Warning | not_implemented |
| US-eCTD4-556 | Grouped submission contains at least one file to identify the primary application | High Error | not_implemented |
| US-eCTD4-529 | Failed to process PDF contents | Warning | not_implemented |
| US-eCTD4-530 | Non-standard font (not embedded) | Warning | not_implemented |
| US-eCTD4-531 | PDF security used | Warning | not_implemented |
| US-eCTD4-532 | PDF version of document is incorrect | Warning | not_implemented |
| US-eCTD4-533 | PDF does not have Fast Web View enabled | Warning | not_implemented |
| US-eCTD4-534 | PDF opening settings not optimal | Warning | not_implemented |
| US-eCTD4-535 | Document has password protection | Warning | not_implemented |
| US-eCTD4-536 | Document has annotations | Warning | not_implemented |
| US-eCTD4-537 | Document is an image and contains no text | Warning | not_implemented |
| US-eCTD4-538 | Broken bookmark | Warning | not_implemented |
| US-eCTD4-539 | Corrupt bookmark | Warning | not_implemented |
| US-eCTD4-540 | Bookmark has non-existent named destination or page | Warning | not_implemented |
| US-eCTD4-541 | Multiple action bookmark | Warning | not_implemented |
| US-eCTD4-542 | External bookmark | Warning | not_implemented |
| US-eCTD4-543 | Inactive bookmark | Warning | not_implemented |
| US-eCTD4-544 | Non-relative bookmark | Warning | not_implemented |
| US-eCTD4-545 | Bookmark does not inherit zoom | Warning | not_implemented |
| US-eCTD4-546 | Broken hyperlink | Warning | not_implemented |
| US-eCTD4-547 | Corrupt link | Warning | not_implemented |
| US-eCTD4-548 | Link has non-existent named destination or page | Warning | not_implemented |
| US-eCTD4-549 | Multiple action hyperlink | Warning | not_implemented |
| US-eCTD4-550 | External hyperlink | Warning | not_implemented |
| US-eCTD4-551 | Inactive hyperlink | Warning | not_implemented |
| US-eCTD4-552 | Non-relative hyperlink | Warning | not_implemented |
| US-eCTD4-553 | Link does not inherit zoom | Warning | not_implemented |

## US-eCTD4-502 implementation gate

US-eCTD4-502 is a High Error with an effective date of 2024-09-16. FDA describes it as checking whether the Submission Unit Type is valid for the submission and regulatory activity. This is a contextual compatibility check, not merely a check that the code appears in the Submission Unit Type value set.

The repository profile now registers US-eCTD4-502 explicitly as **not_implemented**. The FDA standards page identifies the currently supported Regional Controlled Vocabulary package as v1.2, and the Regional Implementation Guide as v1.9, both supported from 2026-09-28. The downloadable package endpoint could not be retrieved in this implementation session, so the v1.2 code lists and any applicable compatibility matrix were not independently inspected. No code values or application/submission compatibility combinations have been guessed.

Implementation is gated on importing the official v1.2 Genericode files, confirming the Submission Unit Type code-system OID and value set, identifying the exact FDA source for the submission/regulatory-activity applicability matrix, and creating positive and negative fixtures for each supported combination. Until those artifacts are available and verified, the validator must report this criterion as not implemented rather than silently passing it.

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

FDA criteria v1.7 assigns **2027-01-16** as the effective date for ICH criteria eCTD4-084 and eCTD4-085. The current date of this baseline is 2026-12-14. Those criteria must be represented with their published future effective dates and must not be described as currently effective before that date. The same document assigns **2027-01-16** as the effective date for FDA criterion **US-eCTD4-560** (Submission Unit Type uniqueness). It is therefore also future-effective on this baseline date. Effective dates must be retained per criterion, not inferred from the PDF publication date.

## Official sources

- [FDA eCTD v4.0 and Regional Module 1 submission standards](https://www.fda.gov/drugs/electronic-regulatory-submission-and-review/ectd-submission-standards-ectd-v40-and-regional-m1)
- [FDA Specifications for eCTD v4.0 Validation Criteria, version 1.7 (October 2026)](https://www.fda.gov/media/194434/download?attachment=)
- [FDA Regional eCTD v4.0 Module 1 Implementation Guide, version 1.9 (August 2026)](https://www.fda.gov/media/194432/download?attachment=)
- [ICH eCTD v4.0 implementation package and controlled vocabularies](https://admin.ich.org/page/ich-electronic-common-technical-document-ectd-v40)
