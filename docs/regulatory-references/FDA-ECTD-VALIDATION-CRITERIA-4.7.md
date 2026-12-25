# FDA Specifications for eCTD Validation Criteria, Version 4.7

## Source document

- **Document:** Specifications for eCTD Validation Criteria
- **Issuing authority:** US Food and Drug Administration (FDA)
- **Version:** 4.7
- **Revision date:** 16 October 2026
- **Format:** PDF, 74 pages
- **Official source:** https://www.fda.gov/media/87056/download
- **Repository copy:** `FDA-Specifications-for-eCTD-Validation-Criteria-v4.7-2026-10-16.pdf`
- **SHA-256 of the user-supplied source copy:** `2b390199bebb1b7cde65926d027120ae576ca304f2628950cc51d2c9e4a3ab8c`

The PDF is intended to be retained as a versioned regulatory source. The sync workflow downloads the official FDA file and checks the exact SHA-256 before committing it. A mismatch fails the workflow rather than silently replacing the pinned reference.

## Version 4.7 change record

The revision history on PDF page 2 records:

- **4.7, 16 October 2026:** updated the effective dates for validation criteria **2024, 2025 and 2026**.
- **4.6, 17 August 2026:** updated the Problem/Issue and Corrective Action for criterion **7**.
- **4.5, 1 October 2025:** added criterion **2026**, updated descriptions for criteria **1737, 1738, 2021, 2024 and 2025**, and added information defining “Effective Date.”

## Scope and interpretation

This is FDA's validation specification for **eCTD v3.2.2 and US Regional Module 1**. It is not the FDA eCTD v4.0 validation-criteria document. Keep its criteria, identifiers, effective dates and severity metadata in a separate v3.2.2 profile/catalogue. Do not map its numeric error codes onto the `US-eCTD4-*` rule identifiers.

The PDF page 3 defines the FDA severity meanings:

- **High:** prevents processing and requires resubmission; the submission is considered not received.
- **Medium:** may affect reviewability and requires further review to determine impact.
- **Low:** may or may not affect reviewability or integrity; the submission will likely be considered received.

The same page states that an effective date is when FDA begins validating a criterion; a value of **TBD** means the criterion is not validated until an effective date is assigned. It also notes that criteria 2–7 are not validated by a commercial off-the-shelf product.

## Criteria changed by the 4.7 effective-date update

PDF page 47 shows that criteria **2024, 2025 and 2026** all have an effective date of **16 January 2027** (printed as 01/16/2027). The criteria themselves are:

| FDA criterion | Severity | Requirement / validation intent | Corrective action stated by FDA |
|---|---|---|---|
| 2024 | High | Across all sequences for one regulatory activity, the submission type must remain consistent with the parent regulatory activity. | Resubmit with a submission type matching the parent regulatory activity type. |
| 2025 | High | For a submission subtype that starts a new regulatory activity, the eCTD sequence number and `submission-id` must match. | Resubmit so the eCTD sequence number matches the `submission-id` for the new regulatory activity. |
| 2026 | Medium | The `submission-id` must reference the eCTD sequence number of the parent regulatory activity. | FDA may contact the applicant if corrective action is necessary; SOPs should ensure the `submission-id` references the sequence number that begins the regulatory activity. |

These are v3.2.2 / US Regional M1 rules, not the similarly numbered FDA eCTD v4.0 rule identifiers. Their effective date is prospective relative to this repository reference date (25 December 2026), so the catalogue should retain the date and avoid presenting these checks as already effective before 16 January 2027.

## Implementation policy

1. Treat the PDF as the source of truth for v3.2.2 criterion descriptions, severity, effective dates, problem statements, corrective actions and guidance references.
2. Preserve the source's exact effective-date semantics. Do not infer an effective date from a publication or revision date.
3. Record implementation status separately from regulatory severity. A locally implemented pre-check is not proof of FDA-equivalent validation.
4. For each implemented criterion, add source-page traceability and fixtures that demonstrate both positive and negative cases.
5. Review version changes as controlled rule-data updates. Version 4.7 is primarily an effective-date update for criteria 2024–2026, not a wholesale rewrite of the catalogue.

## Integrity

The workflow `.github/workflows/sync-fda-validation-criteria-v4-7.yml` downloads the official FDA source and verifies the SHA-256 listed above before adding the PDF to this directory. If FDA replaces the source with different bytes, the workflow stops for manual review.
