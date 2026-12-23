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

## 2. Repository-held package evidence

The official ICH-linked v1.7 ZIP is already present in the repository at `docs/eCTD_v4.0_Implementation_Guide_v1.7_0.zip`. It was inspected on 2026-12-12 and is fingerprinted in `profiles/ectd_v4_0_package_manifest.yaml`:

- Archive SHA-256: `37c35e3bcd72f2cc69b603794bb2add48cf53d65e71ca4c87bf400848999e13f`.
- Guide PDF: `ICH_eCTDv4_0_ImplementationGuide_v1_7.pdf`.
- Guide PDF SHA-256: `b9f45a539084224c5be9a14bdfac4d251e0a7a5af999542380927221dbcb2d18`.
- Schema inventory: 21 XSD files; 41 dependency references followed; 20 unique schema files reached.
- Schema compilation and local dependency preflight passed.
- Valid and invalid schema fixtures were checked; the invalid fixture was rejected for the fixed ITSVersion value.

The rule catalogue `src/open_ectd_validator/data/v4_ich_appendix2_rules.yaml` records `verified_against_ich_v1_7_uploaded_official_package`. The Appendix 2 coverage inventory records 85 catalogue entries and their implementation/evidence states.

The archive fingerprint is a local repository fingerprint, not an ICH-published checksum. The ICH web page describes the schema directory as `schema/`, while the inspected v1.7 archive contains `multicacheschemas/`; the repository manifest preserves that observed package layout.

## 3. Lifecycle implementation boundary

The repository's standalone `v4/context_lifecycle.py` projection was developed from the official ICH Support Documentation v1.6.0 and is separate from the Appendix 2 package/schema verification. The support document describes active/suspended Context of Use states, same-ID suspension, replacement through `relatedContextOfUse`, and one-to-many/many-to-one replacement relationships.

The v1.7 archive and schema package have been inspected, but the specific v1.7 lifecycle clauses and their mapping to the normalized parser fields still need a focused clause-to-code review before the projection is wired into PMDA criterion 151. Therefore:
- Keep the lifecycle projection standalone until that focused review and source-derived lifecycle fixture set are complete.
- Do not promote PMDA criterion 151 lifecycle selection or multi-file CSR grouping to verified.
- Keep unresolved or incomplete history not-evaluable.

## 4. Required focused lifecycle verification

1. Re-open the v1.7 PDF from the repository-held archive and record exact section/page references for Context of Use status, suspension, replacement, `relatedContextOfUse`, context groups and Document Reference.
2. Compare those clauses with v1.6 support documentation and the existing parser/model fields.
3. Validate representative XML messages against the inspected v1.7 schema package, including active, suspended, replacement, one-to-many and many-to-one cases.
4. Add source-derived fixtures and retain source artifact fingerprints.
5. Review the standalone projection for alignment with the v1.7 clauses before regional integration.

## 5. Regional implementation remains separate

ICH harmonized rules do not replace regional Module 1 requirements. The exact authority/version profile must remain selected explicitly; no regional rule may be inferred from the ICH package alone.

## 6. Decision

**Current status: official v1.7 package and schema inventory verified; focused lifecycle clause-to-code review remains open.** The repository can accurately claim that the ICH v1.7 package is held and fingerprinted and that its Appendix 2 catalogue/schema work has been verified within documented scope. It must not claim that the standalone lifecycle projection is already a fully verified v1.7 or PMDA 151 evaluator.
