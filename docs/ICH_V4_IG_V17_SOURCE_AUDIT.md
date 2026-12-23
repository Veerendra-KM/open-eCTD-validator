# ICH eCTD v4.0 Implementation Guide v1.7 source audit

**Review date:** 2026-12-23  
**Authority:** International Council for Harmonisation (ICH), M8  
**Current official baseline:** Implementation Guide v1.7, endorsed June 2026  
**Companion controlled vocabulary baseline:** CV Package v1.0.3, ICH Code List v7.0

## 1. Official source identity

The ICH eCTD v4.0 implementation page identifies the current harmonized Implementation Guide as v1.7 and the current controlled-vocabulary package as v1.0.3. The page states both were endorsed by the ICH Assembly in June 2026.

- [ICH eCTD v4.0 implementation package page](https://ich.org/guidelines-products/estri/ich-electronic-common-technical-document-ectd-v4-0/)
- [ICH eCTD v4.0 Implementation Guide package ZIP](https://admin.ich.org/sites/default/files/inline-files/eCTD_v4.0_Implementation_Guide_v1.7_0.zip)
- [ICH CV package v1.0.3](https://admin.ich.org/sites/default/files/inline-files/eCTD_v4.0_CV_Package_v1.0.3_0.zip)

The implementation guide package contains the guide PDF and harmonized message schema files. ICH instructs implementers to preserve the extracted `coreschemas` and `schema` directories and use the harmonized package with applicable regional/Module 1 documents.

## 2. Evidence inspected

The official ICH web page and package metadata were inspected on 2026-12-23. The official page confirms:
- Implementation Guide version 1.7.
- Controlled Vocabulary Package version 1.0.3.
- ICH Code List version 7.0.
- The implementation guide package includes schema files.
- Regional/Module 1 documents must be used alongside the harmonized ICH package.

The v1.7 ZIP endpoint was exposed by the official page, but the archive could not be retrieved or unpacked through the available review channel. Therefore, this audit does **not** claim a direct v1.7 PDF section-by-section review, schema validation, archive SHA-256, or comparison against v1.6.

## 3. Lifecycle implementation boundary

The repository's standalone `v4/context_lifecycle.py` projection was developed from the official ICH Support Documentation v1.6.0. That supplemental document describes active/suspended Context of Use states, same-ID suspension, replacement through `relatedContextOfUse`, and one-to-many/many-to-one replacement relationships.

The support document is explanatory material and is not a substitute for the current v1.7 Implementation Guide. Until v1.7 is directly inspected:
- Keep the lifecycle projection standalone.
- Do not wire it into PMDA criterion 151 or another regional evaluator.
- Do not promote lifecycle behavior to verified ICH v1.7 coverage.
- Keep unresolved or incomplete history not-evaluable.

## 4. Required v1.7 package verification

When the official ZIP is available to the build/review environment:

1. Record the archive SHA-256 and exact member list.
2. Extract the v1.7 guide and schema package without changing relative paths.
3. Identify the exact v1.7 sections governing Context of Use status, suspension, replacement, `relatedContextOfUse`, context groups and document references.
4. Compare those clauses with the v1.6.0 support documentation and the existing parser/model fields.
5. Validate representative XML messages against the v1.7 schema package, including active, suspended, replacement, one-to-many and many-to-one cases.
6. Add source-derived fixtures and retain the source artifact fingerprints.
7. Only then decide whether the standalone lifecycle projection requires code changes or can be connected to a regional evaluator.

## 5. Regional implementation remains separate

ICH harmonized rules do not replace regional Module 1 requirements. The ICH page lists separate implementation materials and timelines for FDA, Europe, Japan, Health Canada, Australia and other regions. The exact authority/version profile must remain selected explicitly; no regional rule may be inferred from the ICH package alone.

## 6. Decision

**Current status: source identity confirmed; direct v1.7 package inspection pending.** The repository can accurately record ICH IG v1.7 as the current official baseline, but it cannot claim v1.7 lifecycle/schema verification until the package itself has been inspected and tested.
